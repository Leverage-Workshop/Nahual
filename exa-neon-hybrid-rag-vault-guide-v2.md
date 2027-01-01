# Selective Exa Research Vault with Neon Hybrid RAG (`pgvector` + `tsvector`), Chunking & Local Ollama

This setup gives Claude Code (and compatible coding agents) a persistent, zero-API-cost research vault using **Neon Postgres (`pgvector` + `tsvector` Hybrid Search via Reciprocal Rank Fusion)** and **local Ollama (`nomic-embed-text`)**. It supports both **high-signal curated summaries** and **full-page URL fetching with overlapping text chunking**.

---

## Directory Structure

Place the two downloaded files (`SKILL.md` and `research_db.py`) into your repository as follows:

```text
your-repo/
└── agent/
    └── skills/
        └── research-vault/
            ├── SKILL.md
            └── scripts/
                └── research_db.py
```

---

## Step 1: Set Up Local Ollama (`nomic-embed-text`)

1. Ensure [Ollama](https://ollama.com) is running locally on port `11434`.
2. Pull the 768-dimensional `nomic-embed-text` model:

```bash
ollama pull nomic-embed-text
```

---

## Step 2: Install Dependencies & Configure Environment

1. Install the required Python packages:

```bash
uv pip install "psycopg[binary]" pgvector requests boto3 python-dotenv
# Or with pip:
# pip install "psycopg[binary]" pgvector requests boto3 python-dotenv
# In this repo, `uv sync` installs the locked versions instead.
```

2. Provision Neon and pull its credentials. `neon deploy` creates the bucket declared in `neon.ts` and writes `DATABASE_URL`, `DATABASE_URL_UNPOOLED`, and the `AWS_*` storage variables to `.env.local`, which the script loads automatically (keep that file out of git):

```bash
neon deploy
```

Optional overrides, shown with their defaults. `NEON_DATABASE_URL`, if set, takes precedence over `DATABASE_URL`:

```bash
export RESEARCH_BUCKET="uploads"
export OLLAMA_BASE_URL="http://localhost:11434"
export OLLAMA_EMBED_MODEL="nomic-embed-text"
```

*(Note: `research_db.py` automatically creates the `vector` extension, `saved_research` parent table, `research_chunks` child table, HNSW vector indexes, and GIN full-text indexes on its first run—no manual SQL migration step required.)*

---

## Step 3: Make Executable & Link for Claude Code

1. Make `research_db.py` executable:

```bash
chmod +x agent/skills/research-vault/scripts/research_db.py
```

2. Symlink `agent/skills/research-vault` into `.claude/skills/` so Claude Code auto-discovers it:

```bash
mkdir -p .claude/skills
ln -s ../../agent/skills/research-vault .claude/skills/research-vault
```

---

## Step 4: Verify Saving, Chunking & Hybrid Search

```bash
# 1. Save a curated finding AND fetch/chunk/embed the full webpage
uv run python agent/skills/research-vault/scripts/research_db.py save \
  --url "https://neon.tech/docs/extensions/pgvector" \
  --title "Neon pgvector Documentation" \
  --tags "neon,postgres,pgvector,rag" \
  --takeaways "Neon supports pgvector with HNSW and IVFFlat indexes for cosine, L2, and inner-product vector search." \
  --fetch

# 2. Run hybrid RAG search across both curated takeaways and full-page chunks
uv run python agent/skills/research-vault/scripts/research_db.py search "how to create an HNSW cosine index in serverless postgres"
```
