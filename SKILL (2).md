---
name: research-vault
description: Run hybrid semantic and keyword RAG search over saved research in Neon pgvector before calling Exa MCP tools, and selectively save worthwhile Exa findings (with optional full-page fetching and automatic chunking) for future reuse.
---

# Research Vault Workflow (Neon Hybrid RAG + Ollama)

## 1. Check the Vault Before Spending Exa Credits
Before calling `mcp__exa__*` tools (`web_search_exa`, `web_fetch_exa`, etc.) for a topic, run a hybrid RAG lookup against the Neon research vault:

```bash
python3 agent/skills/research-vault/scripts/research_db.py search "<natural language query or key terms>"
```

- If the returned matches (curated takeaways or full-page chunks) answer the question or provide the needed reference, reuse them directly instead of running duplicate Exa searches.
- Only call Exa MCP tools when the vault has no matching results or the saved findings are outdated.

## 2. Selectively Save Worthwhile Findings
During or after Exa research, act as a strict editorial filter. **Only save** sources that have lasting reference value (authoritative documentation, working implementation patterns, architecture decisions, or verified technical facts). **Skip** SEO fluff, dead ends, or redundant pages.

### Option A: Save Curated Takeaways Only (Fast, High-Signal)
```bash
python3 agent/skills/research-vault/scripts/research_db.py save \
  --url "<source_url>" \
  --title "<clean_title>" \
  --tags "<comma,separated,tags>" \
  --takeaways "<concise, high-signal summary of facts, schemas, or code patterns>"
```

### Option B: Save Curated Takeaways + Fetch & Chunk Full Page Content
When a page contains rich reference material (such as long documentation or implementation specs) worth indexing in detail, pass `--fetch` so the CLI automatically fetches the URL, strips boilerplate, splits the text into overlapping chunks, embeds each chunk via Ollama, and stores them alongside the parent record:

```bash
python3 agent/skills/research-vault/scripts/research_db.py save \
  --url "<source_url>" \
  --title "<clean_title>" \
  --tags "<comma,separated,tags>" \
  --takeaways "<concise summary>" \
  --fetch
```
