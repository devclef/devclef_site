# Design: 01 Writing a post

This spec adds one authoring tool, its tests, and one README section. It adds
no post or topic to the repository and changes no template, stylesheet, data
file, or Zola configuration. At the time of writing, `tools/`, `tests/`, and
`themes/night/` do not exist, and `config.next.toml` is absent. The only live
configuration is `config.toml` (`theme = "terminus"`). The README must
therefore describe the next-site commands conditionally rather than implying
that `config.next.toml` can be used in this checkout today.

Paths below are relative to the repository root unless stated otherwise.

## R1 Create a post with `tools/new_post.py`

### Command-line interface

`tools/new_post.py` is a standalone Python 3 program run as:

```text
python3 tools/new_post.py "Post title" TOPIC [--slug SLUG] [--date YYYY-MM-DD] [--new-topic]
```

`title` and `topic` are positional arguments in that order. `argparse` supplies
`--help`, rejects missing or unknown arguments, and returns status 2 for
command-line syntax errors. The program has no third-party imports and needs
no `tools/__init__.py`.

The normal forms are:

```text
python3 tools/new_post.py "Post title" code
python3 tools/new_post.py "Post title" code --slug chosen-slug --date 2026-12-21
python3 tools/new_post.py "Post title" reef-notes --new-topic
```

`main(argv=None, today=None, writer=None)` returns the exit status and is
guarded by the usual `if __name__ == "__main__"` entry point. The console entry
point passes neither optional dependency, so production uses the local clock
and the exclusive writer. The optional arguments are dependency injection for
deterministic tests, not CLI flags or environment-controlled behaviour.
`build_parser()` defines the CLI. Other small functions have single
responsibilities:

| Function | Responsibility |
| --- | --- |
| `derive_slug(title)` | Build the ASCII-only slug described in R3. |
| `validate_slug(slug)` | Reject an empty or unsafe resolved slug without rewriting it. |
| `validate_topic(topic)` | Require one safe topic directory name. |
| `resolve_date(value, today=None)` | Parse an explicit date or return `date.today()` when omitted; the optional `today` argument is the test clock seam. |
| `discover_topics(content_dir)` | Return sorted names of immediate child directories that contain `_index.md`. |
| `toml_string(value)` | Quote and escape one TOML basic string. |
| `post_document(title, slug, day)` | Return the complete post bytes as text. |
| `topic_document(topic)` | Return the complete topic `_index.md` text. |
| `write_exclusive(path, data)` | Create one file with exclusive-create semantics and no overwrite. |
| `create_post(...)` | Perform the ordered filesystem transaction and roll back only files and directories created by this invocation. |

`ROOT` is derived from `Path(__file__).resolve().parent.parent`, and the content
root is `ROOT / "content"`. It is not derived from the current working
directory. Tests can therefore copy the script into a temporary `tools/`
directory and run it against that temporary repository's `content/`, even when
the subprocess working directory is somewhere else.

### Processing and output

The command validates everything that can be known in advance and serializes
both possible documents in memory before touching the filesystem. It encodes
the serialized documents as UTF-8 before the first filesystem mutation, so an
encoding failure cannot leave a topic or post behind. It then creates the
requested output as R4 and R5 describe. On successful post creation, the
only standard-output write is:

```text
content/<topic>/<slug>.md
```

with a final newline, using `Path.relative_to(ROOT).as_posix()` so the path is
repository-relative rather than absolute. Standard error is empty on success.
There is no additional success message.

Domain and filesystem failures return status 1. Argument syntax failures use
`argparse`'s status 2. Both write a concise message beginning
`new_post.py: error:` to standard error and leave standard output empty. The
command does not print a traceback for an expected failure. In particular:

- an unusable slug asks for a usable `--slug`;
- an unknown topic lists available topics in sorted order and mentions
  `--new-topic`;
- an existing post path is named and the message suggests another `--slug`;
- an existing `--new-topic` directory is named and the message says to omit
  `--new-topic` to use an existing topic.

There is no `--publish`, `--force`, `--description`, or other switch that adds
site copy or changes the draft default. The command never opens an existing
content file for writing.

## R2 Exact front matter and draft defaults

`post_document()` emits UTF-8 text with LF line endings in this exact key
order, followed by a final newline and no body bytes:

```toml
+++
title = "Post title"
date = 2026-12-21
slug = "post-title"
draft = true

[taxonomies]
tags = []

[extra]
evergreen = false
+++
```

The closing `+++` is the last line. There is no blank line after it, so the
Markdown body is the empty string rather than a newline of placeholder text.
There is no body heading, summary, or trailing prose.

`toml_string()` is used for `title` and `slug`. It surrounds the value with
TOML basic-string quotes and escapes quotation marks, backslashes, and control
characters. Non-ASCII characters remain UTF-8 rather than being converted to
ASCII escapes. This preserves titles containing quotes, backslashes, accented
letters, CJK characters, emoji, or characters such as U+007F when parsed by
`tomllib`. The serializer is written in the tool because the standard library
has `tomllib` for reading but no TOML writer.

The date is emitted as an unquoted ISO calendar date, not as `toml_string()`
output. Thus `tomllib` produces `datetime.date`. `draft` and `evergreen` are
lowercase TOML booleans. Tags are an actual empty array in `[taxonomies]`, not
a top-level `tags` key.

The only top-level keys are `title`, `date`, `slug`, `draft`, `taxonomies`, and
`extra`; the only nested keys are `taxonomies.tags` and `extra.evergreen`.
`description`, `updated`, `author`, `categories`, and legacy top-level `tags`
are not emitted. The command has no publishing path: `draft = true` is a
constant, not a value derived from an argument.

## R3 Slug and date behaviour

### Slug resolution

`derive_slug()` scans the title from left to right. Only the 52 ASCII letters
and ten ASCII digits belong to words. ASCII letters are lowercased. Every run
of other characters, including whitespace, punctuation, and non-ASCII letters,
ends the current word and acts as one separator. Empty words are discarded and
the words are joined with one hyphen. There is no transliteration and no
leading or trailing hyphen.

For example, `"  Hello,   WORLD! C++  "` resolves to `hello-world-c`. A title
made entirely of separators resolves to an empty slug and is rejected with an
error asking for `--slug`.

An explicit `--slug` bypasses derivation and is not normalized. Both an
explicit slug and a non-empty derived slug must full-match:

```text
[a-z0-9]+(?:-[a-z0-9]+)*
```

This rejects uppercase letters, underscores, slashes, backslashes, `..`,
leading or trailing hyphens, repeated hyphens, query/fragment characters, and
non-ASCII letters. The resolved slug, rather than the original title or
filename, is written to front matter. The output filename is exactly
`<slug>.md`.

Before creating anything, the command checks that the slug and `.md` suffix
form one filename component within the target filesystem's name-length limit.
A slug that is otherwise valid but too long is refused with the same request
for a usable `--slug`; it is never truncated. The topic and slug checks make
the lexical output path `content/<topic>/<slug>.md`; no user value is
interpolated into a broader path.

### Date resolution

Without `--date`, `resolve_date(None)` returns `date.today()`, Python's local
calendar date, and formats it with `isoformat()`. Its optional `today`
parameter is used only by tests to supply a fixed `datetime.date`; the CLI
exposes no clock override.

With `--date`, the value must full-match `[0-9]{4}-[0-9]{2}-[0-9]{2}` before
being passed to `date.fromisoformat()`. The regular expression prevents
`fromisoformat()` from accepting another representation, and
`fromisoformat()` rejects impossible months and days, including non-leap-day
February 29. The parsed date is formatted back with `isoformat()`.

The date affects only the unquoted front matter value. It is not a filename
prefix and does not affect the slug or output directory.

## R4 Existing topics, topic listing, and `--new-topic`

### Existing topics

`discover_topics()` examines only immediate children of `content/`. A child
is a topic when it is a directory and `child / "_index.md"` is a file. The
root `content/_index.md` is never considered. Results are sorted by name.

For this checkout the discovered names are `code`, `operations`, `reef-tank`,
and `tuba`. `reef-tank` remains a valid topic even though its only post,
`content/reef-tank/seneye-part-1.md`, has `draft = true` and is not shown on
the site. An existing topic is used without `--new-topic`; its `_index.md` is
not rewritten.

The current topic indexes have owner-written metadata and bodies, for example
`description`, `sort_by`, `paginate_by`, and `template` in
`content/code/_index.md`, plus `transparent = true` in
`content/reef-tank/_index.md` and `content/tuba/_index.md`. The tool reads only
their existence and leaves those bytes alone. It does not copy them into a new
topic skeleton.

Without `--new-topic`, a syntactically valid topic name that is not discovered
is refused. The error contains the sorted listing, for example:

```text
available topics: code, operations, reef-tank, tuba
use --new-topic to create a new topic
```

If there are no topics, the listing says `(none)`. Invalid topic syntax is
rejected before a path is constructed; the same safe-segment rule used for
new topic names applies to every topic argument. Existing topic directories
are also checked so a symbolic link cannot redirect the output outside the
repository's `content/` tree.

### New topics

`--new-topic` first validates the topic against:

```text
[a-z0-9]+(?:-[a-z0-9]+)*
```

It then requires the destination directory entry not to exist. An existing
directory is refused whether it is a topic with `_index.md`, such as `code`,
or a stray directory without one. Files and symbolic-link entries at that path
are also collisions, not things to adopt or replace.

The topic title is made by splitting on hyphens, capitalizing each word, and
joining with spaces: `reef-notes` becomes `Reef Notes`. `topic_document()`
emits exactly:

```toml
+++
title = "Reef Notes"
sort_by = "date"
template = "section.html"
+++
```

There is no description, `paginate_by`, `transparent`, `[extra] color`, body,
or blank line after the closing delimiter. Night's `design/README.md`,
"Tokens", already defines the fallback for a topic without `[extra] color`
(`--muted`), so the tool does not invent a colour. `sort_by = "date"` and
`template = "section.html"` match the content model used by the existing
topic indexes.

All topic and post validation, and both document serializations, finish before
`mkdir()` is called. A successful `--new-topic` invocation therefore creates
exactly `content/<topic>/_index.md` and
`content/<topic>/<slug>.md`. A normal invocation creates exactly the post.

## R5 Never overwrite

### Exclusive creation

Validation does not use `exists()` as permission to open a file for writing.
`write_exclusive()` opens the destination with `O_WRONLY | O_CREAT | O_EXCL`
(equivalently, mode `"xb"`) and mode `0o666`, then writes the already serialized
UTF-8 bytes. `O_EXCL` makes creation atomic: if another process creates the
path after validation, the open fails with `FileExistsError` instead of
truncating that file. An existing symbolic link likewise causes a collision.

The implementation must not use `write_text()`, `"w"`, `"a"`, `os.replace()`,
or a temporary file renamed over the destination. It must not create parent
directories for an existing topic. The normal post path and a new topic's
`_index.md` both use this same helper, so both have the same collision
behaviour.

A successful open records that this invocation owns that path. A write error
closes and removes only a file whose exclusive creation succeeded; it does not
touch a file that won the race. Error messages include the destination path.
For a post collision they suggest another `--slug`; for an `_index.md`
collision they suggest a different topic name or using an existing topic
without `--new-topic`.

### Ordered creation and rollback

`create_post()` tracks `created_topic`, `created_index`, and `created_post`
rather than inferring ownership from a later directory listing.

For an existing topic, it creates only the post. For a new topic, it performs
these steps in order:

1. Create the topic directory with a single `mkdir()`, without `parents=True`
   or `exist_ok=True`. Record ownership only after success.
2. Exclusively create and write its `_index.md`, recording ownership after the
   exclusive open succeeds.
3. Exclusively create and write the post, recording ownership after the
   exclusive open succeeds.

If any step fails, cleanup runs in reverse order. It unlinks only the post and
index recorded as created by this invocation, then calls `rmdir()` only on the
topic directory recorded as created. It never recursively deletes a directory
and never removes a pre-existing file. If a foreign file appears and prevents
`rmdir()`, that file is left alone. A failure therefore leaves no post, topic
index, or empty topic directory created by the command, and leaves existing
bytes and metadata untouched.

The writer used by `create_post()` is an internal injectable dependency, with
`write_exclusive` as its production default. `main()` passes its optional
writer through to the create operation. Tests can therefore make the post
write fail deterministically after the index exists, without adding an
environment switch or failure backdoor to the CLI.

## R6 Isolated automated tests

The test module is `tests/test_new_post.py`. It uses `datetime`, `unittest`,
`tempfile`, `pathlib`, `subprocess`, `sys`, and `tomllib`, plus other
standard-library modules only where needed for the temporary test harness. It
does not import the site theme, invoke Zola, read `SITE_OUT` or
`SITE_NEXT_OUT`, or use the network.

Each test gets a new `TemporaryDirectory`. Inside it, the fixture creates:

- `tools/new_post.py`, copied from the real repository tool with
  `Path.read_bytes()` and `Path.write_bytes()`;
- `content/_index.md`, representing the home page rather than a topic;
- `content/code/_index.md`, `content/operations/_index.md`,
  `content/reef-tank/_index.md`, and `content/tuba/_index.md` with small,
  clearly fake metadata;
- a separate working directory from which the subprocess is launched.

The fixture may add a draft under `reef-tank`, a stray directory without
`_index.md`, and sentinel `data/projects.toml`, `data/now.toml`, `config.toml`,
`config.next.toml`, and `scripts/urls.txt` files. It never reads the checkout's
current topics to build its expectations and never writes below the real
`content/`.

A helper runs:

```text
[sys.executable, <temporary>/tools/new_post.py, ...]
```

with the temporary working directory, `capture_output=True`,
`text=True`, and `encoding="utf-8"`. Tests assert `returncode`, `stdout`, and
`stderr` rather than relying on `check=True`. Because `ROOT` comes from the
copied script's location, this also proves the command is independent of the
caller's current directory.

A front matter helper reads the generated file as UTF-8, requires the first
line to be exactly `+++`, finds the next line that is exactly `+++`, passes
the intervening text to `tomllib.loads()`, and returns the parsed object plus
the bytes after the closing delimiter line. It does not compare the whole file
to a golden string. The tests assert the key sets, value types, escaped-title
round trip, date, slug, tags, draft/evergreen booleans, and empty body.

Every test runs in a subprocess started with `sys.executable`, captures
standard output and standard error, and asserts the exit status. The CLI tests
invoke the copied command through the helper above. Most pass the script path
and ordinary CLI arguments directly to it. Two cases need deterministic
dependencies that a normal process cannot inject:

- the default-date case calls `main(argv, today=date(2024, 2, 29))`;
- the rollback case calls `main(argv, writer=fail_after_index)`, where the
  temporary writer delegates `_index.md` to `write_exclusive()` and raises for
  the post.

For these two cases, the helper writes a small standard-library-only harness
into the temporary `tools/` directory and runs that harness with
`sys.executable`. The harness imports the copied `new_post.py`, calls its real
`main()` with the injected dependency, and exits with the returned status. It
uses the same parser, serializers, output handling, and create/rollback path
as the console command. There is no test-only environment variable, clock
patch, or production failure switch.

The exclusive-writer test also runs in a subprocess: its harness calls
`write_exclusive()` twice for one path and reports whether the second call
raised `FileExistsError` without changing the first file. No test uses today's
actual date as an expected value, patches the system clock, or mutates global
state shared with another test. Temporary directories are removed by their
context managers.

`scripts/check.sh` already discovers `tests/test_*.py`, so the tests join the
existing `python3 -m unittest discover -s tests` run without a script change.

## R7 README Writing guide

### Placement and structure

Add `## Writing` immediately after the existing `## Local development (without
Docker)` section and before `## Build and run with Docker`. The existing
sections, including their current text, stay as they are. The new section uses
these subsections:

- `### Create a draft`
- `### Front matter`
- `### Preview drafts`
- `### Publish`
- `### Topics, data, and published URLs`
- `### Authoring rules`

The guide is procedural and repository-specific. It does not reproduce Night's
visual rules or tell the author to edit theme files.

### Create a draft

Show the complete usage line and at least one existing-topic invocation and
one new-topic invocation, with the exact commands from R1. Explain that the
title comes first and the topic second, that success prints the new
repository-relative path, and that the new post is a draft.

Document the defaults and refusals next to the relevant flag:

- without `--slug`, derive the ASCII-word slug described in R3;
- an explicit `--slug` must already match
  `[a-z0-9]+(?:-[a-z0-9]+)*`; it is not cleaned up automatically;
- without `--date`, use the local calendar date; `--date` must be a real
  `YYYY-MM-DD` date and affects front matter only;
- an existing topic needs its `_index.md`; an unknown topic lists the sorted
  available topics and points to `--new-topic`;
- `--new-topic` creates the directory, the minimal `_index.md`, and the post,
  but refuses any already-existing directory;
- invalid arguments, dates, topic names, slugs, and collisions return non-zero,
  write to standard error, and leave no partial output;
- an existing post is never replaced; choose another slug.

The guide also states that the command writes only the post and, for a new
topic, its `_index.md`. It does not update navigation, templates, data,
configuration, or the URL list.

### Front matter

Show the exact generated skeleton from R2 and explain every field:

- `title` is the supplied title;
- `date` is an unquoted TOML date;
- `slug` supplies the post URL together with the topic folder and must remain
  stable after publication;
- `draft = true` is the generated default;
- tags are added as strings in `[taxonomies] tags`, not as a legacy top-level
  `tags` key;
- `[extra] evergreen = false` is the generated default;
- `description` and `updated` are optional and are deliberately absent until
  the owner adds them by hand. `description` is a one-line string and `updated`
  is a TOML date.

The guide tells authors not to migrate old posts just to match the skeleton.
Name the real legacy examples: `content/operations/add-wpa_supplicant-to-systemd.md`
uses a quoted date and capitalized legacy keys, while
`content/operations/varnish-and-pelican.md` has top-level `tags` and
`description`. Existing files keep their front matter and bodies. Also note
that `content/tuba/tuba_trainer.md` has filename `tuba_trainer.md` but slug
`tuba-trainer`; preserving both is why existing posts are not renamed to the
new default filename pattern.

### Preview drafts

The guide uses `scripts/zola.sh`, the pinned Zola 0.21.0 wrapper, never a bare
`zola` command. For the current checkout, where `config.next.toml` is absent,
the exact commands are:

```bash
bash scripts/zola.sh serve
bash scripts/zola.sh serve --drafts
```

The first is ordinary local preview; the second includes drafts. Explain that
a normal build and deployment leave `draft = true` posts out, and
`serve --drafts` is only a preview.

The same subsection gives the next-site forms behind an explicit "when
`config.next.toml` exists" condition:

```bash
bash scripts/zola.sh --config config.next.toml serve
bash scripts/zola.sh --config config.next.toml serve --drafts
```

The second command is the documented Night draft preview required by R7.4.
The condition prevents the reader from trying a config that this checkout does
not currently contain.

### Publish

Publishing is a deliberate content edit, not a command flag:

1. change `draft = true` to `draft = false`;
2. run:

   ```bash
   bash scripts/check.sh
   ```

3. merge the reviewed change to `main` through the repository's normal
   process. The existing deployment workflow publishes on a push to `main`.

The section must not give a `git push` command or tell an agent to push, open
a pull request, or bypass review. It must not suggest that a normal build
contains the draft.

### Topics, data, and published URLs

Explain the content model in terms of real paths:

- one post is one Markdown file in `content/<topic>/`;
- a topic is a folder with `_index.md`; `content/_index.md` is the home page;
- the current topics are `code`, `operations`, `reef-tank`, and `tuba`, and
  `reef-tank` is valid even while it has no published post;
- ordinary authoring needs no template, style, theme, or data edit;
- a new topic has only the generated minimal `_index.md`; its title is the
  mechanical hyphen-to-words title from R4, and no description, colour, or body
  is invented by the tool;
- existing post filenames and slugs stay unchanged.

Document the two data files as owner-written inputs to templates, not inputs
to `tools/new_post.py`:

- `data/projects.toml` drives the home page Projects section. Its
  `[[project]]` entries require `name` and `url`; `description` and `language`
  are optional, and a missing description is omitted rather than filled in.
- `data/now.toml` supplies the Now note. Empty `text` hides the block; the
  current empty `text` is therefore intentional. `updated` does not make the
  block appear without text.

The command neither reads nor updates either file.

Finally, explain that `scripts/urls.txt` records published paths and is checked
by `scripts/check.sh` against every build. The create command does not edit it;
the owner records a newly published path through the owner-only process. Once
a post is published, its topic folder and slug must not be changed or reused
for different content. Point to the Night post edit link in
`design/README.md`, "Post — see `post.html`", for the template's use of the
content path; do not copy visual details into the README.

### Authoring rules and evergreen posts

State the constraints that affect authors:

- no third-party requests, CDN assets, web-font services, analytics, or embeds;
- assets are self-hosted in the repository;
- no build step other than Zola, and no Node, bundler, or package manager;
- Python authoring tools and tests use the standard library only;
- no invented bio, summary, project description, date, or post body;
- existing published URLs are protected by `scripts/urls.txt`.

Explain evergreen in terms of `design/README.md`, "Post — see `post.html`",
item 4. Night's archive note appears on an ordinary post older than
`config.extra.archive_after_years`, with a default of five years when that key
is absent. Setting `[extra] evergreen = true` suppresses that note for a post
whose details remain current. The generated `false` means the normal archive
rule applies. `config.toml` currently has no `archive_after_years` key, so the
guide documents the five-year default rather than adding configuration.

## R8 Preserve the existing site

The implementation has exactly three writable paths:

| Path | Change |
| --- | --- |
| `tools/new_post.py` | New standard-library authoring command. |
| `tests/test_new_post.py` | New isolated tests for that command. |
| `README.md` | New `## Writing` section only. |

Everything else stays unchanged. In particular, no real file under `content/`
is created, rewritten, renamed, or reformatted; `content/_index.md` and all
topic indexes stay byte-for-byte intact. No file under `data/`, `templates/`,
`themes/`, or `static/` changes. `config.toml`, `config.next.toml` when it
later exists, `.gitmodules`, `scripts/urls.txt`, and `scripts/check.sh` stay
unchanged. There is no cut-over, live-theme edit, feed change, tag change, or
new published output in this spec.

The tool's writes happen only when an author later runs it. Test writes happen
below temporary directories and disappear with them. No generated example is
committed as content. Consequently the existing live build still uses
`theme = "terminus"`, and a next build, when `config.next.toml` exists, uses
the same untouched content and data as before. Their rendered HTML is
unchanged apart from build metadata unrelated to content.

The implementation does not add design tokens or CSS, and it adds no Tera
template, block, or macro. The only template selection it writes is
`template = "section.html"` in a generated topic index; existing Zola and
Night templates render content after an author later creates it. The only
design references are documentation of existing Night behaviour: topic
fallback in "Tokens", and the archive note in "Post — see `post.html`", item
4. No visual specification is copied into the tool or README.

`bash scripts/check.sh` remains the single verification entry point. It must
pass after each implementation task: the live `config.toml` build, internal
link check, `scripts/urls.txt` check, and unit-test discovery now; both build
variants as well whenever `config.next.toml` exists. No test depends on build
output or needs a new environment variable from that script.

## Tests

All tests are in `tests/test_new_post.py`, in `NewPostCommandTests` unless the
name below says otherwise. The helper methods are `make_repository()`,
`run_new_post()`, `run_tool_harness()`, `read_front_matter()`, and
`snapshot_files()`. Test order is irrelevant and every test owns its temporary
repository.

| Test | Requirements | Observable check |
| --- | --- | --- |
| `test_success_writes_one_post_and_prints_relative_path` | R1.1, R1.2, R1.4 | Exit 0; stdout is exactly `content/code/hello-world.md\n`; stderr is empty; only that post is added and the existing topic index is unchanged. The subprocess runs outside the temporary repository root to prove `ROOT` comes from the script. |
| `test_post_front_matter_exact_keys_types_and_empty_body` | R1.3, R2.1, R2.3, R2.4, R2.5 | `tomllib` sees exactly the six top-level keys and two nested tables; `date` is `datetime.date`, `draft` is `True`, tags are `[]`, evergreen is `False`, and the body is `""`. |
| `test_title_escaping_round_trips_through_tomllib` | R2.2 | A title containing quotes, backslashes, a control character, and non-ASCII text parses back to the exact argument; the file is valid UTF-8. |
| `test_derived_slug_uses_ascii_words` | R3.1 | Repeated punctuation and whitespace produce one hyphen, ASCII letters are lowercased, and non-ASCII characters act only as separators. Filename and front matter use the same slug. |
| `test_explicit_slug_is_not_rewritten` | R3.2 | An already-valid explicit slug appears unchanged in both the filename and parsed front matter even when the title would derive another slug. |
| `test_empty_or_invalid_slug_fails_without_output` | R3.2, R3.3 | A punctuation-only title without `--slug` and explicit values including uppercase, underscores, repeated hyphens, `../escape`, and a slash all exit non-zero, mention `--slug` on stderr, and leave the content tree unchanged. |
| `test_default_date_uses_injected_local_day` | R3.4, R6.2, R6.3 | A subprocess harness calls `main(argv, today=date(2024, 2, 29))`; the parsed front matter has that exact date and the command exits 0. No real clock or test-only CLI environment variable is used. |
| `test_omitted_date_is_an_unquoted_toml_date` | R3.4, R6.4 | A subprocess run without `--date` produces a value of type `datetime.date`, proving the CLI uses the resolver and emits a TOML date rather than a string; no expected value is tied to the checkout date. |
| `test_explicit_date_controls_front_matter_only` | R3.4, R3.5 | `--date 2024-02-29` parses to that exact date while the filename remains `<slug>.md` with no date prefix. |
| `test_invalid_dates_fail_without_output` | R3.4, R6.3 | Impossible dates and formats including `2023-02-29`, `2024-13-01`, `2024-1-01`, `20240101`, and a datetime string exit non-zero and create no file or topic. Each case gets fresh fixture state. |
| `test_unknown_topic_lists_sorted_topics_and_hint` | R4.1, R4.2 | The fixture's topics appear once in `code, operations, reef-tank, tuba` order; root `Home`, files, and a directory without `_index.md` are absent; stderr points to `--new-topic`; nothing is created. |
| `test_new_topic_writes_exact_index_and_post` | R4.3, R4.4 | `--new-topic` creates exactly the post and `_index.md`; the index parses to exactly `title`, `sort_by = "date"`, and `template = "section.html"`, with a mechanically capitalized title and empty body. |
| `test_new_topic_refuses_existing_directory` | R4.5, R5.2 | An existing topic and a separate stray directory without `_index.md` are each refused with `--new-topic`; file bytes and metadata stay unchanged and no post is added. |
| `test_index_collision_preserves_existing_file` | R4.5, R5.2 | A stray topic directory containing an `_index.md` with sentinel bytes is refused with `--new-topic`; the index keeps its bytes, mode, and timestamps, and no post appears beside it. |
| `test_post_collision_preserves_existing_file` | R5.1, R5.3 | A pre-existing post keeps its bytes, mode, and timestamps; stderr names it and suggests `--slug`; stdout is empty and no other file appears. |
| `test_exclusive_writer_refuses_second_create` | R5.3 | A subprocess harness calls the production writer twice for one path. The first call succeeds, the second raises `FileExistsError`, and the first file's bytes are not truncated or replaced. |
| `test_post_failure_rolls_back_new_topic` | R4.6, R6.3 | A subprocess harness calls `main()` with a writer that succeeds for `_index.md` and fails for the post. The command exits 1, reports the error on stderr, leaves neither the new topic directory nor its index, and never removes a sentinel pre-existing file. |
| `test_missing_or_invalid_arguments_fail_on_stderr` | R1.5 | Missing positionals and an unknown option exit non-zero, put usage/error text on stderr, leave stdout empty, and create nothing. |
| `test_success_does_not_modify_data_configuration_or_url_files` | R1.4, R8.2 | Sentinel project, Now, live-config, next-config, and URL files have identical bytes after both an existing-topic run and a successful `--new-topic` run. |

The Task Runner runs the full `bash scripts/check.sh` after implementation
steps. During implementation, targeted validation is `python3 -m unittest
tests.test_new_post -q`; the test module itself needs no Zola build.