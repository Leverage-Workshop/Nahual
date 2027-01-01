#!/usr/bin/env python3
import argparse
import hashlib
import html
import mimetypes
import os
import re
import sys
from html.parser import HTMLParser
from typing import NamedTuple
import boto3
import psycopg
import requests
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import find_dotenv, load_dotenv
from pgvector.psycopg import register_vector

# Written by `neon deploy` / `neon env pull`. Variables already set in the shell win.
for _env_file in (".env.local", ".env"):
    load_dotenv(find_dotenv(_env_file, usecwd=True))

OLLAMA_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")
# Must match a bucket declared in neon.ts.
SOURCE_BUCKET = os.environ.get("RESEARCH_BUCKET", "uploads")
STORAGE_VARS = ("AWS_ENDPOINT_URL_S3", "AWS_REGION", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY")


class Source(NamedTuple):
    """An original document: raw bytes for object storage, text for embedding."""

    body: bytes
    content_type: str
    text: str


class _TextExtractor(HTMLParser):
    """Lightweight HTML-to-text extractor with zero extra dependencies."""

    def __init__(self):
        super().__init__()
        self._chunks: list[str] = []
        self._skip_depth = 0
        self._skip_tags = {"script", "style", "noscript", "svg", "nav", "footer", "header"}

    def handle_starttag(self, tag, attrs):
        if tag.lower() in self._skip_tags:
            self._skip_depth += 1
        elif tag.lower() in {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "pre", "tr"}:
            self._chunks.append("\n")

    def handle_endtag(self, tag):
        if tag.lower() in self._skip_tags and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data):
        if self._skip_depth == 0:
            text = data.strip()
            if text:
                self._chunks.append(text + " ")

    def get_text(self) -> str:
        raw = "".join(self._chunks)
        raw = html.unescape(raw)
        raw = re.sub(r"[ \t]+", " ", raw)
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        return raw.strip()


def fetch_url(url: str, max_chars: int = 120_000) -> Source:
    """Fetch a URL, keeping the original bytes alongside clean readable text."""
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; ResearchVaultBot/1.0)"
    }
    resp = requests.get(url, headers=headers, timeout=25)
    resp.raise_for_status()
    content_type = resp.headers.get("Content-Type", "")

    if "text/html" in content_type.lower() or "<html" in resp.text[:500].lower():
        parser = _TextExtractor()
        parser.feed(resp.text)
        text = parser.get_text()
    else:
        text = resp.text.strip()

    return Source(resp.content, content_type or "application/octet-stream", text[:max_chars])


def load_file(path: str) -> Source:
    with open(path, "rb") as f:
        body = f.read()
    content_type = mimetypes.guess_type(path)[0] or "text/plain"
    text = body.decode("utf-8").replace("\r\n", "\n").strip()
    return Source(body, content_type, text)


def get_storage():
    """S3 client for the Neon branch's object storage."""
    missing = [name for name in STORAGE_VARS if not os.environ.get(name)]
    if missing:
        sys.exit(f"Error: object storage is not configured; missing {', '.join(missing)}. Run `neon env pull`.")
    return boto3.client(
        "s3",
        endpoint_url=os.environ["AWS_ENDPOINT_URL_S3"],
        region_name=os.environ["AWS_REGION"],
        aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"],
        # Neon only supports SigV4 and path-style addressing.
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


def source_key_for(url: str) -> str:
    """One object per URL, so saving a URL again replaces its archived copy."""
    return f"research/{hashlib.sha256(url.encode()).hexdigest()}"


def archive_source(url: str, source: Source) -> str:
    key = source_key_for(url)
    storage = get_storage()
    try:
        storage.put_object(Bucket=SOURCE_BUCKET, Key=key, Body=source.body, ContentType=source.content_type)
    except (BotoCoreError, ClientError) as exc:
        sys.exit(f"Error: could not archive source to bucket '{SOURCE_BUCKET}': {exc}")
    return key


def presign_source(key: str, expires_in: int) -> str:
    return get_storage().generate_presigned_url(
        "get_object", Params={"Bucket": SOURCE_BUCKET, "Key": key}, ExpiresIn=expires_in
    )


def chunk_text(text: str, chunk_size: int = 1600, overlap: int = 250) -> list[str]:
    """Split text into overlapping chunks along paragraph/sentence boundaries."""
    clean = text.strip()
    if not clean:
        return []
    if len(clean) <= chunk_size:
        return [clean]

    chunks: list[str] = []
    start = 0
    text_len = len(clean)

    while start < text_len:
        end = min(start + chunk_size, text_len)
        if end < text_len:
            # Prefer breaking on paragraph, newline, or sentence boundary
            for sep in ("\n\n", "\n", ". ", " "):
                split_idx = clean.rfind(sep, start + int(chunk_size * 0.5), end)
                if split_idx != -1:
                    end = split_idx + len(sep)
                    break

        piece = clean[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= text_len:
            break
        start = max(end - overlap, start + 1)

    return chunks


def get_embeddings(texts: list[str]) -> list[list[float]]:
    """Batch-generate embeddings from local Ollama (/api/embed)."""
    if not texts:
        return []
    cleaned = [t.strip()[:8000] for t in texts]
    try:
        resp = requests.post(
            f"{OLLAMA_URL}/api/embed",
            json={"model": EMBED_MODEL, "input": cleaned},
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        if "embeddings" in data and len(data["embeddings"]) == len(cleaned):
            return data["embeddings"]
        if "embedding" in data and len(cleaned) == 1:
            return [data["embedding"]]
        raise ValueError(f"Unexpected Ollama response format: {list(data.keys())}")
    except requests.RequestException as exc:
        print(f"Error connecting to Ollama at {OLLAMA_URL}: {exc}", file=sys.stderr)
        sys.exit(1)


def get_conn():
    """Open a pooled connection, creating or upgrading the schema first if needed."""
    override = os.environ.get("NEON_DATABASE_URL")
    db_url = override or os.environ.get("DATABASE_URL")
    if not db_url:
        sys.exit("Error: DATABASE_URL is not set. Run `neon env pull`.")
    # Neon recommends a direct connection for DDL. NEON_DATABASE_URL may name another
    # database, so never pair it with this project's unpooled URL.
    ddl_url = override or os.environ.get("DATABASE_URL_UNPOOLED") or db_url

    conn = psycopg.connect(db_url)
    if not schema_ready(conn):
        with psycopg.connect(ddl_url) as ddl_conn:
            init_schema(ddl_conn)
    register_vector(conn)
    return conn


def schema_ready(conn) -> bool:
    """True once init_schema has run; it commits atomically, so its last addition is enough."""
    row = conn.execute(
        """
        SELECT EXISTS (
            SELECT 1 FROM pg_attribute
            WHERE attrelid = to_regclass('saved_research')
              AND attname = 'source_key' AND NOT attisdropped
        );
        """
    ).fetchone()
    conn.commit()
    return row[0]


def init_schema(conn):
    """Ensure parent saved_research and child research_chunks tables + indexes exist."""
    with conn.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_research (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                url TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                topic_tags TEXT DEFAULT '',
                key_takeaways TEXT NOT NULL,
                full_text TEXT,
                embedding vector(768) NOT NULL,
                fts_doc tsvector GENERATED ALWAYS AS (
                    setweight(to_tsvector('english', coalesce(title, '')), 'A') ||
                    setweight(to_tsvector('english', coalesce(topic_tags, '')), 'B') ||
                    setweight(to_tsvector('english', coalesce(key_takeaways, '')), 'C')
                ) STORED,
                saved_at TIMESTAMPTZ DEFAULT NOW()
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS research_chunks (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                research_id UUID NOT NULL REFERENCES saved_research(id) ON DELETE CASCADE,
                chunk_index INTEGER NOT NULL,
                chunk_text TEXT NOT NULL,
                embedding vector(768) NOT NULL,
                fts_doc tsvector GENERATED ALWAYS AS (
                    to_tsvector('english', coalesce(chunk_text, ''))
                ) STORED,
                UNIQUE (research_id, chunk_index)
            );
            """
        )
        cur.execute(
            """
            CREATE INDEX IF NOT EXISTS saved_research_embedding_idx
            ON saved_research USING hnsw (embedding vector_cosine_ops)
            WITH (m = 16, ef_construction = 64);
            """
        )
        cur.execute(
            """
            CREATE INDEX IF NOT EXISTS saved_research_fts_idx
            ON saved_research USING gin (fts_doc);
            """
        )
        cur.execute(
            """
            CREATE INDEX IF NOT EXISTS research_chunks_embedding_idx
            ON research_chunks USING hnsw (embedding vector_cosine_ops)
            WITH (m = 16, ef_construction = 64);
            """
        )
        cur.execute(
            """
            CREATE INDEX IF NOT EXISTS research_chunks_fts_idx
            ON research_chunks USING gin (fts_doc);
            """
        )
        # Object storage key of the archived original; NULL for takeaways-only saves.
        cur.execute("ALTER TABLE saved_research ADD COLUMN IF NOT EXISTS source_key TEXT;")
    conn.commit()


def save_item(args):
    source = None
    if args.file:
        source = load_file(args.file)
    elif args.fetch:
        try:
            print(f"Fetching full content from {args.url}...")
            source = fetch_url(args.url)
        except Exception as exc:
            print(f"Warning: Could not fetch URL ({exc}); saving takeaways only.", file=sys.stderr)

    raw_page_text = source.text if source else None
    summary_doc = f"search_document: Title: {args.title}\nTags: {args.tags}\nTakeaways: {args.takeaways}"
    chunks = chunk_text(raw_page_text, chunk_size=args.chunk_size, overlap=args.chunk_overlap) if raw_page_text else []
    chunk_docs = [f"search_document: {args.title} (Part {i + 1})\n{c}" for i, c in enumerate(chunks)]

    all_embeddings = get_embeddings([summary_doc] + chunk_docs)
    summary_embedding = all_embeddings[0]
    chunk_embeddings = all_embeddings[1:]

    # Upload before the insert so a row never points at an object that does not exist.
    source_key = archive_source(args.url, source) if source else None

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO saved_research (url, title, topic_tags, key_takeaways, full_text, source_key, embedding, saved_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
                ON CONFLICT (url) DO UPDATE SET
                    title = EXCLUDED.title,
                    topic_tags = EXCLUDED.topic_tags,
                    key_takeaways = EXCLUDED.key_takeaways,
                    full_text = COALESCE(EXCLUDED.full_text, saved_research.full_text),
                    source_key = COALESCE(EXCLUDED.source_key, saved_research.source_key),
                    embedding = EXCLUDED.embedding,
                    saved_at = NOW()
                RETURNING id;
                """,
                (args.url, args.title, args.tags, args.takeaways, raw_page_text, source_key, summary_embedding),
            )
            research_id = cur.fetchone()[0]

            if chunks:
                cur.execute("DELETE FROM research_chunks WHERE research_id = %s;", (research_id,))
                for idx, (c_text, c_emb) in enumerate(zip(chunks, chunk_embeddings)):
                    cur.execute(
                        """
                        INSERT INTO research_chunks (research_id, chunk_index, chunk_text, embedding)
                        VALUES (%s, %s, %s, %s);
                        """,
                        (research_id, idx, c_text, c_emb),
                    )
        conn.commit()

    chunk_msg = f" + {len(chunks)} embedded page chunks" if chunks else ""
    source_msg = " + archived original" if source_key else ""
    print(f"Saved to Neon research vault: {args.title} ({args.url}){chunk_msg}{source_msg}")


def show_source(args):
    """Print a temporary download link for the archived original of a saved URL."""
    with get_conn() as conn:
        row = conn.execute("SELECT source_key FROM saved_research WHERE url = %s;", (args.url,)).fetchone()
    if row is None:
        sys.exit(f"Error: {args.url} is not in the vault.")
    if row[0] is None:
        sys.exit(f"Error: {args.url} has no archived original; save it again with --fetch or --file.")
    print(presign_source(row[0], args.expires_in))


def search_items(args):
    query_embedding = get_embeddings([f"search_query: {args.query}"])[0]

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                WITH summary_sem AS (
                    SELECT
                        id AS research_id,
                        NULL::int AS chunk_index,
                        key_takeaways AS snippet,
                        1 - (embedding <=> %s::vector) AS cosine_sim,
                        ROW_NUMBER() OVER (ORDER BY embedding <=> %s::vector) AS rank
                    FROM saved_research
                    WHERE 1 - (embedding <=> %s::vector) >= %s
                    ORDER BY embedding <=> %s::vector
                    LIMIT 20
                ),
                summary_kw AS (
                    SELECT
                        id AS research_id,
                        NULL::int AS chunk_index,
                        key_takeaways AS snippet,
                        ROW_NUMBER() OVER (
                            ORDER BY ts_rank_cd(fts_doc, websearch_to_tsquery('english', %s)) DESC
                        ) AS rank
                    FROM saved_research
                    WHERE fts_doc @@ websearch_to_tsquery('english', %s)
                    LIMIT 20
                ),
                chunk_sem AS (
                    SELECT
                        research_id,
                        chunk_index,
                        chunk_text AS snippet,
                        1 - (embedding <=> %s::vector) AS cosine_sim,
                        ROW_NUMBER() OVER (ORDER BY embedding <=> %s::vector) AS rank
                    FROM research_chunks
                    WHERE 1 - (embedding <=> %s::vector) >= %s
                    ORDER BY embedding <=> %s::vector
                    LIMIT 20
                ),
                chunk_kw AS (
                    SELECT
                        research_id,
                        chunk_index,
                        chunk_text AS snippet,
                        ROW_NUMBER() OVER (
                            ORDER BY ts_rank_cd(fts_doc, websearch_to_tsquery('english', %s)) DESC
                        ) AS rank
                    FROM research_chunks
                    WHERE fts_doc @@ websearch_to_tsquery('english', %s)
                    LIMIT 20
                ),
                combined_candidates AS (
                    SELECT research_id, chunk_index, snippet, cosine_sim,
                           (1.0 / (%s + rank)) * %s AS score
                    FROM summary_sem
                    UNION ALL
                    SELECT research_id, chunk_index, snippet, 0.0 AS cosine_sim,
                           (1.0 / (%s + rank)) * %s AS score
                    FROM summary_kw
                    UNION ALL
                    SELECT research_id, chunk_index, snippet, cosine_sim,
                           (1.0 / (%s + rank)) * %s AS score
                    FROM chunk_sem
                    UNION ALL
                    SELECT research_id, chunk_index, snippet, 0.0 AS cosine_sim,
                           (1.0 / (%s + rank)) * %s AS score
                    FROM chunk_kw
                ),
                aggregated AS (
                    SELECT
                        research_id,
                        chunk_index,
                        MAX(snippet) AS snippet,
                        MAX(cosine_sim) AS max_cosine,
                        SUM(score) AS rrf_score
                    FROM combined_candidates
                    GROUP BY research_id, chunk_index
                )
                SELECT
                    r.url,
                    r.title,
                    r.topic_tags,
                    r.saved_at,
                    a.chunk_index,
                    a.snippet,
                    a.max_cosine,
                    a.rrf_score
                FROM aggregated a
                JOIN saved_research r ON r.id = a.research_id
                ORDER BY a.rrf_score DESC
                LIMIT %s;
                """,
                (
                    query_embedding, query_embedding, query_embedding, args.min_sim, query_embedding,
                    args.query, args.query,
                    query_embedding, query_embedding, query_embedding, args.min_sim, query_embedding,
                    args.query, args.query,
                    args.rrf_k, args.semantic_weight,
                    args.rrf_k, args.keyword_weight,
                    args.rrf_k, args.semantic_weight,
                    args.rrf_k, args.keyword_weight,
                    args.limit,
                ),
            )
            rows = cur.fetchall()

    if not rows:
        print("No matching research found in Neon vault.")
        return

    for url, title, tags, saved_at, chunk_idx, snippet, sim, rrf_score in rows:
        date_str = saved_at.strftime("%Y-%m-%d")
        source_type = f"Chunk #{chunk_idx + 1}" if chunk_idx is not None else "Curated Summary"
        preview = snippet if len(snippet) <= 650 else snippet[:650].rstrip() + "..."
        print(
            f"- [{title}]({url}) [{source_type}] (RRF: {rrf_score:.4f} | Cosine: {sim:.2f} | Tags: {tags} | Saved: {date_str})\n"
            f"  {preview}\n"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Neon pgvector + tsvector Hybrid RAG research vault CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_save = sub.add_parser("save", help="Embed via Ollama and upsert a curated research finding")
    p_save.add_argument("--url", required=True)
    p_save.add_argument("--title", required=True)
    p_save.add_argument("--tags", default="")
    p_save.add_argument("--takeaways", required=True)
    p_save.add_argument("--fetch", action="store_true", help="Fetch full URL text, chunk, and embed")
    p_save.add_argument("--file", default="", help="Optional local text/markdown file to chunk and embed")
    p_save.add_argument("--chunk-size", type=int, default=1600, help="Target characters per chunk")
    p_save.add_argument("--chunk-overlap", type=int, default=250, help="Overlap characters between chunks")
    p_save.set_defaults(func=save_item)

    p_search = sub.add_parser("search", help="Hybrid RAG search across summaries & page chunks")
    p_search.add_argument("query")
    p_search.add_argument("--limit", type=int, default=5)
    p_search.add_argument("--min-sim", type=float, default=0.55, help="Minimum cosine similarity threshold")
    p_search.add_argument("--rrf-k", type=int, default=60, help="Reciprocal Rank Fusion smoothing constant")
    p_search.add_argument("--semantic-weight", type=float, default=1.0, help="Weight for pgvector semantic rank")
    p_search.add_argument("--keyword-weight", type=float, default=1.0, help="Weight for tsvector keyword rank")
    p_search.set_defaults(func=search_items)

    p_source = sub.add_parser("source", help="Print a temporary download link for an archived original")
    p_source.add_argument("url")
    p_source.add_argument("--expires-in", type=int, default=3600, help="Link lifetime in seconds")
    p_source.set_defaults(func=show_source)

    args = parser.parse_args()
    args.func(args)
