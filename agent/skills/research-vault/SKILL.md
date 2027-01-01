---
name: research-vault
description: Research vault for any topic, technical or not. Run hybrid semantic and keyword RAG search over saved research in Neon pgvector before calling Exa MCP tools, and save Exa findings that are relevant or useful to the search (with optional full-page fetching and automatic chunking) for future reuse.
---

# Research Vault Workflow (Neon Hybrid RAG + Ollama)

## 1. Check the Vault Before Spending Exa Credits
Before calling `mcp__exa__*` tools (`web_search_exa`, `web_fetch_exa`, etc.) for a topic, run a hybrid RAG lookup against the Neon research vault:

```bash
uv run python agent/skills/research-vault/scripts/research_db.py search "<natural language query or key terms>"
```

- If the returned matches (curated takeaways or full-page chunks) answer the question or provide the needed reference, reuse them directly instead of running duplicate Exa searches.
- Only call Exa MCP tools when the vault has no matching results or the saved findings are outdated.

## 2. Save Relevant Findings
During or after Exa research, **save** any source that is relevant or useful to what the user is searching for, whatever the subject or format: articles, studies, guides, news, reviews, product or company pages, documentation, and so on. Judge a source by whether it helps with the user's question, not by its topic or how technical it is.

**Skip** only pages that don't help: off-topic results, dead ends, SEO filler, or pages that repeat what is already saved.

### Option A: Save Curated Takeaways Only (Fast, High-Signal)
```bash
uv run python agent/skills/research-vault/scripts/research_db.py save \
  --url "<source_url>" \
  --title "<clean_title>" \
  --tags "<comma,separated,tags>" \
  --takeaways "<concise summary of the points that matter for the search: facts, figures, findings, opinions, steps, or examples>"
```

### Option B: Save Curated Takeaways + Fetch & Chunk Full Page Content
When a page has more useful detail than the takeaways can hold (such as a long article, report, guide, or documentation), pass `--fetch` so the CLI automatically fetches the URL, strips boilerplate, splits the text into overlapping chunks, embeds each chunk via Ollama, and stores them alongside the parent record:

```bash
uv run python agent/skills/research-vault/scripts/research_db.py save \
  --url "<source_url>" \
  --title "<clean_title>" \
  --tags "<comma,separated,tags>" \
  --takeaways "<concise summary>" \
  --fetch
```

`--fetch` and `--file` also archive the original page or file in Neon Object Storage. To get a temporary download link for it:

```bash
uv run python agent/skills/research-vault/scripts/research_db.py source "<source_url>"
```
