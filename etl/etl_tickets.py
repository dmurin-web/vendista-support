"""
ETL тикетов p.vendista.ru. ≈сли VENDISTA_API_BASE_URL/VENDISTA_API_TOKEN
не заданы Ч скрипт штатно завершает работу (MVP-режим Ђтолько wikiї).
"""
import os, sys, requests
from datetime import date
import psycopg2

API = os.getenv("VENDISTA_API_BASE_URL", "").strip()
TOKEN = os.getenv("VENDISTA_API_TOKEN", "").strip()

if not API or not TOKEN:
    print("[etl_tickets] API p.vendista.ru не настроен Ч пропускаем (режим только wiki).")
    sys.exit(0)

HEADERS = {"Authorization": f"Bearer {TOKEN}"}
conn = psycopg2.connect(
    host=os.getenv("PGHOST", "localhost"), port=int(os.getenv("PGPORT", "5432")),
    dbname=os.getenv("PGDATABASE", "vendista_support"),
    user=os.getenv("PGUSER", "postgres"), password=os.getenv("PGPASSWORD", "secret"),
)
cur = conn.cursor()
today = date.today().isoformat()

try:
    r = requests.get(f"{API}/tickets", headers=HEADERS, params={"from": today, "to": today}, timeout=30)
    r.raise_for_status()
    for t in r.json():
        cur.execute("""
            INSERT INTO tickets (ticket_id, client_id, topic_id, status)
            VALUES (%s,%s,%s,%s)
            ON CONFLICT (ticket_id) DO UPDATE SET status = EXCLUDED.status
        """, (t["id"], t.get("clientId"), t.get("topicId"), t["status"]))
        m = requests.get(f"{API}/tickets/{t['id']}/messages", headers=HEADERS, timeout=30).json()
        for msg in m:
            cur.execute("""
                INSERT INTO ticket_messages (ticket_id, sender, content, created_at)
                VALUES (%s,%s,%s,%s)
            """, (t["id"], msg["authorType"], msg["text"], msg["createdAt"]))
    conn.commit()
finally:
    cur.close(); conn.close()