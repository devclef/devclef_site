# Tasks: 01 Writing a post

## Rules for every task

- Work within the ticket's Scope and the `dev` paths in `.github/agents.json`.
  Change nothing else.
- Build beside the live site. Do not change `config.toml`,
  `config.next.toml`, `.gitmodules`, `themes/terminus`, or what the live build
  publishes. This spec is not the cut-over.
- Keep every existing published URL stable. Do not edit `scripts/urls.txt`,
  rename an existing post or topic, or change existing content or data.
- Make no third-party requests. Add no CDN, web-font service, analytics,
  embed, JavaScript, Node, bundler, package manager, or build step other than
  Zola.
- Use only the Python standard library for `tools/new_post.py` and its tests.
- Never invent site content. The command writes an empty post body and only
  the mechanical topic metadata specified in the design; examples and test
  fixtures use clearly fake temporary data.
- Create and modify files only through the command's exclusive-create path.
  Never truncate, replace, or overwrite an existing post, topic index, or
  directory.
- Give every test its own temporary repository and clean it up. Tests must
  pass in any order, on repeated runs, and without Zola, network access, or
  the checkout's real `content/`.
- Leave `bash scripts/check.sh` passing after the task. Run only targeted
  checks while working; the Task Runner runs the full check.

- [x] 1. Create the draft post command and its core tests
  - Agent: `dev` · Depends on: none
  - Scope: `tools/new_post.py`, `tests/test_new_post.py`. Because `tests/` has
    no shared helper yet, this task creates the test module's own temporary
    repository, subprocess, front-matter, and file-snapshot helpers.
  - Design: read `design.md` sections "R1 Create a post with
    `tools/new_post.py`", "R2 Exact front matter and draft defaults", "R3
    Slug and date behaviour", "R6 Isolated automated tests", "R8 Preserve
    the existing site", and "Tests". Build the one-file post content model
    from `design/README.md` "Post — see `post.html`"; add no rendered markup,
    styles, or visual behaviour.
  - Acceptance:
    - `python3 tools/new_post.py "Post title" code` creates only
      `content/code/post-title.md` in a temporary fixture repository, prints
      that repository-relative path with one trailing newline, exits 0, and
      leaves standard error empty.
    - The generated UTF-8 file has an empty body after the closing `+++`;
      `tomllib` sees exactly `title`, `date`, `slug`, `draft`,
      `[taxonomies] tags = []`, and `[extra] evergreen = false`, with the
      argument title round-tripped, an unquoted `datetime.date`, and
      `draft = true`.
    - Derived and explicit slugs and default and explicit dates follow the
      design; invalid dates and empty or malformed slugs fail on standard
      error with non-zero status and no output.
    - `test_success_writes_one_post_and_prints_relative_path`,
      `test_post_front_matter_exact_keys_types_and_empty_body`,
      `test_title_escaping_round_trips_through_tomllib`,
      `test_derived_slug_uses_ascii_words`,
      `test_explicit_slug_is_not_rewritten`,
      `test_empty_or_invalid_slug_fails_without_output`,
      `test_default_date_uses_injected_local_day`,
      `test_omitted_date_is_an_unquoted_toml_date`,
      `test_explicit_date_controls_front_matter_only`,
      `test_invalid_dates_fail_without_output`, and
      `test_missing_or_invalid_arguments_fail_on_stderr` pass. The default-date
      test injects `main(today=...)` in its subprocess harness rather than
      reading or patching the real clock.
    - The tests copy the real tool into isolated temporary fixtures, invoke
      it through `sys.executable`, run from a different working directory,
      and never write below the real `content/`. No real content, data,
      configuration, template, theme, URL-list, or build-output change is
      needed for this task to pass `bash scripts/check.sh`.
  - _Requirements: R1.1, R1.2, R1.3, R1.4, R1.5, R1.6, R2.1, R2.2, R2.3, R2.4, R2.5, R3.1, R3.2, R3.3, R3.4, R3.5, R6.1, R6.2, R6.3, R6.4, R6.5, R8.1, R8.2, R8.3, R8.4, R8.5_

- [ ] 2. Add topic creation and refusal safety
  - Agent: `dev` · Depends on: 1
  - Scope: `tools/new_post.py`, `tests/test_new_post.py`, reusing the helpers
    created in task 1 without adding another test module.
  - Design: read `design.md` sections "R4 Existing topics, topic listing, and
    `--new-topic`", "R5 Never overwrite", "R6 Isolated automated tests", "R8
    Preserve the existing site", and "Tests". For a generated topic with no
    colour, use the fallback already defined by `design/README.md` "Tokens";
    do not invent a colour or copy topic presentation into the tool.
  - Acceptance:
    - A topic is discovered only as an immediate `content/` child directory
      containing `_index.md`; unknown-topic failure lists `code`,
      `operations`, `reef-tank`, and `tuba` in sorted order for the test
      fixture and points to `--new-topic`, with no root home-page entry.
    - `--new-topic` creates exactly the validated topic's `_index.md` and the
      requested post. Parsed index front matter has exactly mechanical
      `title`, `sort_by = "date"`, and `template = "section.html"`; its body
      is empty and its title has no invented description or colour.
    - Existing directories, existing posts, and colliding index files are
      refused without changing bytes, mode, or timestamps. The post and index
      use exclusive create (`O_EXCL` or mode `xb`), not a check followed by a
      truncating write.
    - If post creation fails after a new topic's index is written, only files
      and the directory created by that invocation are removed. Pre-existing
      files and directories survive; no recursive deletion is used.
    - `test_unknown_topic_lists_sorted_topics_and_hint`,
      `test_new_topic_writes_exact_index_and_post`,
      `test_new_topic_refuses_existing_directory`,
      `test_index_collision_preserves_existing_file`,
      `test_post_collision_preserves_existing_file`,
      `test_exclusive_writer_refuses_second_create`,
      `test_post_failure_rolls_back_new_topic`, and
      `test_success_does_not_modify_data_configuration_or_url_files` pass.
      Rollback injects its failing writer through `main(writer=...)` in a
      subprocess harness, not through an environment switch.
    - Each success case proves no existing topic index is rewritten and all
      sentinel data/configuration/URL files remain unchanged. The targeted
      `python3 -m unittest tests.test_new_post -q` suite and the Task Runner's
      `bash scripts/check.sh` pass without an owner-only path change.
  - _Requirements: R4.1, R4.2, R4.3, R4.4, R4.5, R4.6, R5.1, R5.2, R5.3, R6.1, R6.2, R6.3, R6.5, R8.1, R8.2, R8.3, R8.4, R8.5_

- [ ] 3. Document the writing workflow in README
  - Agent: `dev` · Depends on: 2
  - Scope: `README.md` only. Insert one `## Writing` section between the
    existing `## Local development (without Docker)` and `## Build and run
    with Docker` sections; leave unrelated README text unchanged.
  - Design: read `design.md` sections "R7 README Writing guide", "R8
    Preserve the existing site", and "Tests", plus "R1 Create a post with
    `tools/new_post.py`", "R2 Exact front matter and draft defaults", "R3
    Slug and date behaviour", "R4 Existing topics, topic listing, and
    `--new-topic`", and "R5 Never overwrite" for the documented command
    behaviour. Document the existing archive-note
    rule from `design/README.md` "Post — see `post.html`", item 4, without
    copying its colours, type, layout, or other visual rules.
  - Acceptance:
    - A reviewer finds `### Create a draft`, `### Front matter`, `###
      Preview drafts`, `### Publish`, `### Topics, data, and published URLs`,
      and `### Authoring rules` under `## Writing`, with the exact create
      command, placeholders, flag defaults, sorted-topic refusal, new-topic
      refusal, collision behaviour, and failure-without-partial-output rules.
    - The guide shows the exact generated post and topic front matter, an
      empty Markdown body, the publishing edit from `draft = true` to
      `draft = false`, and the stable one-post-per-file model. It names the
      real legacy files `content/operations/add-wpa_supplicant-to-systemd.md`,
      `content/operations/varnish-and-pelican.md`, and
      `content/tuba/tuba_trainer.md` and forbids migrating or renaming them
      merely to match the skeleton.
    - Both ordinary and draft previews use `bash scripts/zola.sh`; the
      required `--config config.next.toml` forms are explicitly conditional
      because that file is absent in this checkout. The publish steps run
      `bash scripts/check.sh` and describe merging through review, with no
      agent `git push`, no direct-PR instruction, and no claim that normal
      builds include drafts.
    - The guide explains owner-written `data/projects.toml` and
      `data/now.toml`, omitted project descriptions, empty Now `text`, the
      command's lack of reads or writes to those files,
      `scripts/urls.txt`, permanent post URLs, the five-year default archive
      threshold, `[extra] evergreen = true`, and all authoring constraints.
    - A reviewer can trace every documented command, front matter key, path,
      and default to R1 through R7 or a real repository file; no bio, post
      body, summary, project description, date, or visual rule is made up.
      `python3 -m unittest tests.test_new_post -q` still passes, no tests
      need to change for prose, and the Task Runner's `bash
      scripts/check.sh` passes with no content or other non-README change.
  - _Requirements: R7.1, R7.2, R7.3, R7.4, R7.5, R7.6, R7.7, R7.8, R8.1, R8.2, R8.3, R8.4, R8.5_
