# Requirements: 02 Cut over

Make Night the live theme and retire terminus. After this spec, `config.toml`
builds the Night site, `themes/terminus` is gone, and the site at
<https://devclef.com> looks as the Night design in `design/` says. This is the
cut-over named in `CLAUDE.md`, section "Build beside, then cut over".

Everything here changes what devclef.com serves. Every pull request of this
spec is merged by the owner (see `## For the owner`).

## R1 One configuration

R1.1 `config.toml` sets `theme = "night"`.

R1.2 `config.toml` carries every key `config.next.toml` has today, with the
same values: `base_url`, `title`, `description`, `default_language`,
`compile_sass`, `build_search_index = false`, `generate_feeds = true`,
`feed_filenames = ["atom.xml"]`, the `tags` taxonomy with `feed = false`, and
`[extra]` with `bio` and `archive_after_years`.

R1.3 `config.toml` no longer has the terminus-only keys: the `categories`
taxonomy, `ignored_content`, `[extra] author`, `main_menu`, `socials`, and
`[extra.responsive_images]`. A reviewer finds no template of `themes/night/`
that reads them.

R1.4 `config.next.toml` does not exist.

R1.5 `bash scripts/check.sh` builds one site, from `config.toml`. It prints no
"next site" step, and `SITE_NEXT_OUT` is empty.

R1.6 The built site from `config.toml` is the site `config.next.toml` built
before the cut-over: the same set of HTML pages, and the same `atom.xml`,
`favicon.svg`, CSS and font files.

R1.7 `content/about.md` is built by `config.toml`: `/about/` is served.

## R2 Terminus is gone

R2.1 `themes/terminus` does not exist in the working tree or in the git index.

R2.2 `.gitmodules` has no `themes/terminus` entry. The file is deleted when no
other submodule is left.

R2.3 No tracked file under `themes/` other than `themes/night/` remains.

R2.4 No tracked file outside `.kiro/`, `.github/` and `CLAUDE.md` names
`terminus`. Those owner-only paths are on the owner's list.

R2.5 `bash scripts/check.sh` does not run `git submodule update`, because
`.gitmodules` is empty or absent.

## R3 Topic pages need no terminus settings

R3.1 No `_index.md` under `content/` sets `paginate_by` or `transparent`.
Each topic `_index.md` keeps `title`, `description`, `sort_by` and
`template = "section.html"` (`tools/new_post.py` writes that key into a new
topic, and `tests/test_new_post.py` checks it). The root `content/_index.md`
keeps `title`. The Markdown bodies stay as they are.

R3.2 `/code/`, `/operations/` and `/tuba/` are built from
`themes/night/templates/section.html` by Zola's default rule, with the same
rows as before. No topic page is paginated: no `/<topic>/page/2/` is built.

R3.3 `/reef-tank/` still shows no published post, and the topic is still not
listed on the home page or in the navigation.

R3.4 The build output stays the same: the HTML of every page built from
`config.toml` after this change equals the HTML built from `config.next.toml`
before it.

R3.5 No post body, `slug`, `date` or other post front matter changes.

## R4 Tests pass unchanged

R4.1 One test changes: `test_shared_section_front_matter_is_preserved` in
`tests/test_topics.py` asserted the terminus-era keys `paginate_by` and
`transparent`. It asserts they are absent instead, and keeps its `template`
and `sort_by` checks. No other test is edited, deleted or weakened. The new
module `tests/test_cut_over.py` is added.

R4.2 With `SITE_NEXT_OUT` empty, every test that reads the built site reads
`SITE_OUT`, through `tests/site_helpers.py`, and passes.

R4.3 `python3 -m unittest discover -s tests -q` passes with `SITE_OUT` set to a
build of `config.toml` and `SITE_NEXT_OUT` unset or empty.

R4.4 A test that read the live site only to prove terminus was in place does
not exist, so nothing fails for the loss of terminus.

## R5 Published URLs

R5.1 Every path in `scripts/urls.txt` is served by the build of `config.toml`:
`scripts/check_urls.py` passes with the one build folder.

R5.2 The built site still serves `/about/`, `/tags/`, `/atom.xml` and the
404 page, which the Night build served before the cut-over.

R5.3 No path of the old live build is lost because terminus is gone. A
reviewer compares the list of `index.html` paths of the old live build with the
new one. Each path missing from the new one is either on the owner's list in
`## For the owner`, or in none of `scripts/urls.txt`.

R5.4 `scripts/urls.txt` is not edited.

## R6 README.md describes the site as it is

R6.1 `README.md` states that the site uses the Night theme from
`themes/night/`, and that `config.toml` is the only configuration.

R6.2 `README.md` has no instruction that needs `config.next.toml`, a
`--config` flag, `themes/terminus`, a submodule checkout, or
`git submodule update`. The one local command is
`bash scripts/zola.sh serve`, with `--drafts` where drafts are meant.

R6.3 `README.md` keeps the Writing section as it is, apart from the lines R6.2
removes.

R6.4 Every command in `README.md` runs in a fresh clone with no extra
checkout step.

R6.5 `README.md` invents no text: each statement about the site is true of the
repository after the cut-over.

## For the owner

These changes are in owner-only paths. No task of this spec changes them.

- Delete `public/elasticlunr.min.js` and `public/search_index.en.js`. They are
  build output committed by accident. The Night site builds with
  `build_search_index = false` and does not use them.
- Drop `submodules: recursive` from the `actions/checkout` step in
  `.github/workflows/docker-publish.yml` and `.github/workflows/ci.yml`. No
  submodule is left after R2. Until then the step is harmless.
- Update `CLAUDE.md`, `.kiro/agents/prompts/dev.md` and
  `.kiro/agents/prompts/spec-author.md`: they still describe terminus and the
  beside-build.
- Check `Dockerfile` and `.dockerignore` for a line that copies or skips
  `themes/terminus`. Change it if one exists.
- Merge every pull request of this spec yourself. Each one changes what
  devclef.com serves, and every merge to `main` goes live.
- Merge the pull requests in task order. The one that switches `config.toml`
  is the moment devclef.com changes.
- After the last pull request, `scripts/check.sh` may drop its now unused
  `config.next.toml` and submodule steps. This is optional: they are skipped
  when the file and `.gitmodules` are absent.
