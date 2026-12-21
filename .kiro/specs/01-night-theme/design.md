# Design: 01 Night theme beside the live site

The next site is a second build of the same `content/` and `data/`, not a copy of
the site and not the cut-over. `config.next.toml` selects a self-contained
`themes/night/`; `config.toml` continues to select `themes/terminus`. Visual
decisions stay in `design/README.md` and are referenced below by their headings.

## R1 Build beside the live site

`config.next.toml` is a complete Zola configuration, because `--config` does not
merge with `config.toml`. It sets:

- `base_url = "https://devclef.com"`, `title = "DevClef"`,
  `description = "DevClef — Static site powered by Zola"`,
  `theme = "night"`, and `default_language = "en"`;
- `compile_sass = false` and `build_search_index = false`;
- `generate_feeds = true` and `feed_filenames = ["atom.xml"]`;
- `taxonomies = [{ name = "tags", feed = false }]`. The next site has no
  categories taxonomy and no taxonomy feeds; and
- `[extra]` with
  `bio = "Jacob Morgan in Stockholm. Rust tools, infrastructure notes, aquarium automation and E♭ tuba practice."`
  and `archive_after_years = 5`.

The Terminus-only `main_menu`, `socials`, categories and responsive-image values
are not copied into the next configuration. The next theme does not read them.

The new theme has this structure:

```text
themes/night/
  theme.toml
  static/
    css/night.css
    js/night.js
    favicon.svg
  templates/
    base.html
    index.html
    section.html
    page.html
    about.html
    taxonomy_list.html
    taxonomy_single.html
    404.html
    atom.xml
    macros/
      site.html
      posts.html
```

`themes/night/theme.toml` supplies local theme metadata. Theme static files are
copied to the output root, so the CSS is `/css/night.css`, the script is
`/js/night.js` and the favicon is `/favicon.svg`. The font files are not copied
into the theme: `night.css` uses `../fonts/` relative to the stylesheet, which
resolves to the existing `static/fonts/` output at `/fonts/`.

The legacy code conversion needs a shortcode that is available to both
configurations because `content/` is shared. `templates/shortcodes/code.html`
is therefore a small shared compatibility template, not a Night page template.
It emits the same semantic figure in both builds. All Night-specific page
templates, styles and assets remain under `themes/night/`.

Nothing in this design edits `config.toml`, `.gitmodules`, `themes/terminus/`,
`design/`, `scripts/`, `Dockerfile`, `.dockerignore`, `.gitignore` or
`CLAUDE.md`. In particular, the existing `template`, `sort_by`, `paginate_by`
and `transparent` keys in section front matter stay in place for the live
build. Night templates ignore the paginator they produce and never emit its
controls. The existing `scripts/check.sh` needs no change: it already builds
both configurations, checks both sets of internal links and published URLs,
and runs the tests.

## R2 Shared page shell and sidebar

`base.html` is the only HTML document shell. It defines the blocks `title`,
`description`, `canonical`, `og_title`, `og_type`, `main` and `scripts`. Each
child template also sets `current_nav` to `writing`, `about`, or an empty value;
the base template supplies that value to the navigation macro.

The body starts with the `Skip to content` link to `#main`. The page uses this
structure:

```text
div.site-shell
  aside.sidebar
    header.site-header
      a.brand (clef macro + "devclef")
      staff macro
    p.bio
    nav.site-nav[aria-label="Main"]
    div.now (only when the Now text is non-empty)
  main#main.site-main
    child main block
    footer.site-footer (staff macro + copyright)
```

The `aside` uses `display: contents` on desktop and at the breakpoint so its
children participate in the shell grid. Grid areas, rather than duplicate
sidebars, put the visual desktop order in the **Sidebar** order while allowing
the mobile order required by **Layout**. `main` always comes after the sidebar
in the DOM; the skip link is the first focusable element.

`macros/site.html` provides `clef()`, `staff()`, `topic_dot(topic)`,
`sidebar(current_nav)`, `now_block()`, `footer()` and `project_list()`.
`clef()` and `staff()` output decorative SVG with `aria-hidden="true"`. The
staff has five separate rules. `sidebar()` emits the brand, staff, bio, nav and
Now in that order. `now_block()` calls
`load_data(path="data/now.toml")`; it emits nothing when `text | trim` is empty,
and otherwise emits `NOW · {{ updated }}` and the exact `text` value.

The five nav items are rendered in this order:

| Label | Destination |
|---|---|
| Writing | `/` |
| Projects | `/#projects` |
| About | `/about/` |
| GitHub | `https://github.com/devclef` |
| RSS | the absolute URL of `atom.xml` |

The RSS URL uses `get_url(path="atom.xml")`, so it is the same feed URL as the
discovery link. `Writing` gets `aria-current="page"` for home, section, post and
both taxonomy templates. `About` gets it only for `about.html`. GitHub and RSS
are ordinary anchors and need no script.

`footer()` uses `now() | date(format="%Y")` for the build year and the exact
text `© <year> Jacob Morgan · Built with Zola`. It is inside `main`, after every
page's content.

`night.css` starts with the tokens from **Tokens** on `:root`, including the
four topic-colour custom properties. Components use those custom properties,
not repeated literal values. It declares six `@font-face` rules: the latin and
latin-ext files for Inter, Space Grotesk and JetBrains Mono, each with the
appropriate weight range, `font-display: swap`, and a `unicode-range`. There is
no CSS import and no external URL.

`favicon.svg` is a standalone SVG with the `--ground` value as its background
and the clef mark in brass. Its colours are literal SVG values because a
standalone favicon cannot read the page's `:root` properties.

## R3 Home page and the writing index

`index.html` extends `base.html`, sets the current nav item to `writing`, and
renders the home h1, the topic chips, the writing index and the Projects
section. It does not render `section.content` or the root section's paginator.

All post collection uses one deterministic query pattern. `get_section(path
="_index.md")` supplies the root `subsections`; each subsection path is loaded
with `get_section`, and only direct `pages` selected with
`filter(attribute="draft", value=false)` are appended. The root `pages`
collection is deliberately not used, so a
`transparent = true` subsection cannot add the same post twice. This discovers
the four topic folders without hard-coding their names and excludes
`content/about.md` because it is not in a topic.

The ordered post list is date descending, with source `relative_path` ascending
as the tie-break for equal dates. The implementation uses a stable Tera sort:
source path descending, then date ascending, then `reverse`, which leaves the
newest dates first and equal dates in ascending source-path order. Every index,
tag page and Older/Newer calculation uses this same order.

`macros/posts.html` owns the index markup:

- `topic_chips(current_topic)` loads the same topic sections, counts published
  direct pages, omits zero-count topics, and orders chips by count descending
  with title ascending for ties. It emits `All` first with the total count,
  then one chip per non-empty topic. `All` links to `/` and a topic links to
  its section permalink. A chip has the `topic-chip` class, the count is a
  separate mono span, and the current chip has `is-current` and
  `aria-current="page"`.
- `topic_dot(topic)` is re-exported from the site macros. It emits
  `<span class="topic-dot topic-dot--<slug>" aria-hidden="true"></span>`.
  The four known slugs have CSS classes. Any other topic uses its
  `[extra] color` through a single inline `--topic-color` custom property, or
  the `--muted` fallback class when that key is absent.
- `post_row(page, topic)` emits a `.post-row` containing a `<time>` with
  `datetime` set to `YYYY-MM-DD` and visible text `MM-DD`, the title anchor
  with class `post-title`, and a `.post-topic` containing the decorative dot
  and the visible section title. The title anchor's minimum hit area is 44px.
- `year_index(pages)` applies the shared ordering, groups by the four-digit
  post year, sorts groups by year descending, and renders a `.year-group` per
  year. The h2 contains `.year-number` and `.year-count`; the count label is
  `1 post` or `<n> posts`. Rows use `post_row` with their parent section loaded
  from `page.ancestors | last`.

For a year with more than eight rows, `year_index` renders the first four
`.post-row` elements directly in `.year-rows`, then a native
`<details class="year-fold">`. Its summary is exactly
`Show <n> more from <year>`, where `<n>` is the number of remaining rows. The
remaining rows go in `.fold-rows`. A year with eight or fewer rows has no
`<details>`. The fold needs no JavaScript.

`project_list()` loads `data/projects.toml`. If the `project` array is absent or
empty, the whole `#projects` section is omitted. Otherwise it renders the
`Projects` h2, the `Everything on GitHub →` link to
`https://github.com/devclef`, and one `.project-row` per entry in file order.
Each row uses the stored `name` and `url` for its link, conditionally renders
`.project-description` only when `description` is non-empty, and conditionally
renders `.project-language` only when `language` is present. The stored language
text is not rewritten; CSS uppercases its presentation. There is no placeholder
entry.

The live pagination keys are not edited. The home and topic templates select
`section.pages`, not `paginator.pages`, so every row appears on the single
index and neither template emits a `/page/<n>/` link.

## R4 Topic pages

`section.html` is the template for all four topic sections; the existing
`template = "section.html"` value continues to resolve, now to the Night file.
The template reads `section.title` and `section.description` directly. It does
not render the old section body, `sort_by`, `paginate_by`, `paginator`, or a
Projects section.

The h1 is `section.title`, followed by a `.topic-description` paragraph
containing `section.description`. The chips are the same `topic_chips()` macro
used on the home page, with `topic.components | last` identifying the current
section. `year_index(section.pages | filter(attribute="draft", value=false))`
supplies the same year and row markup as the home index. Because it reads only
direct section pages, a topic page contains only its own posts.

The existing `transparent` values are left untouched. `section.pages` is used
for the current section and the home collector reads each section directly, so
`transparent` cannot include a post twice. `Reef Tank` still builds from its
`_index.md`, with its h1 and description. Its draft is filtered out, so its
year index is empty and its zero-count chip is omitted everywhere.

## R5 Post pages

`page.html` handles every post because posts do not set a template. It sets the
current nav item to `writing`, uses `current_url` (the post's absolute
`page.permalink` during a normal post build) for canonical and Open Graph
URLs, and renders one `.post` article with `max-width: 720px` in this
order:

1. `.back-link`, the `← All writing` anchor to `/`;
2. `.post-meta`, containing the full `page.date` as `YYYY-MM-DD`, the topic dot
   and topic title linked to the parent section, and
   `<span class="reading-time"><n> min read</span>`;
3. the post h1 from `page.title`;
4. the conditional `.archive-note`;
5. `{{ page.content | safe }}` inside `.post-body.prose`;
6. the tags/Edit row; and
7. `nav.post-nav[aria-label="More posts"]` with the Older/Newer cards.

The parent section is `get_section(path=page.ancestors | last)`. Reading time
uses `page.reading_time`, clamped to at least 1 before rendering. It is derived
by Zola from the rendered post body, not stored in front matter.

The archive predicate is calculated from the real post date and the build
clock. Let `cutoff` be the ISO date string formed from
`now() | date(format="%Y")` minus `config.extra.archive_after_years`, with the
current month and day appended, for example `2021-12-21`. A post is archived
when `page.date | date(format="%Y-%m-%d")` is lexicographically less than that
cutoff. This is a calendar-date comparison, not a hard-coded year list. The
note is suppressed when `page.extra.evergreen | default(value=false)` is true.
`archive_note(page)` in `macros/posts.html` is the only place that implements
the predicate.

The note contains the archive-box SVG from **Post**, marked decorative, and the
exact text with `<year>` from the post date. The first sentence is a
`<strong>From the archive.</strong>` followed by the remaining required
sentences. It appears once.

`.prose` styles paragraphs, lists, h2/h3, emphasis, links, blockquotes, tables,
images and inline code using the rules named in **Post**. Running-text links
are underlined at rest. Tables are block-level scroll containers with
`max-width: 100%`; images have `max-width: 100%` and automatic height. Inline
code selectors exclude `pre code`. Owner Markdown is emitted unchanged after
Zola renders it.

Tags are read from `page.taxonomies.tags | default(value=[])` and retain their
front-matter order. Each is a `.tag-link` to
`get_taxonomy_url(kind="tags", name=tag)` with visible text `#tag`. The
`.post-tags` wrapper is emitted only when the array is non-empty. The edit link
is always in the row and uses
`https://github.com/devclef/devclef_site/edit/main/content/` concatenated with
`page.relative_path`, which is content-relative and includes the original
filename, not the public slug.

`older_newer(page)` collects all published topic posts in the shared order and
locates the current `relative_path`. In newest-first order, the previous array
item is `NEWER` and the next item is `OLDER`. Each card links to the target
permalink and shows its four-digit year and title. Missing neighbours are
omitted rather than rendered as empty cards. This excludes drafts and crosses
topic boundaries; the equal-date source-path order prevents duplicate or
self-links.

## R6 Legacy code markers and code blocks

The conversion is a mechanical source transformation. For each of the 59
legacy regions, remove the marker's meaning while preserving the code:

- `:::bash` becomes a `{% code(lang="bash") %}` block;
- `:::code` becomes `{% code(lang="code") %}`;
- `:::python` becomes `{% code(lang="python") %}`; and
- `:::ruby` becomes `{% code(lang="ruby") %}`.

A region starts at the indented marker line and continues through the following
blank or at-least-four-space-indented lines, stopping immediately before the
next unindented prose line. The opening and closing shortcode lines replace
the marker and close the region. Exactly the four-space Markdown block prefix
is removed from each code line; additional indentation, internal blank lines,
line order and trailing text are retained. Surrounding prose is not edited.
The conversion covers all 20 affected files, including the two drafts
`content/code/gopro-ffmpeg-conversion.md` and
`content/operations/logstash-rabbitmq-integration.md`.

`templates/shortcodes/code.html` is shared by both builds so the live Zola
build can also resolve the shortcode. It renders:

```text
figure.code-block[data-language="<lang>"]
  figcaption
    span.code-language  <lang>
  pre
    code  the escaped shortcode body, with no Markdown processing
```

The shortcode removes only the wrapper newline at the start and end of its
body, not meaningful blank lines within the code. Escaping is done before the
body is marked safe so `<`, `>`, `&` and quotes remain code text. The block
does not use syntax highlighting; the theme's normal text colour therefore
covers the syntax-contrast rule without generated inline colours.

Night CSS gives `.code-block`, its `figcaption`, and its `pre` the treatment in
**Post**. The `pre` owns horizontal scrolling. The built figure contains no
button. `night.js` is a deferred local script loaded by `page.html`. On load it
finds each `.code-block`, creates a `<button type="button">Copy</button>`,
appends it to the existing `figcaption`, and copies `pre.textContent` on
click. It uses the Clipboard API when available and a local textarea fallback
otherwise. It also wraps any ordinary Zola `pre > code` block from future
Markdown, adding the missing header before the Copy button. The script has no
imports, URL loads, analytics or hover-only action. Without it, the code and
its server-rendered language header remain readable.

## R7 Tags and taxonomy front matter

All tag values move into TOML front matter of this shape, inside the `+++`
delimiters:

```toml
[taxonomies]
tags = ["existing", "values", "in", "order"]
```

The migration preserves each post's values and order, including drafts, and
removes the old top-level `tags`/`Tags` key so there is only one source. It
does not change post bodies. Existing `categories` keys remain untouched for
the live build; the next configuration does not enable that taxonomy.
Untagged posts do not gain an empty taxonomy table.

In `content/operations/add-wpa_supplicant-to-systemd.md`, the old
capitalised `Tags` string becomes
`tags = ["network", "systemd", "automation"]` under `[taxonomies]`. The
capitalised `Slug` is removed and replaced by lowercase
`slug = "add-wpa-supplicant-to-systemd"`. This keeps the published hyphenated
URL and prevents the old underscored value from becoming active.

`taxonomy_list.html` handles `/tags/`. It sorts terms by `name` ascending, skips
any term with no published pages, and renders an h1 `Tags` followed by a
`.tag-index` of `.tag-term` links. Each link contains `#<name>` and a
`.tag-count` with the published count. There are no topic chips or Projects on
this page, and `Writing` is current.

`taxonomy_single.html` handles `/tags/<tag>/`. It renders h1
`#{{ term.name }}` and passes `term.pages`, filtered to published pages, to the
same `year_index()` macro used by home and topic pages. It has no chips or
Projects. Drafts are absent from both the term list and term pages because the
normal build excludes them and the templates also filter them.

Tag links use `get_taxonomy_url`, so a tag's front-matter spelling determines
its URL. All published tags are lower-case; draft-only values such as `seneye`,
`reef`, `gcp`, `serverless`, `GoPro`, `FFmpeg` and `Davinci Resolve` never reach
the taxonomy output. `logstash`, `elasticsearch` and `python` remain because
published posts also use them.

## R8 About and Not found

`content/about.md` has only this front matter initially:

```toml
+++
title = "About"
template = "about.html"
+++
```

Its body is empty. The file is a root page, so its URL is `/about/`; it is not a
post and is not part of the home collector. `about.html` renders the h1 and,
only when `page.content` is non-empty, the rendered Markdown in a
`.about.prose` column. It has no meta line, archive note, tags, edit row,
Older/Newer cards, topic chips or Projects. No replacement copy is generated
for the empty body.

`404.html` extends the same base shell with no current nav item. Its main
content has class `not-found`, h1 `Nothing here.`, the single explanatory line
`This page does not exist.`, and a real `Back to the writing index` anchor to
`/`. Its title is `Nothing here. | DevClef`. Live server configuration is not
part of this work.

## R9 Feed and head metadata

The base head is present on every HTML page, including taxonomy pages and
`404.html`, and contains:

- `<html lang="en">` on the document element and `<meta charset="utf-8">`;
- the responsive viewport meta;
- `<meta name="color-scheme" content="dark">` and
  `<meta name="theme-color" content="#0F1317">`;
- the local SVG favicon;
- the local `/css/night.css` stylesheet;
- an Atom alternate link with `type="application/atom+xml"` and the absolute
  `/atom.xml` URL; and
- canonical, Open Graph and description values supplied by child blocks.

The home title is exactly `DevClef`. Other templates use
`<page> | DevClef`: section title, post title, `Tags`, `#<tag>`, `About`, and
`Nothing here.` as appropriate. `og_title` is the page's own title without the
suffix, while the Open Graph URL is the same absolute URL as the canonical
link. Posts use `og:type = "article"`; all other pages use `website`.

Canonical and Open Graph URLs both use Zola's absolute `current_url`, which is
also correct for any generated paginator route and matches the page being
rendered. The 404 template uses `config.base_url ~ "/404.html"` as its
fallback canonical and Open Graph URL. The meta description is
`page.description` or `section.description` when that value is non-empty, and
`config.description` otherwise. It is escaped as an attribute value.

`atom.xml` is a custom template in the Night theme. It emits an Atom 1.0
`<feed>` with a feed id, title, self link, alternate link to the home page and
an `<updated>` value equal to the newest entry date. It uses the same
published-post collector as the home page, not the feed generator's unfiltered
page list. Entries are newest first and contain:

- an absolute `<id>` and `<link href="...">` from `page.permalink`;
- the escaped post title;
- `<published>` and `<updated>` from the real `page.date` in RFC 3339 form; and
- `<content type="html">` containing the rendered post HTML, XML-escaped as a
  text node rather than placed in a CDATA section.

There is no entry for `about.md`, a section, a draft or a taxonomy term. The
shortcode-rendered figures and the replacement video link appear in entry
content because the feed uses the same `page.content` as the HTML page.

## R10 Responsive and accessible behaviour

All behaviour works with CSS and native HTML before `night.js` runs: navigation
uses anchors, the year fold uses `<details>/<summary>`, and post content is
server-rendered. No control depends on hover.

`night.css` has one global `:focus-visible` rule with a 2px `--accent` outline
and 2px offset. It also styles the programmatically focused `main` target
without removing that indicator. Interactive classes (`site-nav a`, `brand`,
`topic-chip`, `post-title`, `tag-link`, `tag-term`, `summary`, `.post-nav a`,
`project-row a`, `.back-link`, `.edit-link` and `.copy-button`) have at least a
44 by 44 CSS-pixel hit area. Inline links inside running prose are not padded
into separate blocks.

Colour transitions are limited to 120ms colour properties. A
`prefers-reduced-motion: reduce` media query removes those transitions. The
CSS token pairs are checked for at least 4.5:1 contrast, including muted text
on surface, accent links on their actual backgrounds, and note text on the
note background.

The shell uses the centred container and two-column grid from **Layout**, with
`minmax(0, ...)` and `min-width: 0` on grid children so long content cannot
force page-level overflow. At `max-width: 860px`, the grid becomes one column
with named areas in this order: `brand`, `nav`, `main`, `bio`, `now`. The nav
becomes a wrapping row and container padding drops to the mobile values in
**Layout**. At 360px, only `pre` and `.prose table` scroll horizontally.
`.post` remains `width: 100%; max-width: 720px`, and long titles, project names
and prose use wrapping rather than fixed widths.

## R11 No third-party requests

All theme resources are relative local files. There is no CDN, remote font,
analytics, tracker, remote image, embed, CSS `@import`, external stylesheet,
or script-created external URL. `srcset`, if present in owner Markdown, is
subject to the same resource check as `src`.

In `content/operations/dogecoin-mining-pool-dopeys-pool.md`, only the iframe
line is replaced. It becomes an ordinary Markdown link to
`https://www.youtube.com/watch?v=7SkMT3WqzLM` with the link text
`Watch the Dogecoin video on YouTube`; the surrounding prose is unchanged. The
video URL is not loaded until the reader activates the link. The rendered
anchor appears in both HTML and Atom content, while no `iframe`, `embed` or
`object` is emitted.

External article and project links remain normal anchors. The test suite
treats anchors and feed links as navigation, not resources, while it examines
resource-loading attributes, CSS URLs and script behaviour.

## R12 Published URLs and drafts

No post `slug`, topic folder or published filename is renamed. The new
`slug = "add-wpa-supplicant-to-systemd"` is the explicit guard for the one
post whose filename contains underscores. The existing `slug` values for
posts such as `elasticsearch-snapshot`, `varnish` and `tuba-trainer` are kept.

`content/about.md`, `/tags/`, the 23 term pages and `/atom.xml` are additive.
The four draft Markdown files stay in place and keep `draft = true`; they are
filtered from home, topics, tags, post navigation and the custom feed. Their
URLs are not generated by either normal build and no template links to them.

`scripts/urls.txt` and `scripts/check_urls.py` are unchanged. The existing
`scripts/check.sh` continues to check all 27 listed paths in both output
directories. Pagination front-matter keys remain in the shared section files,
so removing a pagination route is not part of this work.

## R13 Tests over the built site

Tests use `unittest` and standard-library modules only. `tests/__init__.py` and
the shared `tests/site_helpers.py` are created before any test module that
imports them.

`site_helpers.py` provides:

- `site_dir()`: `SITE_NEXT_OUT` when non-empty, otherwise `SITE_OUT`;
- `site_file(url_path)`: resolution of `/` and `/path/` to `index.html`, and
  `/404.html` or `/atom.xml` to the direct file;
- a small `html.parser.HTMLParser` DOM with `Node`, `find_all`, `text`, and
  attribute/class query helpers; it does not use regular expressions as an
  HTML parser;
- `xml.etree.ElementTree` parsing for Atom;
- `load_toml()` for `config.next.toml` when present, otherwise the cut-over
  `config.toml`;
- `front_matter(path)` using `tomllib`, with dates normalised to
  `datetime.date` and missing `draft` treated as false;
- `posts()`, `topics()`, `published_posts()`, `posts_for_topic()`,
  `posts_for_tag()`, `published_tags()`, and `expected_url(post)`, derived from
  `content/`, `data/`, and the section/slug keys rather than a copied post
  list;
- the shared order and grouping functions: date descending, source
  `relative_path` ascending for ties, and year grouping; and
- `archive_predicate(post_date, evergreen, today, years)`, with explicit
  calendar boundaries and synthetic cases for a post inside the threshold and
  an evergreen post.

The helper returns fresh parser and data objects per call and has no mutable
module-level state. Tests do not depend on run order, the network, a browser,
or a globally mutated content/data directory.

The test modules and their named tests are listed below. Counts and
collections are derived from the source, so a new ordinary post does not
require editing a copied expected list. The legacy-code migration tests use a
fixed manifest of the original 20 affected filenames and their language
sequences because they test a one-time historical conversion, not the current
set of posts.

## Tests

### `tests/test_shell.py`

- `test_landmarks_and_skip_link_on_every_html_page` — R2.1; one `header`,
  `nav`, `main`, `footer` and `aside`, one `#main`, and `Skip to content` as
  the first focusable element.
- `test_stylesheet_tokens_fonts_and_local_assets` — R1.3, R2.2, R11.3; all
  required custom properties, six local `font-face` sources with `swap`, no
  external import, and existing output font files.
- `test_favicon_link_and_svg` — R2.2; a local SVG favicon link, a valid SVG
  file, and the ground/brass mark values.
- `test_sidebar_order_and_navigation` — R2.3, R2.4; brand and staff precede
  bio, nav and Now in the aside; the five labels and destinations are exact.
- `test_current_navigation` — R2.5; Writing is current on home, topics, tags
  and posts, About is current on `/about/`, and no other item is current.
- `test_now_block_follows_data` — R2.6; with the current empty text no page
  has a Now block; if text is later supplied, every page has the stored
  `updated` value and exact text.
- `test_footer_staff_and_build_year` — R2.7; five staff rules and the exact
  copyright line with the build year at the end of `main`.
- `test_baseline_head_metadata` — R9.1; `lang`, charset, viewport,
  `color-scheme`, `theme-color` and favicon on every HTML page.
- `test_css_focus_motion_and_hit_areas` — R10.2, R10.3; the 2px accent
  focus rule and offset, 120ms colour-only transitions, reduced-motion
  removal, and 44px minimum control sizes.
- `test_css_responsive_order_and_overflow` — R10.4; the 860px named-area
  order, wrapping nav, 720px post maximum, and overflow confined to code and
  tables.
- `test_token_contrast` — R10.2; standard-library relative-luminance checks
  for the actual token pairs used for text, links, code and notes.

### `tests/test_home.py`

- `test_heading_and_topic_chips` — R3.1, R3.2; the exact h1, derived chip
  order/counts, local destinations, current `All`, and no zero-count Reef Tank
  chip.
- `test_all_published_rows_once_in_order` — R3.3; one row per derived
  published post, unique URLs, the shared date/source order, no draft URLs,
  only the tuning row for the duplicate title, and one `Tuba Trainer` row
  despite `transparent`.
- `test_year_groups_order_and_counts` — R3.4; derived year groups in descending
  order, row counts, and singular/plural labels.
- `test_row_date_title_and_topic` — R3.5; `MM-DD` and full `datetime`, the
  unchanged title URL, decorative dot, and visible topic name.
- `test_year_fold_and_unfolded_boundary` — R3.6; every year over eight uses
  four direct rows then `<details>`, the summary counts the remainder, 2013
  has its required eight folded rows, and an eight-row year has no fold.
- `test_projects_follow_data_presence_and_optional_fields` — R3.7; the
  `#projects` heading and GitHub link, exact data order/content, no
  placeholder, optional fields omitted when absent, and no section for empty
  data.
- `test_no_pagination_controls_or_links` — R3.8; all rows are present on the
  single index and no anchor resolves to `/page/<n>/`.

### `tests/test_topics.py`

- `test_topic_title_description_and_rows` — R4.1, R4.2; all four topic URLs,
  their source title and description, and exactly their own published rows in
  the shared order.
- `test_topic_chips_and_current_topic` — R4.2; identical chip order/counts to
  the home page and the correct current topic.
- `test_reef_tank_empty_and_unlisted` — R4.3; title and description remain,
  there are no rows or draft title, and Reef Tank is not a chip anywhere.
- `test_topic_pages_have_no_projects_or_pagination` — R4.4; no `#projects`
  and no pagination links.
- `test_shared_section_front_matter_is_preserved` — R4.4, R12.4; the existing
  `template`, `sort_by`, `paginate_by` and `transparent` keys remain, so the
  live build contract is not changed.

### `tests/test_posts.py`

- `test_post_anatomy_and_meta` — R5.1, R5.2; the required element order, back
  link, real full date, linked topic name and dot, and an integer reading
  time; no chips or Projects.
- `test_reading_time_is_positive` — R5.2; every published post has
  `[1-9][0-9]* min read`, with no build-time or hard-coded value substituted
  for the body-derived reading time.
- `test_archive_note_matches_config_and_front_matter` — R5.3, R13.5; the
  configured threshold is read from TOML and every post's note is compared to
  `archive_predicate`; Garmin + ELK Fun has exactly one note naming 2016.
- `test_archive_predicate_threshold_and_evergreen_cases` — R13.5; synthetic
  dates inside the threshold, beyond it, and an old evergreen post exercise
  the predicate without adding content to the site.
- `test_prose_media_and_css_support` — R5.4; existing paragraphs, lists,
  links, images and inline code are preserved; CSS has running-link
  underlines, scrollable tables and width-limited images; h2, h3 and
  blockquote selectors exist.
- `test_tag_links_and_empty_tags_container` — R5.5; tag order and `#tag`
  destinations are correct, while `hello-world` and `tuba-trainer` have no
  `.post-tags` wrapper.
- `test_edit_links_use_source_path` — R5.6; every post uses its
  content-relative source path, with the four named examples asserted
  explicitly, including the underscored Tuba and wpa_supplicant filenames.
- `test_older_newer_cards_and_boundaries` — R5.7; all targets match the
  global published order and show year/title; Tuba Trainer has no Newer card
  and links Older to Garmin + ELK Fun, while `hello-world` has no Older card.
- `test_equal_date_order_and_draft_exclusion` — R5.7; equal-date neighbours
  follow source-path order, no card links to itself or to the same-title
  RabbitMQ draft, and the GCP draft is skipped.

### `tests/test_code_blocks.py`

- `test_source_has_no_legacy_markers` — R6.1, R13.6; no `:::bash`, `:::code`,
  `:::python` or `:::ruby` remains in any content file.
- `test_original_twenty_files_and_language_sequences` — R6.1, R6.2; the fixed
  migration manifest covers all 20 original files, including both drafts,
  and records 47 bash, nine code, two python and one ruby region.
- `test_converted_blocks_preserve_code_and_position` — R6.2, R13.6; for each
  published manifest entry, the sequence of shortcode bodies matches the
  built `pre > code` text after HTML unescaping, with language and relative
  indentation retained.
- `test_built_code_figures_have_language_and_no_copy_button` — R6.3; every
  built code block has a figure/header/language and a `pre > code`, and no
  Copy button exists in built HTML.
- `test_copy_control_is_added_by_local_script` — R6.3, R11.3; the local script
  creates the button, reads code text and has no external resource URL;
  built pages load it with `defer` and contain no inline Copy handler.
- `test_no_legacy_marker_in_built_pages_or_feed` — R6.1, R9.6; no literal
  marker survives in HTML or Atom content.

### `tests/test_tags.py`

- `test_taxonomies_front_matter_and_add_wpa_url` — R7.1; every tagged post,
  including drafts, has `[taxonomies] tags` and no top-level `tags`/`Tags`;
  the add-wpa tags are exactly `network`, `systemd`, `automation`, and its
  explicit slug preserves the hyphenated URL. No body comparison is made
  against a generated summary.
- `test_tag_index_exact_set_and_counts` — R7.2; `/tags/` has h1 `Tags`, the
  derived published tag set and counts in name order, with no zero-count or
  draft-only term.
- `test_tag_pages_rows_and_structure` — R7.3; every derived tag route has
  `#<tag>` h1 and exactly its published posts in the shared year/row
  structure, including the `/tags/python/` and `/tags/automation/` examples.
- `test_draft_only_tags_absent_and_no_topic_ui` — R7.4; no tag page, chip or
  count is emitted for tags found only on the four drafts, and tag pages have
  no topic chips, Projects or non-Writing current nav item.

### `tests/test_about_404.py`

- `test_about_uses_source_and_plain_column` — R8.1; `/about/` has the source
  title and body (or no body when the source is empty), and none of the post
  furniture, topic chips or Projects.
- `test_404_shell_and_recovery_link` — R8.2; `404.html` has the Night shell,
  h1 `Nothing here.`, one explanatory line and a working `/` link.

### `tests/test_feed_metadata.py`

- `test_document_titles` — R9.2; the home title is exactly `DevClef`, and
  post, topic, tag and About titles use `<page> | DevClef` with the named
  examples.
- `test_meta_descriptions` — R9.3; Varnish and Pelican Migration uses its
  own description, while pages without one use `config.description`.
- `test_canonical_and_open_graph` — R9.4; every HTML page, including any
  paginator route, has an absolute canonical on `https://devclef.com` matching
  that built page's URL, `og:title`, `og:type` and `og:url`; `og:url` equals
  canonical, posts are `article`, other pages `website`.
- `test_atom_discovery_and_rss_link` — R9.5; every page advertises
  `/atom.xml` as `application/atom+xml`, and the sidebar RSS destination is
  the same feed.
- `test_atom_well_formed_complete_and_absolute` — R9.6, R13.7; the feed parses
  as Atom XML, entry ids/links are absolute, and the entry set and real dates
  match all derived published posts with all four drafts absent.
- `test_atom_content_matches_night_rendering` — R9.6, R11.1; entry content
  has the converted code figures and no legacy marker or third-party embed.

### `tests/test_urls.py`

- `test_published_urls_resolve` — R12.1, R13.9; the non-comment
  `scripts/urls.txt` list has 27 paths and every path resolves in the selected
  build.
- `test_draft_urls_absent_and_unlinked` — R12.3, R13.9; the four draft paths
  have no `index.html`, and no HTML page or feed links to them.
- `test_new_urls_exist` — R12.2; `/about/`, `/tags/`, every derived tag page
  and `/atom.xml` exist without replacing a published path.
- `test_add_wpa_public_url_is_stable` — R7.1, R12.2; the explicit slug keeps
  `/operations/add-wpa-supplicant-to-systemd/` and no template derives the
  public URL from the filename's underscores.

### `tests/test_third_party.py`

- `test_no_external_resource_requests` — R11.1, R11.3, R13.8; all built HTML,
  Atom content and theme CSS are scanned for resource-loading `src`,
  `srcset`, embeds, media, stylesheet/icon/preload links, CSS `url()` and
  `@import`, and script-created URLs. Any non-`https://devclef.com` origin or
  protocol-relative resource fails; ordinary anchors are allowed.
- `test_dogecoin_video_is_user_initiated_link` — R11.2; the built post has
  no iframe and has a normal YouTube anchor, with the surrounding prose
  intact.
- `test_all_theme_assets_resolve_inside_build` — R1.3, R11.3; every local
  stylesheet, favicon, script and font reference resolves to a file in the
  selected build.

### Reviewer checks

These checks cover what static HTML and CSS cannot prove:

- R1.4, R12.4: the diff leaves `config.toml`, `themes/terminus`,
  `.gitmodules`, owner-only paths, `scripts/urls.txt` and shared pagination
  keys unchanged; the live build still succeeds.
- R1.6: adding a normal Markdown post needs only front matter and a topic
  folder; no template, shortcode or stylesheet edit is needed.
- R2.2, R10: compare home and post pages with `design/README.md` **Tokens**,
  **Type**, **Layout**, **Sidebar**, **Footer**, **Home**, **Topic page**,
  **Post**, **Tag pages**, **About**, **Not found** and **Behaviour**. Check
  keyboard focus, contrast, 44px targets, reduced motion, JavaScript disabled,
  and 360px/860px layouts in a real browser; only code and wide tables may
  scroll horizontally.
- R5.4 and the owner notes: no prose, biography, project description, About
  body or Now text has been invented, and the post-body diff contains only
  the requested mechanical code-marker and iframe changes.