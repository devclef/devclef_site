# Tasks: 01 Night theme beside the live site

## Rules for every task

- Build beside the live site. `config.next.toml` selects `themes/night/`;
  `config.toml` keeps selecting `themes/terminus`. Never change `config.toml`,
  `themes/terminus/`, `.gitmodules`, `design/`, `scripts/`, `Dockerfile`,
  `.dockerignore`, `.gitignore`, `CLAUDE.md`, `.github/` or `.kiro/**`.
  Changes under `content/` and `data/` must leave both builds passing.
- Published URLs never change. Keep every post `slug` and topic folder, leave
  `scripts/urls.txt` untouched, keep new URLs additive, and never publish or
  link to a `draft = true` post. Drafts stay in the repository.
- Make no third-party requests. No CDN, web-font service, analytics, tracker,
  remote image or embed. Fonts, styles, favicon and script are local. No
  JavaScript is needed to read the site; script is only a progressive extra,
  with no dependency and no build step.
- Never invent content. No made-up bio, About body, project description,
  summary, Now note or date. Omit a missing field and let the template hide
  it. Leave `content/about.md` body empty for the owner.
- Use only the Python standard library in `tools/` and `tests/` (`unittest`,
  `html.parser`, `tomllib`, and the rest of the standard library). No package
  install, Node, bundler or browser.
- Leave `bash scripts/check.sh` passing after the task on its own: both Zola
  builds, internal links, every path in `scripts/urls.txt`, and the tests.
  Tests read `SITE_NEXT_OUT`, fall back to `SITE_OUT`, and do not depend on
  run order, the network or today's date except through configuration.
- Stay inside the ticket's Scope and `dev` paths, keep one concern per task,
  and follow `design/README.md` for every visual decision. Build semantic,
  keyboard-accessible pages that work at 360px, with visible focus,
  44px hit areas and reduced motion respected.

- [x] 1. Add the shared built-site test helper
  - Agent: `dev` · Depends on: none
  - Scope: `tests/__init__.py`, `tests/site_helpers.py`
  - Design: `design.md` headings "R13 Tests over the built site" and "Tests"; `design/README.md` has no implementation section for this helper
  - Acceptance:
    - `tests/site_helpers.py` uses only the standard library and provides `site_dir()` with `SITE_NEXT_OUT` then `SITE_OUT` fallback, `site_file()`, the `html.parser` DOM helpers, Atom parsing, `load_toml()`, `front_matter()`, the content/topic/tag derivation helpers, the shared date/source ordering and year grouping, and `archive_predicate()`.
    - The helper returns fresh parser and data objects per call, keeps no mutable module-level state, and derives posts, tags, counts and URLs from `content/`, `data/` and configuration rather than a copied post list.
    - `python3 -m unittest discover -s tests -q` succeeds and `bash scripts/check.sh` still passes with no test module yet requiring the next theme.
  - _Requirements: R13.1, R13.2_

- [x] 2. Build the next site beside the live site
  - Agent: `dev` · Depends on: 1
  - Scope: `config.next.toml`, `themes/night/theme.toml`, `themes/night/templates/`, `themes/night/static/css/night.css`, `tests/test_urls.py`
  - Design: `design.md` headings "R1 Build beside the live site", "R12 Published URLs and drafts" and "R13 Tests over the built site"; `design/README.md` heading "Layout"
  - Acceptance:
    - `config.next.toml` is a complete configuration with `theme = "night"`, `base_url = "https://devclef.com"`, `title = "DevClef"`, the existing site description, `tags` only, Atom feed settings, `bio` and `archive_after_years = 5`; it reads the existing `content/` and `data/` without copying them.
    - The scaffold Night theme supplies minimal valid templates for home, section, page, taxonomy list, taxonomy single and `404.html`, plus local theme CSS, so the next build serves every current section and post URL.
    - `tests/test_urls.py` adds `test_published_urls_resolve` for all 27 paths in both builds and `test_draft_urls_absent_and_unlinked` for the four draft paths; both pass.
    - A reviewer sees no diff under `config.toml`, `themes/terminus/`, `.gitmodules`, `design/`, `scripts/`, `Dockerfile`, `.dockerignore`, `.gitignore`, `CLAUDE.md`, `content/` or `data/`, and both builds pass `bash scripts/check.sh`.
  - _Requirements: R1.1, R1.2, R1.3, R1.4, R1.5, R1.6, R12.1, R12.3, R12.4, R13.9_

- [x] 3. Build the home writing index and Projects
  - Agent: `dev` · Depends on: 2
  - Scope: `themes/night/templates/index.html`, `themes/night/templates/macros/posts.html`, `themes/night/templates/macros/site.html`, `themes/night/static/css/night.css`, `tests/test_home.py`
  - Design: `design.md` headings "R3 Home page and the writing index" and "Tests"; `design/README.md` headings "Home (`/`) — see `home.html`", "Tokens", "Type" and "Layout"
  - Acceptance:
    - `index.html` sets `current_nav = "writing"` and renders the exact h1, topic chips with counts, all published posts once newest first, year groups, the 2013 fold with `Show 8 more from 2013`, and the data-driven `#projects` section; it ignores the root paginator and emits no `/page/<n>/` link.
    - `macros/posts.html` provides the shared published-post collector, chips, dots, rows and `year_index()`, using `filter(attribute="draft", value=false)` and the date/source-path order; `project_list()` follows `data/projects.toml` order and omits missing optional fields and empty data.
    - `tests/test_home.py` passes `test_heading_and_topic_chips`, `test_all_published_rows_once_in_order`, `test_year_groups_order_and_counts`, `test_row_date_title_and_topic`, `test_year_fold_and_unfolded_boundary`, `test_projects_follow_data_presence_and_optional_fields` and `test_no_pagination_controls_or_links`.
    - A reviewer can add a normal post with `title` and `date` to a topic folder and see it on the home and topic indexes without a template or stylesheet change; `bash scripts/check.sh` passes.
  - _Requirements: R1.6, R3.1, R3.2, R3.3, R3.4, R3.5, R3.6, R3.7, R3.8, R13.3_

- [x] 4. Build the topic pages
  - Agent: `dev` · Depends on: 3
  - Scope: `themes/night/templates/section.html`, `themes/night/templates/macros/posts.html`, `themes/night/static/css/night.css`, `tests/test_topics.py`
  - Design: `design.md` headings "R4 Topic pages" and "Tests"; `design/README.md` heading "Topic page (`/operations/` and the others)"
  - Acceptance:
    - `section.html` sets `current_nav = "writing"` and renders `section.title`, `section.description`, the shared chips with the current topic, and only that topic's published direct pages through the shared `year_index()`; it renders no Projects or pagination controls and ignores `sort_by`, `paginate_by`, `paginator` and `transparent` as a way to select posts.
    - `/reef-tank/` keeps its title and description with no rows and no chip anywhere; no `draft = true` post appears.
    - `tests/test_topics.py` passes `test_topic_title_description_and_rows`, `test_topic_chips_and_current_topic`, `test_reef_tank_empty_and_unlisted`, `test_topic_pages_have_no_projects_or_pagination` and `test_shared_section_front_matter_is_preserved`.
    - The existing `template`, `sort_by`, `paginate_by` and `transparent` keys remain unchanged in `content/**/_index.md`; `bash scripts/check.sh` passes.
  - _Requirements: R4.1, R4.2, R4.3, R4.4, R13.4_

- [ ] 5. Add the About and Not found pages
  - Agent: `dev` · Depends on: 4
  - Scope: `content/about.md`, `themes/night/templates/about.html`, `themes/night/templates/404.html`, `themes/night/static/css/night.css`, `tests/test_about_404.py`
  - Design: `design.md` headings "R8 About and Not found" and "Tests"; `design/README.md` headings "About (`/about/`)" and "Not found (`404.html`)"
  - Acceptance:
    - `content/about.md` has `title = "About"`, `template = "about.html"` and an empty body; `about.html` sets `current_nav = "about"` and renders the h1 and only the source body when present, with no post meta, archive note, tags, Edit row, Older/Newer cards, chips or Projects, and no invented replacement text.
    - `404.html` uses the Night shell with no current navigation item, h1 `Nothing here.`, one explanatory line and a real link to `/`; it changes no live server configuration.
    - `tests/test_about_404.py` passes `test_about_uses_source_and_plain_column` and `test_404_shell_and_recovery_link`; `bash scripts/check.sh` passes.
  - _Requirements: R8.1, R8.2, R13.4_

- [ ] 6. Move post tags into taxonomy front matter
  - Agent: `dev` · Depends on: 5
  - Scope: `content/code/*.md`, `content/operations/*.md`, `content/reef-tank/*.md`, `content/tuba/*.md`, `tests/test_tags.py`, `tests/test_urls.py`
  - Design: `design.md` headings "R7 Tags and taxonomy front matter", "R12 Published URLs and drafts" and "Tests"; `design/README.md` heading "Tag pages (`/tags/`, `/tags/<tag>/`)"
  - Acceptance:
    - Every post with tags, including all four drafts, keeps its values and order under `[taxonomies] tags`, with no top-level `tags`/`Tags` left and no post body edit; untagged posts gain no empty taxonomy table.
    - `content/operations/add-wpa_supplicant-to-systemd.md` has `tags = ["network", "systemd", "automation"]` and lowercase `slug = "add-wpa-supplicant-to-systemd"`; its published hyphenated URL is unchanged.
    - `tests/test_tags.py` passes `test_taxonomies_front_matter_and_add_wpa_url`, and `tests/test_urls.py` adds passing `test_add_wpa_public_url_is_stable`; both builds and `bash scripts/check.sh` pass.
  - _Requirements: R7.1, R12.2_

- [ ] 7. Build the tag index and tag pages
  - Agent: `dev` · Depends on: 6
  - Scope: `themes/night/templates/taxonomy_list.html`, `themes/night/templates/taxonomy_single.html`, `themes/night/templates/macros/posts.html`, `themes/night/static/css/night.css`, `tests/test_tags.py`
  - Design: `design.md` headings "R7 Tags and taxonomy front matter" and "Tests"; `design/README.md` heading "Tag pages (`/tags/`, `/tags/<tag>/`)"
  - Acceptance:
    - `taxonomy_list.html` renders h1 `Tags` and the published tag links and counts in name order; `taxonomy_single.html` renders h1 `#<tag>` and the shared year/row index for exactly that tag's published posts.
    - Both templates set `current_nav = "writing"` and render no topic chips or Projects; tags found only on drafts have no page, link or count.
    - `tests/test_tags.py` passes `test_tag_index_exact_set_and_counts`, `test_tag_pages_rows_and_structure` and `test_draft_only_tags_absent_and_no_topic_ui`, while the front-matter test still passes; `bash scripts/check.sh` passes.
  - _Requirements: R7.2, R7.3, R7.4, R13.7_

- [ ] 8. Build the shared Night shell, sidebar and theme CSS
  - Agent: `dev` · Depends on: 7
  - Scope: `themes/night/templates/base.html`, `themes/night/templates/macros/site.html`, `themes/night/templates/page.html`, `themes/night/static/css/night.css`, `themes/night/static/favicon.svg`, `tests/test_shell.py`, `tests/test_feed_metadata.py`
  - Design: `design.md` headings "R2 Shared page shell and sidebar", "R9 Feed and head metadata", "R10 Responsive and accessible behaviour" and "Tests"; `design/README.md` headings "Tokens", "Type", "Layout", "Sidebar", "Footer" and "Behaviour"
  - Acceptance:
    - `base.html` provides the skip link, semantic landmarks, sidebar, `main#main` and footer; `macros/site.html` provides the clef, staff, navigation, Now block and footer. Navigation is exactly Writing, Projects, About, GitHub, RSS, with the correct current item on home, topic, tag, post and About pages.
    - `night.css` defines the Tokens custom properties, six local `@font-face` rules with `swap`, focus, 44px hit areas, 120ms colour transitions, reduced-motion removal, the 860px stack order and the 720px post measure, with no external URL; `favicon.svg` is the local brass-on-ground mark.
    - The Now block reads `data/now.toml` and is absent while `text` is empty; the footer uses the build year. The base head has the baseline metadata and Atom discovery link, and the RSS item reaches `/atom.xml`.
    - `tests/test_shell.py` passes all shell, token, font, favicon, sidebar, current-navigation, Now, footer, baseline-head, focus/motion/hit-area, responsive and contrast tests; `tests/test_feed_metadata.py` adds passing `test_atom_discovery_and_rss_link`; `bash scripts/check.sh` passes.
  - _Requirements: R2.1, R2.2, R2.3, R2.4, R2.5, R2.6, R2.7, R9.1, R9.5, R10.1, R10.2, R10.3, R10.4, R13.10_

- [ ] 9. Build the post page, meta and prose
  - Agent: `dev` · Depends on: 8
  - Scope: `themes/night/templates/page.html`, `themes/night/static/css/night.css`, `tests/test_posts.py`
  - Design: `design.md` headings "R5 Post pages" and "Tests"; `design/README.md` heading "Post — see `post.html`"
  - Acceptance:
    - `page.html` renders the post column with `← All writing`, the mono meta line with the real `YYYY-MM-DD` date, linked topic dot and name, and a positive `<n> min read`, then the h1 and `{{ page.content | safe }}` in `.post-body.prose`; it has no topic chips or Projects.
    - `.prose` supports paragraphs, lists, h2/h3, emphasis, underlined running-text links, blockquotes, scrollable tables, width-limited images and inline code without rewriting owner Markdown; the archive slot, tags/Edit row and Older/Newer cards are added by the next two tasks.
    - `tests/test_posts.py` passes `test_post_anatomy_and_meta` for the elements built here, `test_reading_time_is_positive` and `test_prose_media_and_css_support`; `bash scripts/check.sh` passes.
  - _Requirements: R5.1, R5.2, R5.4, R13.4_

- [ ] 10. Add the conditional archive note
  - Agent: `dev` · Depends on: 9
  - Scope: `themes/night/templates/macros/posts.html`, `themes/night/templates/page.html`, `themes/night/static/css/night.css`, `tests/test_posts.py`
  - Design: `design.md` headings "R5 Post pages", "R13 Tests over the built site" and "Tests"; `design/README.md` heading "Post — see `post.html`"
  - Acceptance:
    - `archive_note()` is the only implementation of the archive predicate: it compares the real post date with the calendar cutoff derived from the build year and `config.extra.archive_after_years`, suppresses `[extra] evergreen = true`, and renders the archive-box icon and exact text with the post year once.
    - `Garmin + ELK Fun` has exactly one note naming 2016; posts inside the threshold and evergreen posts have none; no date is generated for a post.
    - `tests/test_posts.py` passes `test_archive_note_matches_config_and_front_matter` and `test_archive_predicate_threshold_and_evergreen_cases`, reading the threshold from `config.next.toml` with synthetic boundary cases; `bash scripts/check.sh` passes.
  - _Requirements: R5.3, R13.5_

- [ ] 11. Add post tags, Edit link and Older/Newer cards
  - Agent: `dev` · Depends on: 10
  - Scope: `themes/night/templates/page.html`, `themes/night/templates/macros/posts.html`, `themes/night/static/css/night.css`, `tests/test_posts.py`
  - Design: `design.md` headings "R5 Post pages" and "Tests"; `design/README.md` heading "Post — see `post.html`"
  - Acceptance:
    - The post ends with the tags/Edit row and then Older/Newer cards. Tags preserve front-matter order and link to their tag pages, with no empty wrapper on untagged posts; the Edit link always uses `page.relative_path` under `https://github.com/devclef/devclef_site/edit/main/content/`.
    - Older/Newer use the shared published order across all topics, omit missing neighbours, and never link to a draft, the current post or a duplicate-title draft.
    - `tests/test_posts.py` passes `test_tag_links_and_empty_tags_container`, `test_edit_links_use_source_path` with all four source-path examples, `test_older_newer_cards_and_boundaries` and `test_equal_date_order_and_draft_exclusion`, and `test_post_anatomy_and_meta` now checks the complete R5.1 order; `bash scripts/check.sh` passes.
  - _Requirements: R5.5, R5.6, R5.7, R13.4_

- [ ] 12. Convert the code-topic legacy blocks and add the code-block renderer
  - Agent: `dev` · Depends on: 11
  - Scope: `templates/shortcodes/code.html`, `content/code/clientserver-python-scripts.md`, `content/code/gopro-ffmpeg-conversion.md`, `content/code/onconnect-monitoradjust-system-configuration-based-on-network.md`, `content/code/onconnect-updated-to-handle-additional-trigger.md`, `themes/night/static/js/night.js`, `themes/night/templates/page.html`, `themes/night/static/css/night.css`, `tests/test_code_blocks.py`
  - Design: `design.md` headings "R6 Legacy code markers and code blocks", "R11 No third-party requests" and "Tests"; `design/README.md` heading "Post — see `post.html`"
  - Acceptance:
    - `templates/shortcodes/code.html` is shared by both builds and renders an escaped `figure.code-block` with the language header and `pre > code`; `night.css` styles it and `page.html` loads the deferred local `night.js`, which adds the Copy button only in the browser.
    - The four code-topic files, including the GoPro draft, are converted mechanically with code text, indentation, blank lines, position and language preserved, and surrounding prose untouched.
    - `tests/test_code_blocks.py` starts the fixed migration manifest for these files and passes `test_converted_blocks_preserve_code_and_position` for them and `test_copy_control_is_added_by_local_script`; both builds and `bash scripts/check.sh` pass while later conversion tasks remain.
  - _Requirements: R6.1, R6.2, R6.3, R11.3, R13.6_

- [ ] 13. Convert the first group of Operations code blocks
  - Agent: `dev` · Depends on: 12
  - Scope: `content/operations/add-wpa_supplicant-to-systemd.md`, `content/operations/configuring-irssi.md`, `content/operations/elastic-search-snapshots.md`, `content/operations/garmin-elk.md`, `content/operations/logstash-filter-alert.md`, `tests/test_code_blocks.py`
  - Design: `design.md` headings "R6 Legacy code markers and code blocks" and "Tests"; `design/README.md` heading "Post — see `post.html`"
  - Acceptance:
    - The five named Operations posts are converted with the shared `code` shortcode, preserving each region's code, indentation, blank lines, position and language, with no surrounding prose edit.
    - The migration manifest in `tests/test_code_blocks.py` grows to these files, and `test_converted_blocks_preserve_code_and_position` passes for every converted published file so far.
    - Both builds and `bash scripts/check.sh` pass; unconverted files are not yet covered by the final no-marker assertions.
  - _Requirements: R6.1, R6.2, R13.6_

- [ ] 14. Convert the second group of Operations code blocks
  - Agent: `dev` · Depends on: 13
  - Scope: `content/operations/logstash-filter-merge.md`, `content/operations/logstash-learnings.md`, `content/operations/logstash-rabbitmq-integration.md`, `content/operations/logstash-rabbitmq-tuning.md`, `content/operations/one-usb-drive-two-partitions-much-useful.md`, `content/operations/varnish-and-pelican.md`, `tests/test_code_blocks.py`
  - Design: `design.md` headings "R6 Legacy code markers and code blocks" and "Tests"; `design/README.md` heading "Post — see `post.html`"
  - Acceptance:
    - The six named Operations files, including the RabbitMQ integration draft, are converted mechanically with the same preservation rules; `varnish-and-pelican.md` keeps its `description` and body prose.
    - The migration manifest grows to these files, and `test_converted_blocks_preserve_code_and_position` passes for all converted published files so far.
    - Both builds and `bash scripts/check.sh` pass.
  - _Requirements: R6.1, R6.2, R13.6_

- [ ] 15. Convert the remaining Operations blocks and finish code checks
  - Agent: `dev` · Depends on: 14
  - Scope: `content/operations/ns2-dedicated-server-linux.md`, `content/operations/psg.md`, `content/operations/spell-check.md`, `content/operations/unlimited-bash-history.md`, `content/operations/wireshark-fun.md`, `tests/test_code_blocks.py`
  - Design: `design.md` headings "R6 Legacy code markers and code blocks", "R9 Feed and head metadata", "R13 Tests over the built site" and "Tests"; `design/README.md` heading "Post — see `post.html`"
  - Acceptance:
    - The last five Operations files are converted, completing 59 regions in 20 files: 47 `bash`, nine `code`, two `python` and one `ruby`, including both draft files; no legacy marker remains in source, built HTML or Atom content.
    - `tests/test_code_blocks.py` passes `test_source_has_no_legacy_markers`, `test_original_twenty_files_and_language_sequences`, `test_converted_blocks_preserve_code_and_position`, `test_built_code_figures_have_language_and_no_copy_button`, `test_copy_control_is_added_by_local_script` and `test_no_legacy_marker_in_built_pages_or_feed`.
    - Every built code block has the Night figure/language/pre structure and no server-rendered Copy button; both builds and `bash scripts/check.sh` pass.
  - _Requirements: R6.1, R6.2, R6.3, R9.6, R13.6_

- [ ] 16. Replace the Dogecoin iframe and check third-party requests
  - Agent: `dev` · Depends on: 15
  - Scope: `content/operations/dogecoin-mining-pool-dopeys-pool.md`, `tests/test_third_party.py`
  - Design: `design.md` headings "R11 No third-party requests" and "Tests"; `design/README.md` heading "Behaviour"
  - Acceptance:
    - Only the iframe line in the Dogecoin post becomes the ordinary user-initiated YouTube link `https://www.youtube.com/watch?v=7SkMT3WqzLM`; the surrounding prose is unchanged and no iframe, embed or object is emitted.
    - `tests/test_third_party.py` passes `test_dogecoin_video_is_user_initiated_link`, `test_no_external_resource_requests` across built HTML, Atom content and theme CSS while allowing ordinary anchors, and `test_all_theme_assets_resolve_inside_build`.
    - No external font, stylesheet, script, image, media or CSS URL is introduced; both builds and `bash scripts/check.sh` pass.
  - _Requirements: R11.1, R11.2, R11.3, R13.8_

- [ ] 17. Finish page metadata and the Atom feed
  - Agent: `dev` · Depends on: 16
  - Scope: `themes/night/templates/atom.xml`, `themes/night/templates/base.html`, `themes/night/templates/index.html`, `themes/night/templates/section.html`, `themes/night/templates/page.html`, `themes/night/templates/about.html`, `themes/night/templates/taxonomy_list.html`, `themes/night/templates/taxonomy_single.html`, `themes/night/templates/404.html`, `tests/test_feed_metadata.py`, `tests/test_urls.py`
  - Design: `design.md` headings "R9 Feed and head metadata", "R12 Published URLs and drafts" and "Tests"; `design/README.md` headings "Behaviour", "Home (`/`) — see `home.html`", "Topic page (`/operations/` and the others)", "Post — see `post.html`", "Tag pages (`/tags/`, `/tags/<tag>/`)", "About (`/about/`)" and "Not found (`404.html`)"
  - Acceptance:
    - Every page has the exact title pattern, its own or the site meta description, a canonical absolute `https://devclef.com` URL and matching `og:title`, `og:type` and `og:url`; posts use `article`, other pages `website`, including `404.html` and any paginator route.
    - `atom.xml` is a custom Atom 1.0 feed with the same published-post collector as the home page: all 22 published posts, none of the four drafts, absolute ids/links, real dates, newest first, and XML-escaped rendered content with the converted code figures and no third-party embed.
    - `tests/test_feed_metadata.py` passes `test_document_titles`, `test_meta_descriptions`, `test_canonical_and_open_graph`, `test_atom_discovery_and_rss_link`, `test_atom_well_formed_complete_and_absolute` and `test_atom_content_matches_night_rendering`; `tests/test_urls.py` adds passing `test_new_urls_exist` for `/about/`, `/tags/`, all 23 tag pages and `/atom.xml`.
    - All earlier tests, both builds, the 27 published URLs and `bash scripts/check.sh` still pass.
  - _Requirements: R9.2, R9.3, R9.4, R9.6, R12.2, R13.7_
