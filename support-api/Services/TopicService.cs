using Npgsql;
using Vendista.Support.Api.Models;

namespace Vendista.Support.Api.Services;

public class TopicService
{
    private readonly NpgsqlDataSource _ds;
    public TopicService(NpgsqlDataSource ds) => _ds = ds;

    public async Task<TopicDto?> GetAsync(int topicId)
    {
        await using var cmd = _ds.CreateCommand(
            "SELECT topic_id, name, required_fields::text, clarification_template FROM support_topics WHERE topic_id=@id");
        cmd.Parameters.AddWithValue("id", topicId);
        await using var r = await cmd.ExecuteReaderAsync();
        if (!await r.ReadAsync()) return null;
        return new TopicDto(r.GetInt32(0), r.GetString(1), r.GetString(2),
            r.IsDBNull(3) ? null : r.GetString(3));
    }
}