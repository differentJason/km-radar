# Focus lens: docs on Backstage TechDocs, search through Glean, evals in a notebook

A worked example. Copy it over focus.md if your setup is similar, then adjust.

## Who is reading
A knowledge-management professional (former technical writer). They are moving to
"context engineering": making content agent-consumable first, building documentation and
knowledge harnesses for agents, and writing evals for all of it. They want signal, not news.

## Our stack
Docs live on a **Backstage platform using TechDocs (MkDocs)**. Enterprise search and
retrieval for those docs runs through **Glean**.

## What matters (most important first)
1. **Agent-consumable content**: llms.txt, AGENTS.md / CLAUDE.md, markdown-per-page, chunking,
   frontmatter and metadata, structure that survives retrieval. Anything about how content
   authored as MkDocs markdown gets indexed and retrieved.
2. **Glean**: search and relevance behaviour, indexing and connectors (especially Backstage,
   TechDocs and markdown sources), the Glean MCP server, Glean Agents, permissions, and how
   document structure or metadata affects ranking and answers. Glean is where the content is
   consumed, so treat any Glean change as high priority.
3. **Backstage / TechDocs / MkDocs toolchain**: TechDocs search and AI features,
   `mkdocs-techdocs-core` and plugin compatibility, `techdocs-cli`, catalog metadata.
   Watch item: MkDocs is unmaintained, Material for MkDocs is in maintenance mode, and
   Backstage has discussed Zensical as the TechDocs engine (backstage/backstage#33990).
   Treat migration news as ACT or WATCH.
4. **Harnesses**: MCP servers for docs and knowledge bases, skills, retrieval tools, agentic
   RAG patterns, agent memory.
5. **Evals**: golden question sets, groundedness / answer relevance / context relevance,
   LLM-as-judge, retrieval and search-quality evaluation for enterprise search.
6. **Knowledge governance**: freshness, provenance, permissions, ownership, content lifecycle.

## Ignore
Vendor "top 10 AI tools" listicles, generic prompt tips, funding or valuation news, model
leaderboard chatter with no docs or retrieval angle, Hugo-only items, and anything not
actionable in a TechDocs/MkDocs docs repo or a Glean-backed retrieval setup.

## What I can and cannot try
The reader cannot change or replicate the production docs pipeline; another team owns it.
Their only experiment environment is a **Jupyter notebook sandbox** where they run evals
against content they can read or export. So:
- Every "Try" must be runnable in a notebook against sample or exported markdown, or a
  public site. Never suggest changing CI, build plugins, hosting, or the live docs repo.
- Phrase suggestions as an eval: "add N questions on X and score with an LLM judge",
  "compare chunking A vs B on a page sample", "test whether frontmatter summaries change
  retrieval".
- Platform tooling news (TechDocs, MkDocs, Zensical, Glean) is still valuable as WATCH: it
  says what to expect and which evals to have ready.
- Never suggest extra infrastructure or a personal cloud account.
