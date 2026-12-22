# Design: 02 Cut over

This spec makes the Night site the live site. `config.next.toml` becomes
`config.toml`, `themes/terminus` is removed, the topic front matter loses two
terminus-era keys, and `README.md` stops describing the beside-build. It adds
no template, style or content, and changes no post.

State today: `config.toml` builds `theme = "terminus"` and hides
`content/about.md` with `ignored_content`. `config.next.toml` builds
`theme = "night"`. `scripts/check.sh` builds both while `config.next.toml`
exists and runs `git submodule update` while `.gitmodules` is non-empty.

Paths are relative to the repository root.

## R1 One configuration

`config.toml` is replaced by the content of `config.next.toml`, key for key,
and `config.next.toml` is deleted with `git rm` in the same task. Doing both
in one task keeps `scripts/check.sh` green: it never sees two Night builds or
a live site on a missing theme.

The new `config.toml` is exactly:

```toml
base_url = "https://devclef.com"
title = "DevClef"
description = "DevClef — Static site powered by Zola"
default_language = "en"
compile_sass = false
build_search_index = false
generate_feeds = true
feed_filenames = ["atom.xml"]
taxonomies = [
  { name = "tags", feed = false },
]
theme = "night"

[extra]
bio = "..."          # copied verbatim from config.next.toml
archive_after_years = 5
```

The `bio` value is copied byte for byte from `config.next.toml`; the task
writes no new text. The keys `categories`, `ignored_content`, `[extra] author`,
`main_menu`, `socials` and `[extra.responsive_images]` are not carried over.
`grep -rn` over `themes/night/` for `config.extra`, `config.taxonomies`,
`main_menu`, `socials`, `author` and `responsive_images` shows only `bio` and
`archive_after_years` are read; the task re-runs that check and reports it.

Dropping `ignored_content` is what serves `/about/`: `content/about.md`
(`template = "about.html"`) is then built.

`scripts/check.sh` needs no edit. Its `if [ -f config.next.toml ]` block is
skipped, so `SITE_NEXT_OUT` stays `""` and `check_urls.py` gets one folder
(`$SITE_OUT`, `.cache/site`). The step "zola build (config.toml, the live
site)" now builds Night. Search index files are no longer built, which is
correct: `build_search_index = false`.

Tests: `tests/site_helpers.py` already has `config_file()` and `load_toml()`
fall back to `config.toml`, and `site_dir()` falls back to `SITE_OUT`. The
tests read the same Night pages as before. No helper change is needed.

## R2 Terminus is gone

In one task:

1. `git submodule deinit -f themes/terminus`
2. `git rm -f themes/terminus` (removes the gitlink and the working tree).
3. Delete the `[submodule "themes/terminus"]` block from `.gitmodules`. It is
   the only block, so `git rm .gitmodules`.
4. Remove `.git/modules/themes/terminus` if present. It is not tracked and the
   task mentions it in the commit message only.
5. Remove the word `terminus` from every tracked file outside `.kiro/specs/`
   that the task can change. Today only `config.toml` (fixed by R1),
   `.gitmodules` (removed) and `tests/test_site_helpers.py` name it. In that
   test, the strings `theme = "terminus"` are fixture text written to a
   temporary folder, not a use of the theme. The task renames the fixture value
   to `"live-theme"` in the two places. That is a data rename inside a
   fixture; the assertions stay the same. `CLAUDE.md` and
   `.kiro/agents/**` also name terminus. They are owner-only, so R2.4 is
   checked over the files the build and the tests read (see `## Tests`), and
   the owner list covers the rest.

`scripts/check.sh` skips `git submodule update` because `[ -s .gitmodules ]`
is false once the file is gone. The `.github/workflows` checkout flag
`submodules: recursive` is harmless and stays for the owner.

## R3 Topic pages need no terminus settings

Front matter edits, one line each. The keys are dropped; nothing else in the
file changes.

| File | Drops | Keeps |
|---|---|---|
| `content/_index.md` | `paginate_by = 5` | `title` |
| `content/code/_index.md` | `paginate_by` | `title`, `description`, `sort_by`, `template` |
| `content/operations/_index.md` | `paginate_by` | `title`, `description`, `sort_by`, `template` |
| `content/reef-tank/_index.md` | `paginate_by`, `transparent` | `title`, `description`, `sort_by`, `template` |
| `content/tuba/_index.md` | `paginate_by`, `transparent` | `title`, `description`, `sort_by`, `template` |

Why the night templates do not need them:

- `paginate_by`: `themes/night/templates/section.html` reads the posts with
  `get_section(path=section.relative_path)`, then `topic.pages`, never
  `paginator`. Its comment says `paginate_by` empties `section.pages`, so
  removing the key makes that line unnecessary but harmless. No test or
  template reads `paginator`.
- `transparent`: `themes/night/templates/macros/posts.html` walks
  `root.subsections` and each subsection's own `pages`. No template reads
  the root section's `pages` for a topic post. The root has only
  `about.md` as a direct page, and `index.html` does not list it.
- `template = "section.html"` stays: Zola would pick it by default, but
  `tools/new_post.py` writes it into a new topic and `tests/test_new_post.py`
  checks it, so it stays for consistency.

Before the edit the task builds the site from `config.next.toml` into
`.cache/before`; after the R1 and R3 edits it builds `config.toml` into
`.cache/after`; then it compares the two with `diff -r`. They must match. The
comparison is a manual step in the task; the `.cache` folder is git-ignored.
`.gitignore` already lists `/.cache/`.

Tests: `tests/test_topics.py`,
`test_shared_section_front_matter_is_preserved`, is edited in the same task.
`assertIn("paginate_by", data)` becomes `assertNotIn("paginate_by", data)`, and
the `transparent` check becomes `assertNotIn("transparent", data)` for every
topic. The `template` and `sort_by` assertions stay. This is an update to a
rule the owner has changed, not a weakened check: the test still fails if
the keys come back.

The R3.2 and R3.3 checks already exist: `test_topic_pages_have_no_projects_or_pagination`
and the reef-tank checks of `tests/test_topics.py`.

## R4 Tests pass unchanged

Apart from the one test in R3, no test file is edited, apart from the
fixture rename in `tests/test_site_helpers.py` named in R2. Both are in the
tasks that cause them.

`SITE_NEXT_OUT` is empty after the cut-over, so `site_dir()` and
`build_roots()` return `SITE_OUT` only. `tests/test_urls.py` iterates over
the one root. `tests/test_site_helpers.py` already covers the empty
`SITE_NEXT_OUT` fallback (`test_empty_next_out_falls_back_to_out`).

## R5 Published URLs

`scripts/check_urls.py` and `tests/test_urls.py` check `scripts/urls.txt`
against the one build. `scripts/urls.txt` is untouched.

To prove R5.3, the task keeps a list of `index.html` paths of the old live
build. It builds the live site with the terminus config from the previous
commit, in the first task, before R1 and R2, with the unchanged `config.toml` and the
`themes/terminus` submodule. The list goes in the pull request text,
not in the repository. Any path lost that is in `scripts/urls.txt` fails
`scripts/check.sh`. Any path lost that is not in `scripts/urls.txt` (for
example `/categories/…` pages, `/page/2/`) is reported for the owner.

## R6 README.md describes the site as it is

Sections that change, using only facts of the repository:

- `# DevClef — Zola static site` intro: keeps the Zola and Dockerfile
  sentence; adds one sentence that the site uses the Night theme from
  `themes/night/`, configured only by `config.toml`.
- `## Local development (without Docker)`: the command becomes
  `bash scripts/zola.sh serve` (the pinned Zola 0.21.0, no bare `zola`). The
  URL line stays.
- `### Preview drafts`: the paragraph beginning "When `config.next.toml`
  exists" and its code block with the two `--config` commands are deleted,
  and so is the following paragraph about both commands being conditional.
  The first two commands and their sentences stay.
- `### Publish` step 2: "This builds both site configurations" becomes
  "This builds the site".
- `## Configuration` and `## Project structure`: `config.toml` is described as
  the Zola configuration of the Night site. `templates/` is not in the
  repository (the theme holds templates), so the line becomes
  `themes/night/` with "the Night theme: templates, styles, static files". The
  lines for `tools/`, `tests/`, `data/` and `static/fonts/` are added only
  as one phrase each, from `CLAUDE.md`'s layout table.
- Everything else, in particular the Writing section apart from the two
  edits above, stays.

No sentence about the design, the owner or the history is added.

## Tests

`tests/test_cut_over.py` (new, standard library only, no state shared between
tests). It reads the repository files, not the build, and one built page:

- `ConfigTests.test_live_config_uses_night`: `load_toml("config.toml")["theme"] == "night"`.
- `ConfigTests.test_next_config_is_gone`: `config.next.toml` does not exist.
- `ConfigTests.test_terminus_only_keys_are_gone`: `config.toml` has no
  `ignored_content`, `categories` taxonomy, `main_menu`, `socials`,
  `extra.author` or `extra.responsive_images`.
- `ConfigTests.test_next_site_keys_are_kept`: `config.toml` has
  `generate_feeds`, `feed_filenames`, the `tags` taxonomy with `feed = false`
  and `extra.archive_after_years`.
- `TerminusTests.test_no_terminus_theme_folder`: `themes/terminus` is absent
  and `themes/` holds only `night`.
- `TerminusTests.test_no_gitmodules_entry`: `.gitmodules` is absent, or has no
  `terminus`.
- `TerminusTests.test_no_tracked_file_names_terminus`: `git ls-files` (run with
  `subprocess`, skipped when `.git` is missing) lists no path with
  `terminus`; the content of every tracked file outside `.kiro/`, `CLAUDE.md`,
  `.github/` and `tests/test_cut_over.py` has no `terminus`.
- `FrontMatterTests.test_no_terminus_section_keys`: every `content/**/_index.md`
  has no `paginate_by` or `transparent`.
- `BuiltSiteTests.test_live_build_is_night`: the built home page, from
  `site_dir()`, links `/css/night.css` (the stylesheet the base template
  emits) and the built site has `about/index.html`, `atom.xml` and
  `404.html`.
- `ReadmeTests.test_readme_has_no_beside_build`: `README.md` has none of
  `config.next.toml`, `--config`, `terminus`, `submodule`.

`base.html` emits `<link rel="stylesheet" href="{{ get_url(path='css/night.css') }}">`,
so the test looks for a `link` whose `href` ends in `/css/night.css`.

Existing tests reused: all of `tests/`, in particular `tests/test_urls.py`,
`tests/test_topics.py`, `tests/test_home.py`, `tests/test_about_404.py` and
`tests/test_site_helpers.py`.
