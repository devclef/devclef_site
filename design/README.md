# Night: the design of devclef.com

The design the site is being rebuilt to. Owner-only; agents read it and build
to it. `home.html` and `post.html` in this folder are static reference pages:
open them in a browser beside this file. Where a reference page and this file
disagree, this file wins.

## Idea

"DevClef" is dev + clef. The identity is a **bass clef** (the tuba's clef) and
**staff lines**: five thin rules used as the one decorative element. The site
is a working notebook: one index of everything written, newest first, grouped
by year. Dark, calm, one warm accent (brass).

## Tokens

Define these once as CSS custom properties on `:root` and use nothing else.

| Token | Value | Use |
|---|---|---|
| `--ground` | `#0F1317` | page background |
| `--surface` | `#151A1F` | cards, code blocks, Now block |
| `--surface-active` | `#1C2228` | current nav item, inline code |
| `--line` | `#2A3138` | rules, borders |
| `--line-strong` | `#3A434A` | chip and button borders |
| `--text` | `#E8EBED` | body text, headings |
| `--text-soft` | `#C3CAD0` | secondary paragraphs |
| `--muted` | `#9BA5AE` | dates, meta, labels (7:1 on ground) |
| `--accent` | `#E5B95C` | brass: links, year numbers, clef, active chip |
| `--accent-hover` | `#F3D48E` | link hover |
| `--on-accent` | `#14181B` | text on a brass fill |
| `--note-bg` | `#1F1B10` | archive note background |
| `--note-line` | `#5C4A1E` | archive note border |
| `--note-text` | `#EAD9A8` | archive note text |

Topic colours, used only for the 8 px dot beside a topic name (the name is
always written next to it, so colour is never the only signal):

| Topic | Colour |
|---|---|
| `operations` | `#5CC8BE` |
| `code` | `#9AA7FF` |
| `tuba` | `#E5B95C` |
| `reef-tank` | `#FF9A85` |
| any other | `[extra] color` in the topic's `_index.md`, else `--muted` |

Radius: 12 px cards, 10 px code blocks and notes, 8 px nav items and buttons,
6 px tags, 999 px chips. No shadows, no gradients.

## Type

Self-hosted variable fonts in `static/fonts/` (latin and latin-ext files,
`font-display: swap`):

| Role | Family | Use |
|---|---|---|
| Display | Space Grotesk 600–700 | wordmark, h1–h3, year numbers, project names |
| Text | Inter 400–600 | everything else |
| Mono | JetBrains Mono 400–500 | dates, meta, counts, tags, code |

Fallbacks: `system-ui, sans-serif` and `ui-monospace, monospace`.

| Element | Size / line height | Notes |
|---|---|---|
| Home h1 | `clamp(40px, 5vw, 60px)` / 1.04 | letter-spacing −0.025em |
| Post h1 | `clamp(36px, 4.6vw, 52px)` / 1.06 | letter-spacing −0.025em |
| h2 in a post | 28px, weight 600 | letter-spacing −0.015em |
| h3 in a post | 22px, weight 600 | |
| Year number | 30px, weight 700, `--accent` | |
| Post body | 18px / 1.65 | measure at most 720px |
| UI text | 17px / 1.6 | |
| Index row title | 18px, weight 500 | |
| Meta, dates | mono 13px, `--muted` | |
| Small labels | mono 12px, letter-spacing 0.06–0.08em, upper case | |

## Layout

One page shell for every page.

- A centred container, max-width 1180px, padding 48px 32px 56px.
- Two columns with a 72px gap: a **sidebar** (about 260px) and **main**
  (the rest). Neither is sticky.
- Under 860px wide the columns stack: brand and navigation first (the nav
  becomes one wrapping row of links), then main, then the bio line and the Now
  block. Container padding drops to 24px 20px. Nothing scrolls sideways at
  360px except the inside of a code block.

### Sidebar

Top to bottom:

1. **Brand**: the bass clef mark (40px) and the wordmark `devclef`
   (Space Grotesk 700, 28px). Links to `/`. The mark is the SVG below; the two
   dots are `--text`, the rest `--accent`.
2. **Staff**: five 1px lines, 6px apart, `--accent` at 45% opacity, full width
   of the column.
3. **Bio line**: `config.extra.bio`, one short paragraph, 16px, `--text-soft`.
4. **Navigation**: a vertical list. Writing (`/`), Projects (`/#projects`),
   About (`/about/`), GitHub (external), RSS (the feed). Each item is at least
   44px tall, radius 8px. The current section's item has `--surface-active`
   background, `--accent` text and `aria-current="page"`. Writing is current on
   the home page, topic pages, tag pages and posts.
5. **Now block**: `--surface` card with a mono label `NOW · <date>` and the
   text from `data/now.toml`. Hidden when the text is empty.

```html
<svg viewBox="0 0 26 26" fill="none" aria-hidden="true">
  <circle cx="7" cy="10" r="2.4" fill="currentColor"/>
  <path d="M7 10C7 4.5 17 3.5 17 10.5C17 16.5 11 20.5 4.5 23" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>
  <circle cx="22" cy="7.5" r="1.6"/>
  <circle cx="22" cy="13.5" r="1.6"/>
</svg>
```

The same mark is the favicon (`favicon.svg`, brass on `--ground`).

### Footer

At the end of main: the staff again, then one line in `--muted`, 14px:
`© <year> Jacob Morgan · Built with Zola`.

## Pages

### Home (`/`) — see `home.html`

1. h1: `Everything I've written down.`
2. **Topic chips**: `All <n>` then one chip per topic that has published
   posts, most posts first, each with its dot and its count. The current one
   is filled brass with `--on-accent` text. `All` links to `/`, a topic chip
   to the topic page. Chips are links, at least 40px tall.
3. **The index**: every published post from every topic, newest first, grouped
   by year. Each group is a year number with `<n> post(s)` under it in mono,
   and to its right the rows. A row is: date as `MM-DD` (mono, `--muted`), the
   title (the link), and the topic dot and name on the right. Rows are
   separated by 1px `--line` rules. On narrow screens the year sits above its
   rows and the topic wraps under the title.
4. A year with more than 8 posts shows its first 4 and folds the rest into a
   `<details>` whose summary reads `Show <n> more from <year>`. No script.
5. **Projects** (`id="projects"`): h2 `Projects` with a link
   `Everything on GitHub →` on the right, then one row per entry in
   `data/projects.toml`: name (Space Grotesk 600, the link), description
   (`--text-soft`), language (mono small caps, `--muted`). An entry without a
   description shows none. No entries: no section.

### Topic page (`/operations/` and the others)

The home page narrowed to one topic: h1 is the topic's title, its description
is one line under it, the same chips with this topic current, the same index
with only this topic's posts. No Projects section. No pagination.

### Post — see `post.html`

Inside main, a column of at most 720px:

1. `← All writing`, a link to `/`.
2. Meta line (mono 13px): date as `YYYY-MM-DD`, topic dot and name (a link to
   the topic page), reading time as `<n> min read`.
3. h1: the title.
4. **Archive note**, only on posts older than `config.extra.archive_after_years`
   (default 5) and not marked `[extra] evergreen = true`: a `--note-bg` box
   with the archive-box icon and
   `From the archive. Written in <year>. Tools and versions have moved on, so treat the details as a snapshot.`
5. The body. Paragraphs, lists, h2/h3, links (brass, underlined in body text),
   blockquotes (3px brass left rule, `--text-soft`), tables (1px `--line`
   rules, scroll inside their own box when too wide), images (max-width 100%,
   radius 10px), inline code (`--surface-active`, 1px `--line`, radius 4px,
   mono at 0.86em).
6. **Code blocks**: a `--surface` figure with a 1px `--line` border. A header
   strip shows the language in mono 13px on the left and a `Copy` button on the
   right. The button is added by script, so without script there is no button.
   The code scrolls sideways inside the block; mono 14px / 1.6. Syntax colours
   may use Zola's highlighter as long as every colour has 4.5:1 on `--surface`.
7. A rule, then the post's **tags** on the left (mono 13px bordered links to
   the tag page, written `#tag`) and `Edit this page on GitHub →` on the
   right, linking to
   `https://github.com/devclef/devclef_site/edit/main/content/<path of the file>`.
8. **Older / Newer**: two cards linking to the previous and next published
   post by date across all topics, each with a mono label (`← OLDER · <year>`,
   `NEWER · <year> →`) and the title. The oldest post has no Older card, the
   newest no Newer card.

### Tag pages (`/tags/`, `/tags/<tag>/`)

`/tags/<tag>/`: h1 `#<tag>`, then the index rows for that tag (year groups as
on the home page). `/tags/`: h1 `Tags`, every tag as a bordered mono link with
its count.

### About (`/about/`)

A plain page in the post column: h1, body from `content/about.md`. No meta
line, no archive note, no Older/Newer.

### Not found (`404.html`)

h1 `Nothing here.`, one line, and a link back to the index.

## Behaviour

- Links: `--accent`, hover `--accent-hover` with underline. In running body
  text links are underlined at rest.
- Focus: a 2px `--accent` outline with 2px offset on every focusable element.
- A skip link `Skip to content` is the first focusable element.
- Motion: none beyond colour transitions of 120ms, removed under
  `prefers-reduced-motion: reduce`.
- `<meta name="color-scheme" content="dark">` and `theme-color` `#0F1317`.
- Each page has a `<title>` (`<page> | DevClef`, the home page `DevClef`), a
  meta description (the post's `description`, else the site's), Open Graph
  title, type and URL, and a link to the Atom feed.

## Out of scope for now

A light theme, search, comments, pagination, analytics, a cover image per post.
