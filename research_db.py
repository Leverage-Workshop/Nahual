#!/usr/bin/env python3
import argparse
import html
import os
import re
import sys
from html.parser import HTMLParser
import psycopg
import requests
from pgvector.psycopg import register_vector

DB_URL = os.environ.get("NEON_DATABASE_URL") or os.environ.get("DATABASE_URL")
OLLAMA_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")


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


def fetch_url_text(url: str, max_chars: int = 120_000) -> str:
    """Fetch a URL and extract clean readable text."""
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; ResearchVaultBot/1.0)"
    }
    resp = requests.get(url, headers=headers, timeout=25)
    resp.raise_for_status()
    content_type = resp.headers.get("Content-Type", "").lower()

    if "text/html" in content_type or "<html" in resp.text[:500].lower():
        parser = _TextExtractor()
        parser.feed(resp.text)
        text = parser.get_text()
    else:
        text = resp.text.strip()

    return text[:max_chars]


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
    if not DB_URL:
        print("Error: NEON_DATABASE_URL is not set.", file=sys.stderr)
        sys.exit(1)
    conn = psycopg.connect(DB_URL)
    register_vector(conn)
    return conn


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
    conn.commit()


def save_item(args):
    raw_page_text = None
    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            raw_page_text = f.read().strip()
    elif args.fetch:
        try:
            print(f"Fetching full content from {args.url}...")
            raw_page_text = fetch_url_text(args.url)
        except Exception as exc:
            print(f"Warning: Could not fetch URL ({exc}); saving takeaways only.", file=sys.stderr)

    summary_doc = f"search_document: Title: {args.title}\nTags: {args.tags}\nTakeaways: {args.takeaways}"
    chunks = chunk_text(raw_page_text, chunk_size=args.chunk_size, overlap=args.chunk_overlap) if raw_page_text else []
    chunk_docs = [f"search_document: {args.title} (Part {i + 1})\n{c}" for i, c in enumerate(chunks)]

    all_embeddings = get_embeddings([summary_doc] + chunk_docs)
    summary_embedding = all_embeddings[0]
    chunk_embeddings = all_embeddings[1:]

    with get_conn() as conn:
        init_schema(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO saved_research (url, title, topic_tags, key_takeaways, full_text, embedding, saved_at)
                VALUES (%s, %s, %s, %s, %s, %s, NOW())
                ON CONFLICT (url) DO UPDATE SET
                    title = EXCLUDED.title,
                    topic_tags = EXCLUDED.topic_tags,
                    key_takeaways = EXCLUDED.key_takeaways,
                    full_text = COALESCE(EXCLUDED.full_text, saved_research.full_text),
                    embedding = EXCLUDED.embedding,
                    saved_at = NOW()
                RETURNING id;
                """,
                (args.url, args.title, args.tags, args.takeaways, raw_page_text, summary_embedding),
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
    print(f"Saved to Neon research vault: {args.title} ({args.url}){chunk_msg}")


def search_items(args):
    query_embedding = get_embeddings([f"search_query: {args.query}"])[0]

    with get_conn() as conn:
        init_schema(conn)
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

    args = parser.parse_args()
    args.func(args)
