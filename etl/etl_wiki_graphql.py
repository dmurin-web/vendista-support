"""
ETL Wiki.js via GraphQL API -> wiki_chunks (pgvector).
With topic mapping by page.path.
"""
import os, sys, time, re
import requests
import psycopg2

WIKIJS_URL = os.getenv("WIKIJS_URL", "https://wiki.vendista.ru").rstrip("/")
WIKIJS_TOKEN = os.getenv("WIKIJS_TOKEN", "").strip()
EMBED_URL = os.getenv("EMBED_URL", "http://localhost:8001")

if not WIKIJS_TOKEN:
    print("[etl_wiki_graphql] WIKIJS_TOKEN not set", file=sys.stderr)
    sys.exit(1)

GRAPHQL_URL = f"{WIKIJS_URL}/graphql"
HEADERS = {
    "Authorization": f"Bearer {WIKIJS_TOKEN}",
    "Content-Type": "application/json",
}

PG = dict(
    host=os.getenv("PGHOST", "localhost"),
    port=int(os.getenv("PGPORT", "5432")),
    dbname=os.getenv("PGDATABASE", "vendista_support"),
    user=os.getenv("PGUSER", "postgres"),
    password=os.getenv("PGPASSWORD", "secret"),
)

# --- Topic mapping rules -----------------------------------------------------
# Order matters: first match wins. topic_ids from support_topics.
TOPIC_RULES = [
    (re.compile(r"(sim|gsm|connection|network|signal|iccid)", re.I), [3]),
    (re.compile(r"(tid|mid|acquir|bank|processing|merchant)", re.I), [5, 6]),
    (re.compile(r"(machine|avtomat|vending|matrix|planogram)", re.I), [4]),
    (re.compile(r"(move|transfer|relocat|perenos)", re.I), [7]),
    (re.compile(r"(terminal|kassa|fiscal|check|receipt|payment|pay)", re.I), [1]),
]

def map_topic_ids(path: str) -> list[int]:
    for pattern, ids in TOPIC_RULES:
        if pattern.search(path or ""):
            return ids
    return [2]  # Прочие

# --- GraphQL ----------------------------------------------------------------
def gql(query, variables=None):
    r = requests.post(GRAPHQL_URL, json={"query": query, "variables": variables or {}},
                      headers=HEADERS, timeout=30)
    r.raise_for_status()
    data = r.json()
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]

def list_pages():
    return gql("{ pages { list { id path title } } }")["pages"]["list"]

def get_page_content(page_id):
    q = """
    query($id: Int!) {
      pages { single(id: $id) { id path title content } }
    }
    """
    return gql(q, {"id": page_id})["pages"]["single"]

# --- Chunking / embedding ---------------------------------------------------
def chunk_text(text, max_words=350, overlap=50):
    words = text.split()
    chunks, i = [], 0
    while i < len(words):
        chunk = " ".join(words[i:i + max_words])
        chunks.append(chunk)
        if i + max_words >= len(words):
            break
        i += max_words - overlap
    return [c for c in chunks if len(c) > 80]

def embed_texts(texts):
    r = requests.post(f"{EMBED_URL}/embed", json={"texts": texts}, timeout=120)
    r.raise_for_status()
    return r.json()["embeddings"]

# --- Main -------------------------------------------------------------------
def main():
    pages = list_pages()
    print(f"Pages found: {len(pages)}")

    conn = psycopg2.connect(**PG)
    cur = conn.cursor()

    stats = {}
    for p in pages:
        page_id = p["id"]
        path = p.get("path") or ""
        try:
            page = get_page_content(page_id)
        except Exception as e:
            print(f"[skip] page {page_id} ({path}): {e}", file=sys.stderr)
            continue

        content = page.get("content") or ""
        if len(content) < 80:
            continue

        chunks = chunk_text(content)
        if not chunks:
            continue

        try:
            vectors = embed_texts(chunks)
        except Exception as e:
            print(f"[embed fail] page {page_id}: {e}", file=sys.stderr)
            continue

        url = f"{WIKIJS_URL}/{path}"
        topic_ids = map_topic_ids(path)
        stats[tuple(topic_ids)] = stats.get(tuple(topic_ids), 0) + len(chunks)

        for chunk, vec in zip(chunks, vectors):
            vec_str = "[" + ",".join(f"{x:.6f}" for x in vec) + "]"
            cur.execute("""
                INSERT INTO wiki_chunks (page_url, topic_ids, content, embedding)
                VALUES (%s, %s, %s, %s::vector)
                ON CONFLICT DO NOTHING
            """, (url, topic_ids, chunk, vec_str))
        conn.commit()
        print(f"[ok] page {page_id} ({path}) -> topics {topic_ids}: {len(chunks)} chunks")
        time.sleep(0.1)

    cur.close()
    conn.close()
    print("Topic distribution (chunks per topic set):")
    for k, v in sorted(stats.items()):
        print(f"  topics {list(k)}: {v} chunks")
    print("ETL Wiki.js (GraphQL) done.")

if __name__ == "__main__":
    main()