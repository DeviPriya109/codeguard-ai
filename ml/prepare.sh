#!/usr/bin/env bash
# Downloads the history of 12 Python projects and checks out two versions of each.
# Needs git and about 1 GB of disk. No code from these projects is run.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data/history data/source

for repository in pallets/flask pallets/werkzeug pallets/jinja psf/requests scrapy/scrapy celery/celery \
    pytest-dev/pytest sphinx-doc/sphinx aio-libs/aiohttp tornadoweb/tornado sqlalchemy/sqlalchemy mitmproxy/mitmproxy; do
  name="${repository#*/}"
  # blob:none leaves out old file contents, which are not needed.
  [ -d "data/history/$name" ] || git clone --quiet --filter=blob:none --no-checkout "https://github.com/$repository" "data/history/$name"
  for date in 2022-07-01 2024-07-01; do
    target="$PWD/data/source/$name@$date"
    commit="$(git -C "data/history/$name" rev-list -1 --before="$date" HEAD)"
    [ -d "$target" ] || git -C "data/history/$name" worktree add --quiet --force --detach "$target" "$commit"
  done
done
