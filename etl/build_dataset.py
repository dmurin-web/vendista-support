import os, json, psycopg2
conn = psycopg2.connect(
    host=os.getenv("PGHOST", "localhost"), port=int(os.getenv("PGPORT", "5432")),
    dbname=os.getenv("PGDATABASE", "vendista_support"),
    user=os.getenv("PGUSER", "postgres"), password=os.getenv("PGPASSWORD", "secret"),
)
cur = conn.cursor()
cur.execute("""
    SELECT question, context, reference_answer
    FROM training_samples
    WHERE can_use_for_training = true AND reference_answer IS NOT NULL
""")
rows = cur.fetchall()
out = "/app/artifacts/lora_dataset.jsonl"
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w", encoding="utf-8") as f:
    for q, ctx, ref in rows:
        f.write(json.dumps({
            "instruction": "Ты — помощник техподдержки Vendista. Ответь по контексту.",
            "input": f"Вопрос: {q}\nИстория диалога:\n{ctx}",
            "output": ref,
        }, ensure_ascii=False) + "\n")
print(f"Готово: {len(rows)} примеров -> {out}")
cur.close(); conn.close()