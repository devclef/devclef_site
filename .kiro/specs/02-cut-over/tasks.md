# Tasks: 02 Cut over

## Rules for every task

- This spec is the cut-over. Each task changes what devclef.com serves, so
  the owner merges every pull request, in task order. Work within the
  ticket's Scope and the `dev` paths in `.github/agents.json`, and change
  nothing else. Never touch `design/`, `scripts/`, `.github/`, `.kiro/**`,
  `Dockerfile`, `.dockerignore`, `.gitignore`, `CLAUDE.md` or `public/`.
- Build beside, then cut over: until task 1 is merged, `config.toml` still
  builds terminus. After task 1, `config.toml` builds Night and there is no
  second build.
- Published URLs never change. Do not edit `scripts/urls.txt`. Keep every
  post `slug` and topic folder. A path lost by the cut-over that is not in
  `scripts/urls.txt` is reported in the pull request text for the owner.
- Make no third-party requests. No CDN, web-font service, analytics or embed.
  Add no JavaScript, Node, bundler or package manager.
- Never invent content. Copy `bio` and every other value byte for byte from
  `config.next.toml`. Write no new site text. Change no post body, `slug`,
  `date` or other post front matter.
- Use only the Python standard library in `tests/` (`unittest`, `tomllib`,
  `html.parser`, `pathlib`, `subprocess`). Each test uses its own data and
  passes in any order.
- Leave `bash scripts/check.sh` passing after the task on its own: the build,
  internal links, every path in `scripts/urls.txt`, and the tests. Run only
  targeted checks while working; the Task Runner runs the full check.

- [ ] 1. Switch config.toml to the Night config and add the config tests
  - Agent: `dev` · Depends on: none
  - Scope: `config.toml`, `config.next.toml`, `tests/test_cut_over.py`
  - Design: `design.md` headings "R1 One configuration", "R5 Published URLs", "Tests"
  - Acceptance:
    - Before any edit, the task builds the old live site into `.cache/before` and lists its `index.html` paths in the pull request text.
    - `config.toml` is the content of `config.next.toml`, key for key and byte for byte, with `theme = "night"`, and has none of `ignored_content`, the `categories` taxonomy, `main_menu`, `socials`, `[extra] author` or `[extra.responsive_images]`.
    - `config.next.toml` is deleted with `git rm`, in the same commit.
    - A search over `themes/night/` shows no template reads a dropped key; the task reports the result.
    - `bash scripts/zola.sh build --output-dir .cache/site --force` builds Night and serves `/about/`, `/tags/`, `/atom.xml` and `404.html`.
    - `tests/test_cut_over.py` has `ConfigTests` (`test_live_config_uses_night`, `test_next_config_is_gone`, `test_terminus_only_keys_are_gone`, `test_next_site_keys_are_kept`) and `BuiltSiteTests.test_live_build_is_night`, and they pass.
    - `python3 -m unittest tests.test_urls tests.test_topics tests.test_home tests.test_about_404 tests.test_site_helpers -q` passes with `SITE_OUT` set and `SITE_NEXT_OUT` empty.
  - _Requirements: R1.1, R1.2, R1.3, R1.4, R1.5, R1.6, R1.7, R4.2, R4.3, R4.4, R5.1, R5.2, R5.3, R5.4_

- [ ] 2. Remove the terminus submodule
  - Agent: `dev` · Depends on: 1
  - Scope: `themes/terminus`, `.gitmodules`, `tests/test_site_helpers.py`, `tests/test_cut_over.py`
  - Design: `design.md` headings "R2 Terminus is gone", "Tests"
  - Acceptance:
    - `themes/terminus` is gone from the working tree and the git index (`git rm -f`, after `git submodule deinit -f`).
    - `.gitmodules` is deleted, because the terminus entry was its only block.
    - In `tests/test_site_helpers.py` the fixture value `terminus` becomes `live-theme` in the two places; no assertion changes.
    - `tests/test_cut_over.py` gains `TerminusTests` (`test_no_terminus_theme_folder`, `test_no_gitmodules_entry`, `test_no_tracked_file_names_terminus`), and they pass.
    - `themes/` holds only `night`, and no tracked file outside `.kiro/`, `.github/` and `CLAUDE.md` names `terminus`.
    - The pull request text lists the `terminus` mentions left in owner-only paths.
  - _Requirements: R2.1, R2.2, R2.3, R2.4, R2.5, R4.1_

- [ ] 3. Drop paginate_by and transparent from the _index.md files
  - Agent: `dev` · Depends on: 1
  - Scope: `content/_index.md`, `content/code/_index.md`, `content/operations/_index.md`, `content/reef-tank/_index.md`, `content/tuba/_index.md`, `tests/test_topics.py`, `tests/test_cut_over.py`
  - Design: `design.md` headings "R3 Topic pages need no terminus settings", "Tests"
  - Acceptance:
    - No `_index.md` under `content/` sets `paginate_by` or `transparent`; each topic keeps `title`, `description`, `sort_by` and `template = "section.html"`, and the root keeps `title`. Bodies are unchanged.
    - `test_shared_section_front_matter_is_preserved` in `tests/test_topics.py` asserts `paginate_by` and `transparent` are absent and keeps its `template` and `sort_by` checks. No other test changes.
    - `tests/test_cut_over.py` gains `FrontMatterTests.test_no_terminus_section_keys`, and it passes.
    - `diff -r` of the build before and after the edit shows no difference, and no `/<topic>/page/2/` is built.
    - `/reef-tank/` shows no post and is not listed on the home page or in the navigation.
    - `python3 -m unittest tests.test_topics tests.test_cut_over -q` passes.
  - _Requirements: R3.1, R3.2, R3.3, R3.4, R3.5, R4.1_

- [ ] 4. Update README.md for the single Night site
  - Agent: `dev` · Depends on: 2, 3
  - Scope: `README.md`, `tests/test_cut_over.py`
  - Design: `design.md` headings "R6 README.md describes the site as it is", "Tests"
  - Acceptance:
    - `README.md` says the site uses the Night theme from `themes/night/` and that `config.toml` is the only configuration.
    - It has no `config.next.toml`, `--config`, `terminus`, `submodule` or `git submodule update`; the local command is `bash scripts/zola.sh serve`, with `--drafts` where drafts are meant.
    - The "Preview drafts" text about `config.next.toml` and its two `--config` commands is removed, and Publish step 2 says "This builds the site".
    - The Configuration and Project structure sections describe `config.toml` and `themes/night/` as they are; no new text about the design, the owner or history.
    - The Writing section is unchanged apart from the removed lines.
    - `tests/test_cut_over.py` gains `ReadmeTests.test_readme_has_no_beside_build`, and it passes.
  - _Requirements: R6.1, R6.2, R6.3, R6.4, R6.5_
