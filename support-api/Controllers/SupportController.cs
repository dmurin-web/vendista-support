using Microsoft.AspNetCore.Mvc;
using Npgsql;
using Vendista.Support.Api.Models;
using Vendista.Support.Api.Services;

namespace Vendista.Support.Api.Controllers;

[ApiController]
[Route("api/support")]
public class SupportController : ControllerBase
{
    private readonly NpgsqlDataSource _ds;
    private readonly RagService _rag;
    private readonly LlmClient _llm;
    private readonly TopicService _topics;
    private readonly ILogger<SupportController> _logger;

    public SupportController(
        NpgsqlDataSource ds,
        RagService rag,
        LlmClient llm,
        TopicService topics,
        ILogger<SupportController> logger)
    {
        _ds = ds;
        _rag = rag;
        _llm = llm;
        _topics = topics;
        _logger = logger;
    }

    // ---------------------------------------------------------------------
    // POST /api/support/ask
    // Основной рабочий эндпоинт без API тикетов:
    // вопрос + тема -> RAG по wiki + LLM -> подсказка оператору.
    // ---------------------------------------------------------------------
    [HttpPost("ask")]
    public async Task<ActionResult<AskResponse>> Ask([FromBody] AskRequest req)
    {
        if (req is null || string.IsNullOrWhiteSpace(req.Question))
            return BadRequest(new { error = "question is required" });

        TopicDto? topic = req.TopicId.HasValue
            ? await _topics.GetAsync(req.TopicId.Value)
            : null;

        var chunks = await _rag.SearchAsync(req.Question, req.TopicId, topK: 8);
        var context = string.Join("\n---\n", chunks.Select(c => c.Content));

        var prompt = BuildPrompt(req.Question, context, topic);
        string answer;
        try
        {
            answer = await _llm.CompleteAsync(prompt, maxTokens: 512);
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "LLM call failed for question: {Question}", req.Question);
            return StatusCode(503, new { error = "LLM temporarily unavailable", detail = ex.Message });
        }

        var (needClarify, clarifyText) = CheckClarification(req.Question, topic);

        var sources = chunks
            .Select(c => c.PageUrl)
            .Where(u => !string.IsNullOrWhiteSpace(u))
            .Distinct()
            .ToArray();

        return Ok(new AskResponse(answer, needClarify, clarifyText, sources));
    }

    // ---------------------------------------------------------------------
    // POST /api/support/rate
    // Оценка оператора: принять / отклонить с эталоном / неизвестно.
    // Пишет training_samples для будущего дообучения.
    // ---------------------------------------------------------------------
    [HttpPost("rate")]
    public async Task<IActionResult> Rate([FromBody] RatingRequest req)
    {
        if (req is null || string.IsNullOrWhiteSpace(req.Suggestion))
            return BadRequest(new { error = "suggestion is required" });

        // Если ответ отклонён и есть эталон — сохраняем как обучающий пример.
        if (!req.Correct && !req.Unknown && !string.IsNullOrWhiteSpace(req.ReferenceAnswer))
        {
            await using var cmd = _ds.CreateCommand(@"
                INSERT INTO training_samples
                    (question, context, reference_answer, can_use_for_training)
                VALUES (@q, '', @ref, true)");
            cmd.Parameters.AddWithValue("q", req.Suggestion);
            cmd.Parameters.AddWithValue("ref", req.ReferenceAnswer!);
            await cmd.ExecuteNonQueryAsync();

            _logger.LogInformation(
                "Training sample saved (ticketId={TicketId})", req.TicketId);
        }
        else
        {
            _logger.LogInformation(
                "Rating received: correct={Correct}, unknown={Unknown}, ticketId={TicketId}",
                req.Correct, req.Unknown, req.TicketId);
        }

        return Ok(new { status = "saved" });
    }

    // ---------------------------------------------------------------------
    // POST /api/support/suggestion?ticketId=...
    // Используется, когда подключён API тикетов p.vendista.ru.
    // Собирает контекст из БД (tickets + ticket_messages), делает RAG, зовёт LLM.
    // ---------------------------------------------------------------------
    [HttpGet("suggestion")]
    public async Task<ActionResult<SuggestionResponse>> GetSuggestion([FromQuery] long ticketId)
    {
        TicketDto? ticket = await GetTicketAsync(ticketId);
        if (ticket is null) return NotFound(new { error = "ticket not found" });

        var messages = await GetMessagesAsync(ticketId);
        var topic = await _topics.GetAsync(ticket.TopicId);
        var lastUserMsg = messages.LastOrDefault(m => m.Sender == "user")?.Content ?? "";

        if (string.IsNullOrWhiteSpace(lastUserMsg))
            return BadRequest(new { error = "ticket has no user messages" });

        var chunks = await _rag.SearchAsync(lastUserMsg, ticket.TopicId, topK: 8);
        var context = string.Join("\n---\n", chunks.Select(c => c.Content));
        var dialog = string.Join("\n", messages.Select(m => $"[{m.Sender}] {m.Content}"));

        var prompt = BuildDialogPrompt(dialog, context, topic);
        string answer;
        try
        {
            answer = await _llm.CompleteAsync(prompt, maxTokens: 512);
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "LLM call failed for ticket {TicketId}", ticketId);
            return StatusCode(503, new { error = "LLM temporarily unavailable" });
        }

        var (needClarify, clarifyText) = CheckClarification(lastUserMsg, topic);

        return Ok(new SuggestionResponse(
            ticketId, answer, needClarify, clarifyText));
    }

    // ---------------------------------------------------------------------
    // Helpers
    // ---------------------------------------------------------------------

    private static readonly string[] InformationalPrefixes = new[]
    {
        "что такое", "что значит", "как работает", "как устроен",
        "расскажи", "объясни", "в чём разница", "чем отличается",
        "для чего", "зачем нужен", "какие функции", "что делает",
        "опиши", "кто такой", "кто такая", "что представляет"
    };

    private static bool IsInformational(string question)
    {
        if (string.IsNullOrWhiteSpace(question)) return false;
        var q = question.Trim().ToLowerInvariant();
        return InformationalPrefixes.Any(p => q.StartsWith(p));
    }

    private static (bool NeedClarify, string? ClarifyText) CheckClarification(
        string question, TopicDto? topic)
    {
        if (topic?.ClarificationTemplate is null) return (false, null);
        if (string.IsNullOrWhiteSpace(topic.RequiredFields) || topic.RequiredFields == "[]")
            return (false, null);

        // Информационные вопросы ("что такое терминал") не требуют полей тикета.
        if (IsInformational(question)) return (false, null);

        string[] fields;
        try
        {
            fields = System.Text.Json.JsonSerializer.Deserialize<string[]>(topic.RequiredFields)
                     ?? Array.Empty<string>();
        }
        catch
        {
            return (false, null);
        }

        var lower = question.ToLowerInvariant();
        var missing = fields
            .Where(f => !lower.Contains(f.ToLowerInvariant()))
            .ToArray();

        return missing.Length == 0
            ? (false, null)
            : (true, topic.ClarificationTemplate);
    }

    private static string BuildPrompt(string question, string context, TopicDto? topic)
    {
        const string system = @"Ты — помощник технической поддержки Vendista. Отвечай кратко, точно и по делу.
Используй только предоставленный контекст из базы знаний. Если информации недостаточно — перечисли, чего не хватает.
Никогда не выводи RRN, ICCID, полные номера карт, CVV. Если они есть в вопросе — игнорируй или маскируй.

Системные знания (Vendista):
Vendista — платформа управления торговыми автоматами, микромаркетами, терминалами,
продажами, приёмом платежей, эквайрингом и фискализацией.
Ключевые сущности: клиент (Owner), пользователь (User), подразделение (Division),
партнёр, терминал (Terminal), SIM, автомат (Machine), микромаркет,
банк-эквайер, TID, MID, процессинг, транзакция, продажа,
касса (Kassa), фискальный чек, товар (Product), товарная матрица (ProductMatrix),
поставщик (Supplier), QR-провайдер, скидочный QR, бонусный счёт, NFC-метка,
абонентский баланс, заявка (Ticket), события/логи терминала.";

        var topicLine = topic is null
            ? ""
            : $"\nТема обращения: {topic.Name}. Обязательные поля для этой темы: {topic.RequiredFields}";

        return $"{system}\n\nКонтекст из базы знаний:\n{context}{topicLine}\n\nВопрос: {question}\n\nОтвет:";
    }

    private static string BuildDialogPrompt(string dialog, string context, TopicDto? topic)
    {
        const string system = @"Ты — помощник технической поддержки Vendista. Ниже — диалог пользователя и оператора.
Предложи следующий ответ оператору: кратко, точно, по делу.
Используй только предоставленный контекст. Если данных не хватает — перечисли, чего не хватает.
Никогда не выводи RRN, ICCID, полные номера карт, CVV.";

        var topicLine = topic is null
            ? ""
            : $"\nТема обращения: {topic.Name}. Обязательные поля: {topic.RequiredFields}";

        return $"{system}\n\nКонтекст из базы знаний:\n{context}{topicLine}\n\nДиалог:\n{dialog}\n\nСледующий ответ оператора:";
    }

    private async Task<TicketDto?> GetTicketAsync(long ticketId)
    {
        await using var cmd = _ds.CreateCommand(@"
            SELECT ticket_id, client_id, topic_id, status
            FROM tickets WHERE ticket_id = @id");
        cmd.Parameters.AddWithValue("id", ticketId);
        await using var r = await cmd.ExecuteReaderAsync();
        if (!await r.ReadAsync()) return null;
        return new TicketDto(
            r.GetInt64(0),
            r.IsDBNull(1) ? null : r.GetInt32(1),
            r.GetInt32(2),
            r.GetString(3));
    }

    private async Task<List<MessageDto>> GetMessagesAsync(long ticketId)
    {
        var list = new List<MessageDto>();
        await using var cmd = _ds.CreateCommand(@"
            SELECT message_id, sender, content, created_at
            FROM ticket_messages
            WHERE ticket_id = @id
            ORDER BY created_at");
        cmd.Parameters.AddWithValue("id", ticketId);
        await using var r = await cmd.ExecuteReaderAsync();
        while (await r.ReadAsync())
        {
            list.Add(new MessageDto(
                r.GetInt64(0),
                r.GetString(1),
                r.GetString(2),
                r.GetDateTime(3)));
        }
        return list;
    }
}