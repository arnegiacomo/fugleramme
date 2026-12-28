# custom artwork

Your own artwork style. Put it in the data folder and pick it on the admin page, see [Other artwork styles](https://arnegiacomo.dev/fugleramme/artwork-styles/) - one style
is active at a time.

All you need is images in `birds/`. The `.json` files below are optional, for changing how your style is drawn or sharing it.

- Transparent WebP or PNG in `birds/`, named for the scientific name:
  `turdus-merula.webp`. It must be a name BirdNET-Go can emit
  (`assets/bird_labels.txt`).
- Several per bird: `turdus-merula-2.webp`, `-3`, ... The frame picks one variation per bird per day.
- `perches/` holds the bare branches for when nothing has been heard.
- If your images are clean cut-outs with no paper or similar around the bird, add a
  `style.json` next to `birds/` containing `{"paper_halo": false}`. You add it
  because the frame otherwise might recolour pale feathers to the page colour
  (meant for the paper left around scanned illustrations). With it set to
  `false`, each image is drawn exactly as it is.
- To change the space between birds, add `"spacing"` to `style.json`, a whole number from -8 to 60:
  - `0`: birds can touch (default)
  - `14`: a small gap, good for clean cut-outs
  - `-2`: birds overlap slightly, good for scans with paper around the bird (`classic` uses this)
- Sharing your style? `style.json` can also have `"terms"`, a short text like `"CC BY-SA 4.0"`, and `"url"`, the page about your style. The info panel on the kiosk will show these.
- Every shared image needs a `manifest.json` entry naming its source, and an
  `ATTRIBUTION.md` entry describing that source and its terms, as `classic/` has. If your images
  have different licences, add `"licence"` and `"licence_url"` to each entry.
