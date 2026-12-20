# custom artwork

Your own artwork style. Select **Custom** in the admin UI (`:8080/admin`) to use
it - one style is active at a time.

- Transparent WebP or PNG in `birds/`, named for the scientific name:
  `turdus-merula.webp`. It must be a name BirdNET-Go can emit
  (`assets/bird_labels.txt`). `tools/add_bird.py` writes WebP for you.
- Several per bird: `turdus-merula-2.webp`, `-3`, ... One is picked and kept for
  as long as that bird is in the window.
- `perches/` holds the bare branches for when nothing has been heard.
- If your images are clean cut-outs with no paper or similar around the bird, add a
  `style.json` next to `birds/` containing `{"paper_halo": false}`. You add it
  because the frame otherwise might recolour pale feathers to the page colour
  (meant for the paper left around scanned illustrations). With the file, each
  image is drawn exactly as it is.
- Every shared image needs a `manifest.json` entry naming its source, and an
  `ATTRIBUTION.md` entry describing that source and its terms, as `classic/` has.
