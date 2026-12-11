using Npgsql;
using Pgvector.Npgsql;
using Vendista.Support.Api.Services;

var builder = WebApplication.CreateBuilder(args);

// ---------------------------------------------------------------------
// PostgreSQL + pgvector
// ---------------------------------------------------------------------
var connStr = builder.Configuration.GetConnectionString("Postgres")
    ?? throw new InvalidOperationException("ConnectionStrings:Postgres is not configured");

var dsBuilder = new NpgsqlDataSourceBuilder(connStr);
dsBuilder.UseVector();
var dataSource = dsBuilder.Build();
builder.Services.AddSingleton(dataSource);

// ---------------------------------------------------------------------
// HTTP-клиенты: Ollama (LLM) и embed-service
// ---------------------------------------------------------------------
builder.Services.AddHttpClient<EmbedClient>();

builder.Services.AddHttpClient<LlmClient>(client =>
{
    // На CPU-инференсе ответ может занимать минуты.
    // Ставим 10 минут, чтобы не ловить TaskCanceledException.
    client.Timeout = TimeSpan.FromMinutes(10);
});

// ---------------------------------------------------------------------
// Сервисы
// ---------------------------------------------------------------------
builder.Services.AddScoped<RagService>();
builder.Services.AddScoped<TopicService>();

// ---------------------------------------------------------------------
// CORS: виджет на localhost:80 должен иметь доступ к API на localhost:5000
// ---------------------------------------------------------------------
builder.Services.AddCors(options =>
{
    options.AddDefaultPolicy(policy =>
    {
        policy.WithOrigins(
                "http://localhost",
                "http://localhost:80",
                "http://127.0.0.1",
                "http://127.0.0.1:80")
              .AllowAnyHeader()
              .AllowAnyMethod();
    });
});

// ---------------------------------------------------------------------
// MVC + Swagger
// ---------------------------------------------------------------------
builder.Services.AddControllers();
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();

var app = builder.Build();

// ---------------------------------------------------------------------
// Pipeline
// ---------------------------------------------------------------------
app.UseSwagger();
app.UseSwaggerUI();

// CORS должен идти до MapControllers, чтобы предварительный OPTIONS
// обрабатывался корректно.
app.UseCors();

app.MapControllers();

app.Run();