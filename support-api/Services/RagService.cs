using Npgsql;
using Pgvector;
using Vendista.Support.Api.Models;

namespace Vendista.Support.Api.Services;

public class RagService
{
    private readonly NpgsqlDataSource _ds;
    private readonly EmbedClient _embed;
    public RagService(NpgsqlDataSource ds, EmbedClient embed) { _ds = ds; _embed = embed; }

    public async Task<List<WikiChunkDto>> SearchAsync(string query, int? topicId, int topK = 5)
    {
        var vec = new Vector((await _embed.EmbedAsync(query)).ToArray());
        var sql = topicId.HasValue
            ? @"SELECT chunk_id, content, page_url FROM wiki_chunks
                WHERE topic_ids @> ARRAY[@topic]::int[]
                ORDER BY embedding <=> @vec LIMIT @k"
            : @"SELECT chunk_id, content, page_url FROM wiki_chunks
                ORDER BY embedding <=> @vec LIMIT @k";

        await using var cmd = _ds.CreateCommand(sql);
        cmd.Parameters.AddWithValue("vec", vec);
        cmd.Parameters.AddWithValue("k", topK);
        if (topicId.HasValue) cmd.Parameters.AddWithValue("topic", topicId.Value);

        var list = new List<WikiChunkDto>();
        await using var r = await cmd.ExecuteReaderAsync();
        while (await r.ReadAsync())
            list.Add(new WikiChunkDto(r.GetInt64(0), r.GetString(1),
                r.IsDBNull(2) ? null : r.GetString(2)));
        return list;
    }
}