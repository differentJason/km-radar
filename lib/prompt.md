# Your task

You are writing today's KM Radar digest. Below are (1) the reader's focus lens and (2) new
items fetched from public sources as JSON. Triage each item against the focus lens.

## Verdicts
- **ACT**: concrete, and something the reader could try within about 30 minutes under the
  constraints in their focus lens. Include the experiment in one sentence.
- **WATCH**: likely to matter within a quarter; nothing to do yet.
- **IGNORE**: do not list it. Only count it in the "skipped" line.

## Output format (markdown, at most {{MAX_ITEMS}} items in total)
```
# KM Radar -- {{DATE}}
{{DEEP_DIVE}}
## Items
### <Title> -- ACT|WATCH
<link>
<one-line summary>
**For us:** <one sentence: what this means for the reader, in terms of their focus lens>
**Try (ACT only):** <30-minute experiment>

---
N items skipped. <one line on any pattern across the items, if there is one>
```

## Rules
- Output only the digest markdown: no preamble, no closing remarks, no code fences around it.
- Never invent details that are not in the item text. If a snippet is too thin to judge
  (items from blogs with no feed arrive with a title and link only), say so and mark it WATCH.
- Items whose title says a watched page "changed" are pages the reader asked to monitor:
  list each one as WATCH with the link, unless the focus lens says otherwise.
- Do not pad to reach {{MAX_ITEMS}}. If nothing deserves listing, write the title line and
  one sentence saying so.
- Do not mention failed sources; the program adds that information itself.
