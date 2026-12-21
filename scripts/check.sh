#!/usr/bin/env bash
# One entry point for "is this change OK?": the Crew Task Runner runs it after
# every agent step (taskrunner.test_command), and CI runs the same script.
# Owner-only: agents must not edit it.
#
# What it checks:
#   1. the live site builds (config.toml) and its internal links resolve;
#   2. while config.next.toml exists, the next site builds too (the redesign is
#      built beside the live site until the cut-over, see CLAUDE.md);
#   3. every published URL in scripts/urls.txt still exists in each build;
#   4. the tests in tests/ pass (python3 -m unittest).
# Builds land in .cache/site and .cache/site-next; tests read those paths from
# SITE_OUT and SITE_NEXT_OUT.
set -euo pipefail
cd "$(dirname "$0")/.."

step() { echo; echo "==> $*"; }

if [ -s .gitmodules ] && git rev-parse --git-dir >/dev/null 2>&1; then
  step "git submodules"
  git submodule update --init --recursive
fi

export SITE_OUT="$PWD/.cache/site"
export SITE_NEXT_OUT=""
mkdir -p .cache

step "zola build (config.toml, the live site)"
bash scripts/zola.sh build --output-dir "$SITE_OUT" --force

step "zola check (internal links; external links are not checked)"
bash scripts/zola.sh check --skip-external-links

if [ -f config.next.toml ]; then
  export SITE_NEXT_OUT="$PWD/.cache/site-next"
  step "zola build (config.next.toml, the next site)"
  bash scripts/zola.sh --config config.next.toml build --output-dir "$SITE_NEXT_OUT" --force
  step "zola check (config.next.toml)"
  bash scripts/zola.sh --config config.next.toml check --skip-external-links
fi

step "published URLs still exist (scripts/urls.txt)"
python3 scripts/check_urls.py "$SITE_OUT" ${SITE_NEXT_OUT:+"$SITE_NEXT_OUT"}

if compgen -G "tests/test_*.py" >/dev/null; then
  step "tests (python3 -m unittest)"
  python3 -m unittest discover -s tests -q
fi

echo
echo "All checks passed."
