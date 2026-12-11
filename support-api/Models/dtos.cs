namespace Vendista.Support.Api.Models;

public record AskRequest(string Question, int? TopicId);
public record AskResponse(string Suggestion, bool ClarificationNeeded, string? ClarificationText, IReadOnlyList<string> Sources);
public record RatingRequest(long TicketId, string Suggestion, bool Correct, bool Unknown, string? ReferenceAnswer);
public record TicketDto(long TicketId, int? ClientId, int TopicId, string Status);
public record MessageDto(long MessageId, string Sender, string Content, DateTime CreatedAt);
public record TopicDto(int TopicId, string Name, string RequiredFields, string? ClarificationTemplate);
public record WikiChunkDto(long ChunkId, string Content, string? PageUrl);
public record SuggestionResponse(long TicketId, string Suggestion, bool ClarificationNeeded, string? ClarificationText);