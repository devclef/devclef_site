# Requirements: 01 Night theme beside the live site

Build the Night redesign in `themes/night/`, selected only by a new
`config.next.toml`. Both configurations keep reading the same `content/` and
`data/`. This is not the cut-over: the live `config.toml` build stays as it is.

## R1 Build beside the live site

R1.1 `config.next.toml` sets `theme = "night"`, keeps
`base_url = "https://devclef.com"`, `title = "DevClef"` and the existing site
`description` from `config.toml`, and builds the existing `content/` tree
without a second copy of the content.

R1.2 `config.next.toml` defines the `tags` taxonomy and the feed settings
needed by R9. `[extra]` provides `bio` with the reference-page text `Jacob
Morgan in Stockholm. Rust tools, infrastructure notes, aquarium automation and
E♭ tuba practice.` and `archive_after_years = 5`. Tests can read these values.

R1.3 The next build is a complete Night site: its templates, CSS, favicon and
optional script live under `themes/night/`; its fonts are the existing
self-hosted files under `static/fonts/`.

R1.4 A reviewer's diff shows no change to `config.toml`, `.gitmodules`,
`themes/terminus/`, `design/`, `scripts/`, `Dockerfile`, `.dockerignore`,
`.gitignore` or `CLAUDE.md`. Nothing changes the live theme, live configuration
or the set of published URLs; shared mechanical content fixes must leave the
live build passing.

R1.5 `bash scripts/check.sh` succeeds after every implementation ticket: it
builds both configurations, checks internal links, checks every path in
`scripts/urls.txt` against both builds, and runs the Python tests.

R1.6 The existing authoring model is unchanged: one Markdown file in a topic
folder is a post; `title` and `date` are required; `description`, `slug`,
`draft`, `updated`, `[taxonomies] tags` and `[extra] evergreen` are optional.
Adding a post requires no template or stylesheet change.

## R2 Shared page shell and sidebar

R2.1 Every HTML page uses one Night shell with semantic `header`, `nav`,
`main` and `footer` landmarks, an `aside` for the sidebar, and one `main` with
an `id` targeted by the skip link. The skip link text is `Skip to content` and
it is the first focusable element.

R2.2 One theme stylesheet defines the custom properties in
`design/README.md` section **Tokens** on `:root`, uses the local Inter, Space
Grotesk and JetBrains Mono files with `font-display: swap`, and contains no
external font or stylesheet import. The clef mark is also served as
`favicon.svg` in brass on `--ground`.

R2.3 The sidebar contains, in order: the clef and `devclef` brand linking to
`/`, the five-line staff, `config.extra.bio`, the navigation, and the Now
block. The brand and staff use the mark and five rules described in
`design/README.md` section **Sidebar**.

R2.4 The navigation order and destinations are exactly:

1. `Writing` -> `/`
2. `Projects` -> `/#projects`
3. `About` -> `/about/`
4. `GitHub` -> `https://github.com/devclef`
5. `RSS` -> the Atom feed from R9

R2.5 `Writing` has `aria-current="page"` and the current-item treatment on the
home, topic, tag and post pages. `About` has it on `/about/`. The brand, nav
links and RSS link remain usable with JavaScript disabled.

R2.6 The Now block reads `data/now.toml`. With the current empty `text` it is
absent from every built page. When `text` is non-empty it renders `NOW ·
<updated>` using the file's `updated` date and the supplied text without
inventing a fallback.

R2.7 The end of `main` on every page has the staff and `© <year> Jacob Morgan
· Built with Zola`, using the build year.

## R3 Home page and the writing index

R3.1 `/index.html` has one h1 with the text `Everything I've written down.`

R3.2 The topic chips are links in this order: `All` with count `22`,
`Operations` with `17`, `Code` with `4`, and `Tuba` with `1`. `All` links to
`/`; each topic chip links to its topic page. `All` is current on the home
page. `Reef Tank` has no chip.

R3.3 Every published post appears exactly once on the home page and nowhere
else on it. There are 22 post rows, newest first. In particular:

- `content/tuba/_index.md` and `content/reef-tank/_index.md` set
  `transparent = true`, but `Tuba Trainer` still has only one home row.
- `RabbitMQ and Logstash` has only the row for
  `/operations/logstash-rabbitmq-tuning/`; the same-title,
  same-date draft `content/operations/logstash-rabbitmq-integration.md` is not
  rendered.
- No `draft = true` post appears in a row, chip count, year count, feed or
  tag page.

R3.4 Rows are grouped under these year headings, in this order, with these
post counts:

| Year | Count | Label |
|---|---:|---|
| 2021 | 1 | `1 post` |
| 2016 | 1 | `1 post` |
| 2014 | 8 | `8 posts` |
| 2013 | 12 | `12 posts` |

R3.5 Each row contains the post date as `MM-DD`, its title linking to the
unchanged post URL, and its topic dot and topic name. The dot is decorative
(`aria-hidden="true"`) and the name remains visible, so colour is not the only
signal.

R3.6 The 2013 group has its four newest rows directly under the year heading,
then a `<details>` containing the other eight. Its summary text is `Show 8
more from 2013`, and opening it requires no script. The 2014 group, which has
exactly eight posts, has no fold.

R3.7 The home Projects section has `id="projects"`, the h2 `Projects`, and the
link `Everything on GitHub →`. It renders the three current
`[[project]]` entries in `data/projects.toml` order: `slackwatch`, `Tuba
Trainer`, `gopro-max-video-tools`, with their stored URLs, descriptions and
languages. It does not render the design-reference placeholder for a fourth
project. A project without a description omits that element; an empty data
file omits the whole section.

R3.8 Home and topic indexes have no pagination controls or links to
`/page/<n>/`; all rows are reachable in the single index.

## R4 Topic pages

R4.1 `/code/`, `/operations/`, `/reef-tank/` and `/tuba/` build from their
`_index.md` files. Each page's h1 is the file's `title` and the line below it
is its `description`: `Code`, `Operations`, `Reef Tank` and `Tuba`
respectively.

R4.2 Topic pages use the same chip order and published counts as R3.2, with
the current topic marked. Code has four rows, Operations 17, Tuba one. A topic
page contains only its own published posts, in the same year-grouped row
format and order as the home index.

R4.3 The `/reef-tank/` URL remains available with its title and description,
but its only post is a draft, so it has no rows and no chip anywhere. It is
not presented as a topic with published writing.

R4.4 Topic pages have no Projects section. They do not use the old
`template = "section.html"`, `paginate_by`, `sort_by` or `transparent` values
to drop posts, duplicate them or introduce pagination.

## R5 Post pages

R5.1 Each published post renders in the post column with, in order: a `← All
writing` link to `/`, a mono meta line, the post h1 from `title`, the
conditional archive note, the Markdown body, the tags/Edit row, and the
Older/Newer cards. It does not render topic chips or Projects.

R5.2 The meta line contains the full `date` as `YYYY-MM-DD`, the topic dot
and name linking to the topic page, and `<n> min read`, where `<n>` is a
positive integer derived from the post body. It uses the real source `date`;
no date is generated at build time.

R5.3 The archive note appears exactly once when the post is older than
`config.extra.archive_after_years` and does not have
`[extra] evergreen = true`. It contains the archive-box icon and the text
`From the archive. Written in <year>. Tools and versions have moved on, so
treat the details as a snapshot.`, with `<year>` taken from the post date.
`Garmin + ELK Fun` has a note naming 2016. A post within the configured
threshold has none.

R5.4 Body prose supports the elements already used or allowed by the design:
paragraphs, lists, h2/h3, emphasised and linked text, blockquotes, tables,
images and inline code. Links in running body text are underlined at rest;
wide tables scroll in their own container and images never exceed the
content width. Owner prose is not rewritten.

R5.5 A tagged post shows each `[taxonomies] tags` value as a `#tag` link to
its tag page. `hello-world` and `tuba-trainer`, which have no tags, render no
empty tags container. Tag links do not include draft-only tags.

R5.6 Every post has `Edit this page on GitHub →` pointing to
`https://github.com/devclef/devclef_site/edit/main/content/<relative_path>`,
using the source path rather than the public slug. Examples:

- `Garmin + ELK Fun` ->
  `https://github.com/devclef/devclef_site/edit/main/content/operations/garmin-elk.md`
- `Client/Server Python Scripts` ->
  `https://github.com/devclef/devclef_site/edit/main/content/code/clientserver-python-scripts.md`
- `Tuba Trainer` ->
  `https://github.com/devclef/devclef_site/edit/main/content/tuba/tuba_trainer.md`
- `Starting Wireless On Boot With systemd` ->
  `https://github.com/devclef/devclef_site/edit/main/content/operations/add-wpa_supplicant-to-systemd.md`

R5.7 Older and Newer cards traverse published posts by date across all
topics, never by topic and never through a draft. `OLDER` links to the
immediately earlier post and `NEWER` to the immediately later post; each
card shows the target's year and title. `Tuba Trainer` has no Newer card and
links Older to `Garmin + ELK Fun`, not to the draft `Moving to Google Cloud`.
`hello-world` has no Older card. Equal-date ordering is deterministic, and no
card links to itself or to the same-title `logstash-rabbitmq-integration`
draft.

## R6 Legacy code markers and code blocks

R6.1 All 59 legacy marker lines in the 20 post files under `content/` are
converted mechanically: 47 `:::bash`, nine `:::code`, two `:::python` and one
`:::ruby`. This includes the two draft files. No `:::bash`, `:::code`,
`:::python` or `:::ruby` marker remains in a content file or in built HTML.
The 55 markers in 18 published posts are covered by the built-page checks.

R6.2 Each converted region is still a code block in the same position, with
its code text, indentation, blank lines and order preserved; surrounding
prose is not edited. The language information is retained for the block
header: `bash`, `python`, `ruby`, or `code` for the generic legacy marker.

R6.3 Built code blocks have the Night figure treatment from
`design/README.md` section **Post**: a header with the language and a `pre`
whose code scrolls inside the block. The `Copy` button is absent from the
built HTML and is added only by the theme's own script; copying and reading
code both work without any external service.

## R7 Tags and taxonomy front matter

R7.1 Every post's tags are under `[taxonomies] tags`, including the draft
files. Existing tag values and their order are retained, while old top-level
`tags` are no longer the source of the tag pages. In
`content/operations/add-wpa_supplicant-to-systemd.md`, the capitalised `Tags`
string becomes `tags = ["network", "systemd", "automation"]`; that file also
keeps the published `/operations/add-wpa-supplicant-to-systemd/` URL rather
than adopting the old capitalised `Slug` value's underscores. No post body is
changed by this front-matter work.

R7.2 `/tags/` has h1 `Tags` and a bordered mono link for every published tag,
with its published post count. The complete expected set is:

| Tag | Count | Tag | Count |
|---|---:|---|---:|
| `automation` | 4 | `network` | 1 |
| `configuration` | 6 | `pelican` | 1 |
| `dogecoin` | 1 | `python` | 4 |
| `elasticsearch` | 5 | `rabbitmq` | 1 |
| `fat32` | 1 | `rpi` | 1 |
| `fdisk` | 1 | `ruby` | 2 |
| `fedora` | 1 | `scripting` | 1 |
| `gaming` | 1 | `systemd` | 1 |
| `garmin` | 1 | `tools` | 1 |
| `logrotate` | 1 | `triage` | 2 |
| `logstash` | 6 | `unetbootin` | 1 |
|  |  | `varnish` | 1 |

R7.3 `/tags/<tag>/` exists for each of those 23 tags. Its h1 is `#<tag>` and
it shows exactly the published posts carrying that tag, using the home
year-group and row structure. For example, `/tags/python/` has four rows and
`/tags/automation/` includes `Starting Wireless On Boot With systemd`.

R7.4 Draft-only tags from `gopro-ffmpeg-conversion`, `gcp-move`,
`logstash-rabbitmq-integration` and `seneye-part-1` have no tag-page link or
count. Tag pages have no Projects section or topic chips; `Writing` remains
the current navigation item.

## R8 About and Not found

R8.1 `content/about.md` is the source of `/about/`. The page has h1 `About`
and the Markdown body from that file, in the plain post column. It has no
post meta line, archive note, tags, Edit row, Older/Newer cards or topic
chips. An empty body renders no invented replacement text.

R8.2 The next build serves Zola's `404.html`. It has h1 `Nothing here.`, one
short explanatory line, and a real link back to `/`, inside the same Night
shell. The live server configuration is not changed by this spec.

## R9 Feed and head metadata

R9.1 Every page has `<html lang="en">`, UTF-8 charset, the responsive
viewport meta, `<meta name="color-scheme" content="dark">`, `<meta
name="theme-color" content="#0F1317">`, and the local favicon link.

R9.2 The home `<title>` is exactly `DevClef`. Other pages use `<page> |
DevClef`; for example `Garmin + ELK Fun | DevClef`, `Operations | DevClef`,
`#python | DevClef` and `About | DevClef`.

R9.3 A post with `description` uses it as its meta description; `Varnish and
Pelican Migration` therefore uses `Varnish and Pelican migration fun!`. A
page without its own description uses the site description from
`config.next.toml`, not generated prose.

R9.4 Every page has a canonical absolute URL, `og:title`, `og:type` and
`og:url`. The Open Graph URL matches the canonical `https://devclef.com` URL
for that page; posts use `article` and other pages use `website`.

R9.5 `config.next.toml` enables Atom generation. Every page advertises
`/atom.xml` with an `application/atom+xml` alternate link, and the sidebar
`RSS` item reaches that feed.

R9.6 `/atom.xml` is well-formed Atom XML with absolute entry links, the
published posts and their real dates. It contains all 22 published posts and
none of the four drafts. Its rendered entry content follows the same legacy
marker and third-party-request rules as the HTML.

## R10 Responsive and accessible behaviour

R10.1 Navigation, indexes, disclosure of folded years and post reading work
with JavaScript disabled. Controls are real links or buttons with accessible
names; decorative SVG, staff and topic dots are hidden from assistive
technology.

R10.2 Every focusable element has a visible 2px `--accent` focus outline
with a 2px offset. Text and syntax colours meet at least 4.5:1 against their
actual background. Motion is limited to the design's 120ms colour transitions
and is removed under `prefers-reduced-motion: reduce`.

R10.3 Nav items, primary links and other interactive controls expose at
least a 44 by 44 CSS-pixel hit area even where the design's visible chip, tag
or Copy-button shape is smaller. No action depends on hover.

R10.4 At 860px and below the columns stack in the design's order: brand and
navigation, main, then bio and Now. At 360px there is no page-level
horizontal scrolling; only the inside of a code block or wide table scrolls
horizontally. The post measure remains at most 720px.

## R11 No third-party requests

R11.1 No built HTML, Atom XML or theme CSS causes a browser request to
another origin. This covers `src`, `srcset`, `iframe`, `embed`, `object`,
audio/video/source URLs, stylesheet links, font URLs, CSS `url()` and
`@import`, and script-created resources. Ordinary hyperlinks to GitHub and
other sites are allowed and do not count as resource requests.

R11.2 The protocol-relative YouTube iframe currently in
`content/operations/dogecoin-mining-pool-dopeys-pool.md` no longer embeds a
third-party document. The video may remain as an ordinary user-initiated
link; the surrounding prose is otherwise unchanged.

R11.3 There is no CDN, web-font service, analytics, tracker, remote image or
embed. Every theme font, stylesheet, favicon and script resolves inside the
build output. External project and article links remain normal anchors.

## R12 Published URLs and drafts

R12.1 Both builds continue to serve all 27 paths currently listed in
`scripts/urls.txt`:

```text
/
/code/
/code/clientserver-python-scripts/
/code/onconnect-monitoradjust-system-configuration-based-on-network/
/code/onconnect-updated-to-handle-additional-trigger/
/code/raspberry-pi-project/
/operations/
/operations/add-wpa-supplicant-to-systemd/
/operations/configuring-irssi/
/operations/dogecoin-mining-pool-dopeys-pool/
/operations/elasticsearch-snapshot/
/operations/garmin-elk/
/operations/hello-world/
/operations/logstash-filter-alert/
/operations/logstash-filter-merge/
/operations/logstash-learnings/
/operations/logstash-rabbitmq-tuning/
/operations/ns2-dedicated-server-linux/
/operations/one-usb-drive-two-partitions-much-useful/
/operations/psg/
/operations/spell-check/
/operations/unlimited-bash-history/
/operations/varnish/
/operations/wireshark-fun/
/reef-tank/
/tuba/
/tuba/tuba-trainer/
```

R12.2 No existing post `slug` or topic folder name changes. The new URLs are
additive: `/about/`, `/tags/`, the 23 tag pages, and `/atom.xml`. No old
published path redirects to a different slug.

R12.3 None of these draft URLs exists in either build, and no page links to
them:

```text
/code/gopro-ffmpeg-conversion/
/operations/gcp-move/
/operations/logstash-rabbitmq-integration/
/reef-tank/seneye-part-1/
```

R12.4 `scripts/urls.txt` remains the published-URL authority and is not
rewritten by an implementation ticket. `scripts/check.sh` checks all 27 paths
against `SITE_OUT` and `SITE_NEXT_OUT` while the next config exists.

## R13 Tests over the built site

R13.1 Tests live in `tests/test_*.py`, use only Python's standard library, and
read `SITE_NEXT_OUT`. When it is empty they fall back to `SITE_OUT`, so they
remain valid after the later cut-over. They do not call the network, invoke a
browser, or depend on test execution order.

R13.2 A shared test helper resolves site files and environment paths,
parses HTML with `html.parser`, and supplies per-test data without mutable
global state. Tests derive paths, tags, counts and post expectations from
the repository or the built site rather than duplicating content in a way
that silently goes stale.

R13.3 Built-home checks cover the h1, exact chip order and counts, 22 unique
post rows, year order and counts, `MM-DD` rows, the 2013 `<details>` and its
`Show 8 more from 2013` summary, the three data-driven projects, absence of
Reef Tank from chips, and absence of drafts.

R13.4 Built-page checks cover topic filtering and empty Reef Tank, post
metadata and reading time, the archive-note predicate, tag links, all four
Edit-link path examples, Older/Newer order and boundaries, navigation order
and `aria-current`, About omissions, and `404.html`.

R13.5 The archive test reads `archive_after_years` from
`config.next.toml` and evaluates each post against the configured threshold;
it does not hard-code a list that becomes wrong as time passes. The template
and tests distinguish a post within the threshold and an
`[extra] evergreen = true` post from an archived one.

R13.6 Code checks assert that no published built page contains a literal
legacy marker, that converted code regions remain `<pre><code>` blocks with
their code text, and that the Copy control is script-added. A source check
covers all 20 affected files, including drafts.

R13.7 Tag checks cover `/tags/`, all 23 tag routes and their counts, the
normalised `add-wpa_supplicant-to-systemd` tags, untagged posts, and exclusion
of draft-only tags. Feed and head checks cover titles, descriptions,
canonical and Open Graph values, Atom discovery, feed validity, all 22
entries and all four draft exclusions.

R13.8 A third-party-request check parses every built HTML page, the Atom feed
and the theme CSS for resource-loading references and fails on any external
origin. It explicitly fails on an `iframe` in the Dogecoin post while
allowing ordinary external anchors.

R13.9 A published-URL test reads the non-comment paths in
`scripts/urls.txt`, asserts there are 27, and resolves each one in
`SITE_NEXT_OUT` (or the fallback output). Separate assertions cover the four
absent draft paths from R12.3.

R13.10 Reviewer checks cover the theme diff, token and font use, responsive
CSS, visible focus, contrast, reduced motion and 44px hit areas where static
HTML alone cannot prove the rendered behaviour.

## For the owner

- **About body.** The repository has no About body. A task may create
  `content/about.md` with `title = "About"` and an empty body so `/about/`
  builds, but the owner must supply the body text. Nothing may invent a bio
  or About prose beyond the existing reference-page bio line in R1.2.
- **Now note.** `data/now.toml` currently has an empty `text`. The owner must
  supply the note (and keep `updated` current) if the Now block is to appear.
  Until then the correct output is no Now block.