using System.Net.Http.Json;
using Vendista.Support.Api.Models;

namespace Vendista.Support.Api.Services;

public class EmbedClient
{
    private readonly HttpClient _http;
    public EmbedClient(HttpClient http, IConfiguration cfg)
    {
        _http = http;
        _http.BaseAddress = new Uri(cfg["Embed:BaseUrl"]!);
    }
    public async Task<List<float>> EmbedAsync(string text)
    {
        var resp = await _http.PostAsJsonAsync("/embed", new EmbedRequest { texts = new[] { text } });
        resp.EnsureSuccessStatusCode();
        var data = await resp.Content.ReadFromJsonAsync<EmbedResponse>();
        return data!.Embeddings[0];
    }
}