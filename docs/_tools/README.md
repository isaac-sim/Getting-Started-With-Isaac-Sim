# docs/_tools

`make check` (run from `docs/`, e.g. `uv run --frozen make check`) does a clean HTML build into `_build/check`, then runs two gates and prints every failure before exiting non-zero:

- **Warnings:** normalized Sphinx warnings (docs-relative paths, no line numbers, sorted) are diffed against `warnings-baseline.txt`. Any new warning fails and is printed. The baseline is empty: the build is warning-free.
- **Rendered pages:** `audit_html.py` scans the built HTML for pipe tables shown as paragraphs, raw MyST or markdown syntax, empty or nested code wrappers, ragged tables, and missing local images, videos and links.

After a deliberate change in warnings, run `make check-baseline` and commit the updated `warnings-baseline.txt`. A clean run takes about as long as `make html`.

