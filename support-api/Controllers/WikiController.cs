using Microsoft.AspNetCore.Mvc;
using Npgsql;

namespace Vendista.Support.Api.Controllers;

[ApiController]
[Route("api/wiki")]
public class WikiController : ControllerBase
{
    private readonly NpgsqlDataSource _ds;
    public WikiController(NpgsqlDataSource ds) => _ds = ds;

    [HttpGet("stats")]
    public async Task<IActionResult> Stats()
    {
        await using var cmd = _ds.CreateCommand(
            "SELECT COUNT(*), COUNT(DISTINCT page_url), MAX(chunk_id) FROM wiki_chunks");
        await using var r = await cmd.ExecuteReaderAsync();
        await r.ReadAsync();
        return Ok(new {
            chunks = r.GetInt64(0),
            pages = r.GetInt64(1),
            last_chunk_id = r.IsDBNull(2) ? 0 : r.GetInt64(2)
        });
    }
}