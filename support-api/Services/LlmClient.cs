using System.Net.Http.Json;
using Vendista.Support.Api.Models;

namespace Vendista.Support.Api.Services;

public class LlmClient
{
    private readonly HttpClient _http;
    private readonly string _model;
    public LlmClient(HttpClient http, IConfiguration cfg)
    {
        _http = http;
        _http.BaseAddress = new Uri(cfg["Ollama:BaseUrl"]!);
		_http.Timeout = TimeSpan.FromMinutes(5); // или 10, если сервер слабый
        _model = cfg["Ollama:Model"]!;
    }
    public async Task<string> CompleteAsync(string prompt, int maxTokens = 512)
    {
        var payload = new OllamaRequest
        {
            model = _model,
            messages = new object[] { new { role = "user", content = prompt } },
            temperature = 0.2,
            max_tokens = maxTokens
        };
        var resp = await _http.PostAsJsonAsync("/v1/chat/completions", payload);
        resp.EnsureSuccessStatusCode();
        var data = await resp.Content.ReadFromJsonAsync<OllamaResponse>();
        return data!.Choices[0].Message.Content;
    }
}