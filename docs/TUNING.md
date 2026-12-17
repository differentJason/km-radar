# Tuning: getting a digest worth reading

The digest is only as good as two files: **`focus.md`** (what matters to you) and
**`sources.yaml`** (what gets read). Expect to adjust both during the first week.

## The focus lens (`focus.md`)

Claude reads this before every triage. It is plain prose. Write it the way you would brief
a sharp new colleague who has to filter your reading for you.

The template has five sections. Fill in every TODO:

1. **Who is reading.** Your role and what you're trying to get better at.
2. **Our stack.** The tools your content lives in and is found through. Name them:
   "MkDocs on Backstage TechDocs" beats "a docs platform". Items about named tools rank
   higher.
3. **What matters, in priority order.** Topics and, where possible, examples of what a good
   item looks like.
4. **Ignore.** Topics you never want to see. This is the fastest way to cut noise.
5. **What I can and cannot try.** This decides whether an item is ACT or WATCH. If you can
   only run notebooks against exported markdown, say so, and Claude won't suggest changing
   your CI pipeline.

The fixed parts are kept in `lib/prompt.md`, so the lens can stay short: the verdict
definitions, the output format, and rules like "never invent details". You don't need to
repeat them. A good lens is 30-60 lines.

`examples/focus-techdocs-glean.md` is a complete, real example.

**Let Claude write it.** Run `claude` in the KM Radar folder and say: *"Read docs/TUNING.md,
then interview me and rewrite focus.md."*

### Signs you need to tune, and what to change

| You see | Change |
|---|---|
| Too many items, most of them uninteresting | Add them to **Ignore** in focus.md, or add `keywords:` to the noisy feed. |
| No ACT items for days | "What I can try" is too strict or too vague. Describe your sandbox concretely. |
| Many ACT items you could never actually try | Add the constraint to "What I can and cannot try". |
| Good items marked WATCH that should be ACT | Raise that topic's priority, and say what a 30-minute experiment looks like for you. |
| Often "Nothing new today" | Add sources, or raise `fetch.max_age_days`. |
| Digest too long | Lower `digest.max_items`, or set `digest.deep_dive: false`. |

A useful target: **about 10-30% of the listed items are ACT**. A daily line in a personal
`log.md` ("what I learned -> what I'd change") makes the weekly tuning pass easy. Git
ignores that file.

## Sources

`sources.yaml` has four kinds of source. Run **`./km-radar sources`** after any edit: it
tests each one and saves nothing.

### `feeds:` RSS and Atom

```yaml
feeds:
  - name: Hamel Husain (evals)
    url: https://hamel.dev/index.xml
  - name: Simon Willison
    url: https://simonwillison.net/atom/everything/
    keywords: [eval, mcp, rag, retrieval, docs]   # keep only items mentioning one of these
```

- To find a site's feed, try `/feed`, `/rss.xml`, `/atom.xml` or `/index.xml`, or look for
  `<link rel="alternate" type="application/rss+xml">` in the page source.
- **GitHub releases** for any repo: `https://github.com/OWNER/REPO/releases.atom`.
- Use `keywords:` on high-volume feeds. Matching ignores case and looks at the title and
  summary.

### `arxiv:` paper searches

```yaml
arxiv:
  - '"context engineering"'
  - '"agentic RAG" AND (evaluation OR enterprise)'
```

These use [arXiv query syntax](https://info.arxiv.org/help/api/user-manual.html#query_details),
and the newest papers come first. Keep queries narrow: wrap phrases in double quotes and
combine them with AND. Five queries take about 40 seconds, because arXiv needs a pause
between calls.

### `pages:` blogs with no feed

```yaml
pages:
  - name: Glean blog
    url: https://www.glean.com/blog
    link_pattern: '^https://www\.glean\.com/blog/[^/]+$'
```

Every link on the page that matches `link_pattern` (a regular expression) counts as an
article. The **first run only records** the existing links, so old posts don't flood you.
New links show up from the next run on. These items arrive with only a title and link, so
Claude usually marks them WATCH. If the site later turns out to have a feed, use the feed.

To re-record a page from scratch, remove its name from `state/baselines.json`.

### `watch:` single pages and GitHub issues

For things with no feed at all, such as release-notes pages, or an RFC you're waiting on:

```yaml
watch:
  - name: Glean release notes
    url: https://docs.glean.com/release-notes
    note: Glean publishes no release-notes feed; open the page to see what was added.
  - name: "Backstage RFC #33990"
    url: https://api.github.com/repos/backstage/backstage/issues/33990
    link: https://github.com/backstage/backstage/issues/33990
    json_fields: [state, comments, updated_at]
```

- **Web page:** the visible text is compared between runs, and you get one item when it
  changes. If a page changes on every run (a clock, a visitor count), add
  `ignore_pattern:` with a regex that removes that part. Pages built entirely by
  JavaScript look empty to KM Radar. Use their API or feed instead.
- **GitHub issue or PR:** use the API URL as shown, and list the fields to compare. The
  digest says what changed, for example `comments: 37 -> 41`.

### Removing sources

Delete the entry. Its seen-links stay in `state/seen.json` (harmless), and its health
record is cleaned up automatically.

## Public sources only

KM Radar is meant for public information. Don't add intranet pages, internal wikis or
anything behind a login. Those would be fetched by this script and sent to Claude
outside your company's approved tooling.
