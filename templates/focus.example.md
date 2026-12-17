# Focus lens

This file tells Claude what matters to you. It is the main tuning knob: the better it
describes your work, the better the digest. Replace every TODO line, then delete this
paragraph. (Or ask Claude Code: "Interview me and rewrite focus.md for KM Radar.")

## Who is reading
TODO: one or two sentences about your role. Example: "A knowledge-management lead who
is making internal docs easy for AI agents to retrieve, and who writes evals to prove it."

## Our stack
TODO: the tools your content lives in and is found through. Example: "Docs are
MkDocs sites published through Backstage TechDocs; people and agents find them through
an enterprise search tool."

## What matters (most important first)
1. **Agent-consumable content**: llms.txt, AGENTS.md / CLAUDE.md, chunking, frontmatter and
   metadata, document structure that survives retrieval.
2. **Context engineering and harnesses**: MCP servers for docs and knowledge bases, skills,
   retrieval tools, agentic RAG patterns, agent memory.
3. **Evals**: golden question sets, groundedness and relevance judges, retrieval-quality
   measurement.
4. **Knowledge governance**: freshness, provenance, ownership, permissions, content lifecycle.
TODO: add, remove or reorder to match your priorities. Name your own tools here so news
about them ranks first.

## Ignore
Listicles, generic prompt tips, funding news, leaderboard chatter, and anything you could
not act on in your environment.
TODO: add topics you never want to see.

## What I can and cannot try
TODO: where can you run a 30-minute experiment? Example: "I can run Python notebooks
against exported markdown. I cannot change our production docs pipeline." Claude only
suggests experiments that fit what you write here.
