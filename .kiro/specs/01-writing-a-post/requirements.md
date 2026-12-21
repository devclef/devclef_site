# Requirements: 01 Writing a post

Add a standard-library authoring command that creates a safe draft skeleton and
a README writing guide. This spec adds tooling and documentation only. It does
not publish a post, create site copy, change the design, or alter either Zola
build.

Paths below are relative to the repository root. The command is run with
`python3`, uses only the Python standard library, and needs no package install,
network access, JavaScript, Node, bundler, or build step other than Zola.

## R1 Create a post with `tools/new_post.py`

**R1.1** Running `python3 tools/new_post.py` with a title and an existing topic
creates exactly one UTF-8 Markdown file at
`content/<topic>/<slug>.md`. The command accepts `--slug`, `--date`, and
`--new-topic` as specified below.

**R1.2** On success, the command prints the new post's repository-relative path
to standard output, including a trailing newline, and exits with status 0. It
prints no success message that a caller could mistake for the path.

**R1.3** The generated post has an empty body after the closing `+++` front
matter delimiter. The command writes no heading, placeholder prose, summary,
date text, bio, project description, or other invented site content.

**R1.4** The command writes only the new post and, with `--new-topic`, the new
topic's `_index.md`. It does not write `data/projects.toml`, `data/now.toml`,
`config.toml`, `config.next.toml`, `scripts/urls.txt`, templates, styles, or any
existing content file.

**R1.5** Missing or invalid arguments, an invalid date or slug, an unknown
topic, and an output collision all produce a non-zero exit status and a useful
message on standard error. A failed invocation creates no post, topic
directory, or `_index.md`.

**R1.6** The command is deterministic when all arguments are supplied. In
particular, tests can supply `--date` and `--slug`; no test needs to patch the
clock or depend on the current date.

## R2 Exact front matter and draft defaults

**R2.1** The generated front matter is valid TOML between `+++` delimiters and
contains exactly these post keys: `title`, `date`, `slug`, and `draft`, followed
by a `[taxonomies]` table with `tags = []` and an `[extra]` table with
`evergreen = false`. There are no other post keys or tables.

**R2.2** `title` is exactly the title argument, TOML-escaped so that quotes,
backslashes, and non-ASCII characters survive a TOML parse. `slug` is the
resolved slug described in R3. `date` is a TOML date, not a quoted string. Tags
are an empty array, and the `extra` values are booleans.

**R2.3** A new post is a draft: `draft = true` is always written. Publishing is
a deliberate edit to `draft = false`; the create command never writes a
published post and has no flag that does so.

**R2.4** The optional post fields `description` and `updated` are absent, not
empty strings. `author`, `categories`, and legacy top-level `tags` are also
absent. The writing guide explains how to add the optional fields by hand.

**R2.5** A front matter parser using Python's `tomllib` observes exactly the
keys and values in R2.1 through R2.4. In particular, a generated post parses as
an object whose top-level `title`, `date`, `slug`, and `draft` values and nested
`taxonomies.tags` and `extra.evergreen` values match the command arguments and
defaults.

## R3 Slug and date behaviour

**R3.1** Without `--slug`, the slug is derived from the title: ASCII letters and
digits are lowercased into words, each run of other characters becomes one
separator, and separators are joined with a single hyphen with no leading or
trailing hyphen. For example, punctuation and repeated whitespace cannot
produce an empty separator, a double hyphen, or an uppercase slug.

**R3.2** `--slug <slug>` replaces the derived slug. The resolved slug is used
both for the `slug` front matter value and for the filename. An explicit slug
is accepted only when it is already a safe lowercase URL segment matching
`[a-z0-9]+(?:-[a-z0-9]+)*`; it is not silently rewritten.

**R3.3** A derived or explicit slug that is empty, would make the path escape
`content/<topic>/`, or cannot produce a valid `.md` filename is refused. The
error asks for a usable `--slug`; it never chooses a different output path.

**R3.4** Without `--date`, the front matter date is the command's local calendar
date in `YYYY-MM-DD` form. With `--date YYYY-MM-DD`, that exact valid calendar
date is used instead. An impossible or differently formatted date is refused
without creating output.

**R3.5** `--date` changes front matter only. It does not add a date prefix to
the filename, change the slug, or alter the output path rule in R1.1.

## R4 Existing topics, topic listing, and `--new-topic`

**R4.1** A topic is a directory below `content/` that contains an `_index.md`.
The root `content/_index.md` is the home page, not a topic. Thus the topics in
the current repository are `code`, `operations`, `reef-tank`, and `tuba`;
`reef-tank` is valid even though its only post is a draft and it is not shown on
the site.

**R4.2** Without `--new-topic`, a topic with no `_index.md` is unknown. The
command refuses to create a post there, exits non-zero, and writes to standard
error the available topic names in a stable sorted order plus a pointer to
`--new-topic`. The listing contains no files and includes no root home-page
entry.

**R4.3** `--new-topic` permits a topic name that does not yet exist, creates
`content/<topic>/_index.md`, and then creates the requested post in that
directory. The topic name is a single safe directory segment matching
`[a-z0-9]+(?:-[a-z0-9]+)*`.

**R4.4** The generated topic `_index.md` has TOML front matter with `title`,
`sort_by = "date"`, and `template = "section.html"`, plus an empty body. `title`
is formed mechanically by splitting the topic name on hyphens, capitalising the
words, and joining them with spaces. It has no description, colour, body text,
or other invented content. The file parses with `tomllib` and contains no keys
beyond those three.

**R4.5** Using `--new-topic` for a directory that already exists is refused,
whether or not it contains an `_index.md`; an existing topic is used without
the flag. This rule prevents the command from adopting a stray directory or
replacing topic metadata. No existing directory or file is changed.

**R4.6** If creating the post after a new topic fails, the command removes only
the topic directory and `_index.md` it created in that invocation. It leaves no
partial topic behind and never deletes pre-existing work.

## R5 Never overwrite

**R5.1** If `content/<topic>/<slug>.md` already exists, the command refuses,
leaves its bytes and metadata untouched, and creates nothing else. The error
names the existing path and suggests choosing another slug.

**R5.2** A collision for a new topic's `_index.md` follows the same rule. The
command does not truncate, replace, append to, or merge with an existing post or
index.

**R5.3** Output creation is exclusive rather than a check followed by a
truncate-and-write. A file appearing at the target path between validation and
creation causes a refusal, not an overwrite.

## R6 Isolated automated tests

**R6.1** `tests/test_new_post.py` uses `unittest`, `tempfile`, `pathlib`,
`subprocess`, `sys`, and `tomllib` from the standard library. It tests the real
`tools/new_post.py` command without importing third-party packages or calling
Zola, Docker, the network, or GitHub.

**R6.2** Every test creates its own temporary repository-shaped directory with
its own `tools/` and `content/` fixtures and removes it afterwards. Tests never
run the command against the repository's real `content/`, never alter existing
posts, and never depend on the checkout's topics, generated files, current date,
or another test's state.

**R6.3** The tests invoke the command through `subprocess` using
`sys.executable`, capture standard output and standard error, and assert exit
statuses. Coverage includes: successful creation and the printed relative path;
default and custom slugs; default and explicit dates; invalid dates; malformed
slugs; unknown-topic refusal and the sorted topic listing; `--new-topic` and its
`_index.md`; post and index collision refusal; and proof that failed commands
leave no files or partial directories.

**R6.4** Front matter tests extract the text between the `+++` delimiters and
parse it with `tomllib`. They assert the exact key set, types, empty tag array,
`draft = true`, `extra.evergreen = false`, escaped title round-trip, date value,
slug, and empty Markdown body rather than comparing only a rendered string.

**R6.5** Tests pass in any order and on repeated runs in the same checkout. The
existing `python3 -m unittest discover -s tests` entry point discovers them;
`scripts/check.sh` needs no change.

## R7 README Writing guide

**R7.1** `README.md` gains a `## Writing` section, while its unrelated existing
sections stay as they are. The section gives the complete create command with
placeholders for the title and topic and documents `--slug`, `--date`, and
`--new-topic` with the defaults and refusal behaviour in R1 through R5.

**R7.2** The guide explains the one-file content model: a post is one Markdown
file in a topic folder; a new topic also has the generated `_index.md`; existing
posts keep their filenames and slugs; and normal authoring does not require
editing templates, styles, theme files, or `data/`.

**R7.3** The guide shows the generated front matter and explains `title`,
`date`, `slug`, `draft`, `[taxonomies] tags`, and `[extra] evergreen`. It says
that `description` and `updated` may be added by hand, that tags belong under
`[taxonomies]`, and that old posts must not be migrated merely to match the new
skeleton.

**R7.4** Draft preview is documented as:

```
bash scripts/zola.sh --config config.next.toml serve --drafts
```

The guide also gives the ordinary local preview
`bash scripts/zola.sh --config config.next.toml serve`. Both commands use the
pinned Zola wrapper rather than a bare `zola`.

**R7.5** Publishing is documented as changing `draft = true` to
`draft = false`, running `bash scripts/check.sh`, and then merging the post to
`main`, which publishes through the repository's existing deployment. The guide
must not tell an agent to push, and must not claim that a draft appears in a
normal build.

**R7.6** The content/data documentation states that `data/projects.toml` and
`data/now.toml` are owner-written and are not inputs to `tools/new_post.py`; the
new-post command neither needs nor updates them. It also states that an empty
Now `text` hides that block, and that an absent project description is omitted
rather than filled in.

**R7.7** The evergreen documentation explains that a normal old post receives
the archive note after `config.extra.archive_after_years` (default five years),
while `[extra] evergreen = true` keeps that note off a post whose details remain
current. `false` is the generated default. The text refers to the Night post
anatomy rather than restating its colours, type, or layout.

**R7.8** The guide records the project constraints that matter to an author:
no third-party requests, self-hosted assets only, no build step other than
Zola, Python tooling and tests from the standard library only, and no invented
content. It also explains that `scripts/urls.txt` protects existing published
paths and that a post's published URL must not be changed after publication.

## R8 Preserve the existing site

**R8.1** Every existing file under `content/`, including all post bodies and
front matter and every topic `_index.md`, remains byte-for-byte unchanged.

**R8.2** `templates/`, `themes/` (including `themes/night/` when present),
`static/`, `data/`, `config.toml`, `config.next.toml`, `.gitmodules`, and
`scripts/urls.txt` remain unchanged by this work. No cut-over or live-theme
change is part of this spec.

**R8.3** The generated tooling does not add a topic, post, feed entry, tag page,
or other published output to the repository as part of this spec. Test-created
posts exist only in temporary directories and are removed with them.

**R8.4** The rendered output of the existing live `config.toml` build remains
unchanged. While `config.next.toml` exists, the existing next-site output also
remains unchanged apart from build metadata unrelated to content. No existing
published path in `scripts/urls.txt` is removed or renamed.

**R8.5** `bash scripts/check.sh` passes after every implementation task: both
Zola builds, both internal-link checks, every `scripts/urls.txt` check, and the
complete `python3 -m unittest` suite. New tests use only the environment and
paths that script already provides and require no changes to it.