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

- [ ] `uv run ruff format && uv run ruff check && uv run mypy && uv run pytest -q`
- [ ] `uv.lock` committed, if `pyproject.toml` changed

<!-- ─────────────  ARTWORK ONLY - delete this section otherwise  ───────────── -->

## Artwork

- [ ] Many birds? - split a bigger batch into several PRs
- [ ] Cut from a real plate and retouched with conventional tools ([Artwork](../CONTRIBUTING.md#artwork)); any repair or generative fill is described below
- [ ] Licensing is public domain or compatible with the style folder's own terms
- [ ] Added with `tools/add_bird.py`, halo per [Adding artwork](../docs/adding-artwork.md)
- [ ] Shipped as WebP - `add_bird.py` writes it, whatever you hand it
- [ ] `manifest.json` entry per file, with its `pose` and a link to the exact scan; `ATTRIBUTION.md` covers the book and the scan
- [ ] `geometry.json` entry per file, boxing the main bird alone - not the perch, the ground or a second bird

Plate(s) it came from:

<!-- A preview of each bird on the page is nice to have. A bot also comments a web and dithered panel collage of the birds you added or recut on the PR. -->
