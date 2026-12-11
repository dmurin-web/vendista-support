namespace Vendista.Support.Api.Models;

public class OllamaRequest
{
    public string model { get; set; } = "";
    public object[] messages { get; set; } = Array.Empty<object>();
    public double temperature { get; set; } = 0.2;
    public int max_tokens { get; set; } = 512;
}

public class OllamaResponse
{
    public Choice[] Choices { get; set; } = Array.Empty<Choice>();
}
public class Choice { public Message Message { get; set; } = new(); }
public class Message { public string Content { get; set; } = ""; }

public class EmbedRequest { public string[] texts { get; set; } = Array.Empty<string>(); }
public class EmbedResponse { public List<List<float>> Embeddings { get; set; } = new(); }