import os, psycopg2
conn = psycopg2.connect(
    host=os.getenv("PGHOST", "localhost"), port=int(os.getenv("PGPORT", "5432")),
    dbname=os.getenv("PGDATABASE", "vendista_support"),
    user=os.getenv("PGUSER", "postgres"), password=os.getenv("PGPASSWORD", "secret"),
)
cur = conn.cursor()
cur.execute("""
    SELECT st.topic_id, st.name,
           COUNT(*) FILTER (WHERE (tm.system_response_rating->>'correct')::bool) * 1.0
             / NULLIF(COUNT(*), 0) AS accuracy
    FROM ticket_messages tm
    JOIN tickets t ON t.ticket_id = tm.ticket_id
    JOIN support_topics st ON st.topic_id = t.topic_id
    WHERE tm.system_response_rating IS NOT NULL
      AND tm.created_at > now() - interval '7 days'
    GROUP BY st.topic_id, st.name
""")
rows = cur.fetchall()
for tid, name, acc in rows:
    print(f"topic={tid} {name}: accuracy={acc}")
if rows and all(a is not None and a >= 0.95 for _, _, a in rows):
    cur.execute("UPDATE support_config SET config_value='true'::jsonb WHERE config_key='auto_mode_enabled'")
    conn.commit()
    print("auto_mode_enabled = true")
cur.close(); conn.close()