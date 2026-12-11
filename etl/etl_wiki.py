"""
ETL wiki.vendista.ru -> wiki_chunks (pgvector).
Режим: работает без API p.vendista.ru.  Достаточно доступа к wiki.
Поддерживает: sitemap.xml, одиночные URL, базовую авторизацию через WIKI_AUTH_TOKEN.
"""
import os, re, sys, time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import psycopg2
from tqdm import tqdm

PG = dict(
    host=os.getenv("PGHOST", "localhost"),
    port=int(os.getenv("PGPORT", "5432")),
    dbname=os.getenv("PGDATABASE", "vendista_support"),
    user=os.getenv("PGUSER", "postgres"),
    password=os.getenv("PGPASSWORD", "secret"),
)
EMBED_URL = os.getenv("EMBED_URL", "http://localhost:8001")
WIKI_SOURCES = os.getenv("WIKI_SOURCES", "/app/wiki_sources.txt")
AUTH_TOKEN = os.getenv("WIKI_AUTH_TOKEN", "").strip()

HEADERS = {"User-Agent": "VendistaSupportBot/1.0"}
if AUTH_TOKEN:
    HEADERS["Authorization"] = f"Bearer {AUTH_TOKEN}"

def load_sources(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "|" in line:
                url, topics = line.split("|", 1)
                topic_ids = [int(x) for x in topics.split(",") if x.strip().isdigit()]
            else:
                url, topic_ids = line, []
            out.append((url.strip(), topic_ids))
    return out

def expand_sitemap(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "xml")
        return [loc.text.strip() for loc in soup.find_all("loc")]
    except Exception as e:
        print(f"[sitemap] {url}: {e}", file=sys.stderr)
        return []

def fetch_html(url):
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.text

def extract_text(html):
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "nav", "header", "footer"]):
        tag.decompose()
    text = soup.get_text(separator="\n", strip=True)
    text = re.sub(r"\n{2,}", "\n\n", text)
    return text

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

def main():
    sources = load_sources(WIKI_SOURCES)
    urls = []
    for url, topics in sources:
        if url.endswith("sitemap.xml"):
            for u in expand_sitemap(url):
                if urlparse(u).netloc and "wiki.vendista.ru" in urlparse(u).netloc:
                    urls.append((u, topics))
        else:
            urls.append((url, topics))

    print(f"URL к обработке: {len(urls)}")
    conn = psycopg2.connect(**PG)
    cur = conn.cursor()

    for url, topic_ids in tqdm(urls, desc="ETL Wiki"):
        try:
            html = fetch_html(url)
        except Exception as e:
            print(f"[skip] {url}: {e}", file=sys.stderr)
            continue
        text = extract_text(html)
        chunks = chunk_text(text)
        if not chunks:
            continue
        try:
            vectors = embed_texts(chunks)
        except Exception as e:
            print(f"[embed fail] {url}: {e}", file=sys.stderr)
            continue
        for chunk, vec in zip(chunks, vectors):
            vec_str = "[" + ",".join(f"{x:.6f}" for x in vec) + "]"
            cur.execute("""
                INSERT INTO wiki_chunks (page_url, topic_ids, content, embedding)
                VALUES (%s, %s, %s, %s::vector)
                ON CONFLICT (page_url, md5(content)) DO NOTHING
            """, (url, topic_ids, chunk, vec_str))
        conn.commit()
        time.sleep(0.2)

    cur.close()
    conn.close()
    print("ETL wiki завершён.")

if __name__ == "__main__":
    main()