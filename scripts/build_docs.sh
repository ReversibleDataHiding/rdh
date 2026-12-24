#!/bin/sh
# Run from the repository root in CI or Cloudflare Pages.
set -eu
python -m pip install ".[docs]"
python -m mkdocs build --strict
test -s site/demo/rdh.whl
