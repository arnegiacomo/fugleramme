<!--
The title is the commit message - PRs are squashed. Conventional commits, with
the issue number if there is one:

  chore(assets): add Sturnus unicolor     <- artwork is chore, never fix
  feat: #23 add a mic-less display mode
  fix: #44 keep long names from clipping the label
  docs: fix the passepartout measurements
-->

## What this changes



<!-- A few lines is enough. Add before and after pictures if the page looks different.
If it touches the panel, the buttons or the install scripts, say which Pi and panel
you ran it on - I can only test the hardware I have. -->

## Checks

- [ ] `uv run ruff format && uv run ruff check && uv run mypy && uv run pytest -q` (only artwork? You can leave these to CI)
- [ ] `uv.lock` committed, if `pyproject.toml` changed

<!-- ─────────────  ARTWORK ONLY - delete this section otherwise  ───────────── -->

## Artwork

- [ ] Cut from a real plate, and any repair is described below ([guidelines](../CONTRIBUTING.md#artwork))
- [ ] Public domain, or a licence that fits the style
- [ ] Looked at every bird, next to the original scan

Plate(s) it came from:

<!-- Mention it if you're unsure about the species or have adjusted the colours. A preview of each bird on the page is nice to have. A bot also comments a web and dithered panel collage of the birds you added or recut on the PR. -->
