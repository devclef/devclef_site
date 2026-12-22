# DevClef — Zola static site

This repository contains a minimal [Zola](https://www.getzola.org/) site with a multi-stage Dockerfile that builds the site and serves it via Nginx.

## Prerequisites
- Docker 20.10+

## Local development (without Docker)
If you have Zola installed locally:

```
zola serve
```

Then open http://127.0.0.1:1111

## Writing

### Create a draft

Create one Markdown file in a topic with:

```text
python3 tools/new_post.py "Post title" TOPIC [--slug SLUG] [--date YYYY-MM-DD] [--new-topic]
```

The title comes first and the topic second. For example, to add a post to the
existing `code` topic:

```text
python3 tools/new_post.py "Post title" code
```

On success, the only standard output is the new repository-relative path,
followed by a newline:

```text
content/code/post-title.md
```

The new post always has `draft = true`. The command writes only that post. It
does not change navigation, templates, data, configuration, or the published
URL list.

By default, the slug is derived from the title: ASCII letters and digits are
lowercased into words, every run of other characters becomes one separator,
and the words are joined with single hyphens. There is no leading or trailing
hyphen. For example, `"  Hello,   WORLD! C++  "` becomes
`hello-world-c`.

Use `--slug` to choose another slug. An explicit slug is not cleaned up or
normalized; it must already match
`[a-z0-9]+(?:-[a-z0-9]+)*`, so uppercase letters, underscores, repeated
hyphens, and non-ASCII letters are refused:

```text
python3 tools/new_post.py "Post title" code --slug chosen-slug --date 2026-12-21
```

The resolved slug is used both for the filename and for the `slug` front matter
value. An existing post is never replaced; if its path already exists, the
command refuses and asks for another slug.

Without `--date`, the front matter uses the command's local calendar date.
`--date` must be a real calendar date in exactly `YYYY-MM-DD` form; an
impossible or differently formatted date is refused. It changes front matter
only: it does not add a date to the filename, change the slug, or change the
output directory.

An existing topic is an immediate directory below `content/` that contains an
`_index.md`; the root `content/_index.md` is the home page, not a topic. The
current topics are `code`, `operations`, `reef-tank`, and `tuba`. An unknown
topic is refused with the available topics listed in sorted order, followed by
a pointer to `--new-topic`. An existing topic's `_index.md` is left unchanged.

To create a topic and its first post together, use `--new-topic`:

```text
python3 tools/new_post.py "Post title" reef-notes --new-topic
```

This creates exactly `content/reef-notes/_index.md` and
`content/reef-notes/post-title.md`, and prints the post path. The topic name
must match `[a-z0-9]+(?:-[a-z0-9]+)*`. `--new-topic` refuses a destination
that already exists, whether it is a topic directory, a stray directory, a
file, or a symbolic link. Use an existing topic without the flag instead.

Invalid arguments, topic names, slugs, dates, and output collisions exit
non-zero, write a message to standard error, and leave standard output empty.
A failed invocation leaves no post, topic directory, or topic index behind.
If a new topic's post cannot be created after its index, the command removes
only what that invocation created; existing files and directories are never
replaced or recursively deleted.

### Front matter

A generated post has this exact TOML front matter, with an empty Markdown body
after the closing `+++`:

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

There is no blank line or placeholder body after the closing delimiter. Write
the post body below the front matter when editing the file.

- `title` is exactly the supplied title, TOML-escaped where necessary.
- `date` is an unquoted TOML calendar date, not a string.
- `slug` supplies the post URL together with its topic folder. Keep it stable
  after publication.
- `draft = true` is the generated default. The create command has no publish
  flag.
- `tags` is an array of strings under `[taxonomies]`, for example
  `tags = ["python", "zola"]`. Do not add a legacy top-level `tags` key.
- `[extra] evergreen = false` is the generated default.

`description` and `updated` are optional and are deliberately absent from the
skeleton. Add them by hand when wanted: `description` is a one-line string and
`updated` is an unquoted TOML date. For example:

```toml
description = "A one-line summary"
updated = 2026-12-21
```

A new topic's generated `_index.md` has this exact front matter and an empty
body:

```toml
+++
title = "Reef Notes"
sort_by = "date"
template = "section.html"
+++
```

Its title is derived mechanically from the topic name by splitting on hyphens,
capitalizing each word, and joining the words with spaces. No description,
colour, or body is invented.

Do not migrate existing posts just to match these skeletons, and do not rename
their files. In particular:

- `content/operations/add-wpa_supplicant-to-systemd.md` has a quoted date and
  capitalized legacy `Author`, `Category`, `Tags`, and `Slug` keys.
- `content/operations/varnish-and-pelican.md` has top-level `tags` and
  `description`.
- `content/tuba/tuba_trainer.md` keeps the filename `tuba_trainer.md` and the
  slug `tuba-trainer`; an existing filename need not match the new default
  `<slug>.md` pattern.

These files keep their existing front matter and bodies.

### Preview drafts

Use the pinned Zola 0.21.0 wrapper for local previews; do not call a bare
`zola` command:

```bash
bash scripts/zola.sh serve
bash scripts/zola.sh serve --drafts
```

The first command is the ordinary local preview. The second includes
`draft = true` posts and is only a preview. Normal builds and deployment omit
drafts.

When `config.next.toml` exists, use these two next-site forms for the ordinary
and draft previews respectively:

```bash
bash scripts/zola.sh --config config.next.toml serve
bash scripts/zola.sh --config config.next.toml serve --drafts
```

Both `--config config.next.toml` commands are conditional on that file being
present; a normal build with either configuration still leaves drafts out.

## Build and run with Docker
Build the image:

```
docker build -t devclef-site:latest .
```

Run the container:

```
docker run --rm -p 8080:80 devclef-site:latest
```

Open http://localhost:8080

## Configuration
Edit `config.toml` and set a proper `base_url` for production, e.g.

```
base_url = "https://devclef.example.com"
```

## Project structure
- `content/` — your Markdown content
- `templates/` — site templates (Tera)
- `static/` — static assets (served as-is)
- `config.toml` — Zola configuration
- `Dockerfile` — build-and-serve container image
- `.dockerignore` — ignores for Docker context

## Reference
- Zola Docker image docs: https://www.getzola.org/documentation/deployment/docker-image/

## CI: Build and publish Docker image (GitHub Actions)
This repo includes a GitHub Actions workflow that builds and publishes a Docker image on pushes to `main`/`master` and when pushing tags like `v1.2.3`.

Workflow: `.github/workflows/docker-publish.yml`

It publishes to GitHub Container Registry (GHCR) by default using the repository path:

```
ghcr.io/<owner>/<repo>:<tag>
```

Enabling pushes to GHCR:
- Nothing to configure: Actions uses `${{ secrets.GITHUB_TOKEN }}` with `packages: write` permissions.

Optional: Also publish to Docker Hub
- Add repository secrets:
  - `DOCKERHUB_USERNAME`
  - `DOCKERHUB_TOKEN` (Docker Hub access token)
- The workflow will then push tags to:
  - `docker.io/<DOCKERHUB_USERNAME>/<repo>:<tag>`

Tags generated automatically (via docker/metadata-action):
- `latest` on the default branch
- Branch name on branch builds
- `vX.Y.Z` (and semver variants) on tagged builds
- Image digest `sha-<shortsha>`

Example pull/run (GHCR):

```
docker pull ghcr.io/<owner>/<repo>:latest
docker run --rm -p 8080:80 ghcr.io/<owner>/<repo>:latest
```

## Agent loop (oompah)
This repository is worked through [oompah](https://github.com/devclef/oompah); its routing lives in `devclef/agentic-config`.

- `CLAUDE.md` is the project guide every agent reads first. `design/` holds the design being built.
- `.github/agents.json` says which paths each role may change. After changing it or a prompt under `.kiro/agents/prompts/`, regenerate the agent files with oompah's `python3 tools/project.py agents <this repo>`.
- `scripts/check.sh` is the one check, for the Task Runner and for CI (`CI OK`). `scripts/zola.sh` runs the pinned Zola and downloads it when it is not installed.
- A feature request is an issue labelled `agent:spec-author` and `status:ready`. The spec lands under `.kiro/specs/`, and `.github/workflows/spec-sync.yml` opens one ticket per task.
