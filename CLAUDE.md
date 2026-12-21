# devclef_site: project guide

The source of <https://devclef.com>, Jacob Morgan's personal site: a
[Zola](https://www.getzola.org/) static site, built into a container image by
`Dockerfile` and published by `.github/workflows/docker-publish.yml` on every
push to `main`. Everything merged to `main` goes live.

This file is the guide every agent reads first. It is owner-only.

## What is being built

The site is being redesigned to the **Night** design in `design/`:

- `design/README.md`: the design spec. Tokens, type, components, page anatomy,
  responsive and accessibility rules. It decides every visual question.
- `design/home.html`, `design/post.html`: static reference pages for the two
  page types. Open them in a browser. They are pictures of the result, not
  templates: their inline styles are there to be read, not copied.

The goals, in the owner's words: a look he likes, and **adding content must be
simple**. One Markdown file is a post. Nothing else has to be touched.

## Layout of the repository

| Path | What it is | Who changes it |
|---|---|---|
| `content/<topic>/*.md` | Posts. One folder per topic. | `dev` |
| `content/<topic>/_index.md` | The topic: title, description, colour. | `dev` |
| `data/projects.toml`, `data/now.toml` | The Projects list and the Now note. | `dev` |
| `themes/night/` | The new theme: templates, styles, static files. | `dev` |
| `themes/terminus` | The old theme, a git submodule. Removed at cut-over. | `dev`, at cut-over only |
| `config.toml` | The live site's configuration. | `dev`, see "Build beside" |
| `config.next.toml` | The next site's configuration. | `dev` |
| `static/fonts/` | Self-hosted fonts (Inter, Space Grotesk, JetBrains Mono, OFL). | `dev` |
| `tools/` | Authoring helpers (Python, standard library only). | `dev` |
| `tests/` | `python3 -m unittest` tests over the built HTML. | `dev` |
| `.kiro/specs/` | Specs. | `spec-author` |
| `design/`, `scripts/`, `.github/`, `.kiro/agents/`, `Dockerfile`, `CLAUDE.md` | Owner-only. | nobody but the owner |

## Content model

- **A topic is a folder** under `content/`: `code`, `operations`, `reef-tank`,
  `tuba`. A new topic is a new folder with an `_index.md`.
- **A post is one Markdown file** in a topic folder. Required front matter:
  `title` and `date`. Optional: `description` (the one-line summary), `slug`,
  `draft`, `updated`, `[taxonomies] tags`, `[extra] evergreen`.
- Every existing post keeps its `slug`. See "Published URLs never change".
- A topic with no published post is not shown anywhere (today: `reef-tank`,
  which has only a draft).
- Drafts (`draft = true`) are never published.
- `data/projects.toml` and `data/now.toml` are written by the owner. Templates
  render them; nobody invents their content. An empty Now note hides the block.

## Build beside, then cut over

The live site must keep working, and keep looking as it does, until the owner
starts the cut-over. So the redesign is built **beside** it:

- The new theme lives in `themes/night/`.
- `config.next.toml` is the configuration of the next site: the same content,
  `theme = "night"`, and whatever settings the new theme needs.
- `config.toml` and the `themes/terminus` submodule stay as they are until the
  cut-over spec. A task that is not part of the cut-over must not change what
  `config.toml` builds, apart from content fixes that are right for both.
- Content and data are shared by both builds. A change under `content/` or
  `data/` must leave both builds passing.
- `scripts/check.sh` builds both and CI keeps the next site as the
  `site-next` artifact of each run, so the owner can look at it.

To look at the next site locally: `bash scripts/zola.sh --config config.next.toml serve`.

## Published URLs never change

Links to this site are out in the world. `scripts/urls.txt` lists every path
that has been published; `scripts/check.sh` fails when a build no longer serves
one of them. The redesign may add URLs (`/about/`, `/tags/…`, a feed) but must
not drop or rename any. Posts keep their `slug`; topics keep their folder names.

## Rules for every change

- **No third-party requests.** No CDN, web font service, analytics or embed.
  Fonts are served from `static/fonts/`. Every asset is in this repository.
- **No JavaScript needed to read the site.** Navigation, the index, filters and
  posts work without it. Script is allowed only as an extra (the code block
  Copy button), in a file of the theme, with no dependency and no build step.
- **No build step other than Zola.** No Node, no bundler, no package manager.
  Styles are plain CSS or Zola's Sass. Tools and tests are Python standard
  library only.
- **Accessible as built.** Semantic landmarks, a skip link, real links and
  buttons, visible focus, text contrast of at least 4.5:1, `prefers-reduced-motion`
  respected, touch targets of at least 44 px.
- **Works at phone width** (360 px) with no horizontal scrolling except inside
  code blocks.
- **Never invent content.** No made-up bio, project description, summary or
  date. Where a fact is missing, leave the field out and let the template hide
  that part, and say so in your final message.
- Post bodies are the owner's writing. Change a post's body only when a ticket
  asks for a mechanical fix (for example turning old `:::bash` markers into
  fenced code blocks), and then change nothing else in it.

## Checks

`bash scripts/check.sh` is the one check, run by the Task Runner after every
step and by CI. It builds the live site and, while `config.next.toml` exists,
the next site; checks internal links; checks `scripts/urls.txt`; runs
`python3 -m unittest discover -s tests`.

While working, run only targeted checks:

- `bash scripts/zola.sh build --output-dir .cache/site --force`
- `bash scripts/zola.sh --config config.next.toml build --output-dir .cache/site-next --force`
- `python3 -m unittest tests.<module> -q`

`scripts/zola.sh` runs the pinned Zola (0.21.0, the version in `Dockerfile`).
Never call a bare `zola`.

### Tests

Tests live in `tests/test_*.py` and use only the standard library
(`unittest`, `html.parser`, `pathlib`). They read built HTML:

- `SITE_NEXT_OUT`: the next site's build folder, set by `scripts/check.sh`
  while `config.next.toml` exists, empty otherwise.
- `SITE_OUT`: the live site's build folder.

A test of the new theme reads `SITE_NEXT_OUT` and, when it is empty, falls back
to `SITE_OUT`, so the same tests keep passing after the cut-over. A test never
depends on today's date: anything age-based takes its threshold from
configuration the test can read.
