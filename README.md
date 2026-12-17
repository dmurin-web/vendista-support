ETL + RAG система помощи техподдержке Vendista.

## Ѕыстрый старт (только wiki)
1. cp .env.example .env; задать PGPASSWORD
2. make up
3. make pull-model
4. make etl-wiki       # индексаци¤ wiki
5. открыть http://localhost:5000/swagger
6. открыть http://localhost/ (демо-виджет)

## API
- GET  /health
- POST /api/support/ask          {question, topicId}
- GET  /api/support/suggestion?ticketId=...   (когда подключЄн API тикетов)
- POST /api/support/rate
- GET  /api/wiki/stats
