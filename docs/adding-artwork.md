# Adding artwork

## Your first bird (introduction)

1. [Find a plate](#source-an-image) of a bird that's missing.
2. [Cut it out](#prepare-the-image), in Krita (or any editor of your choice) or with an agent, and add the halo.
3. Run `uv run python tools/add_bird.py bird.png`. It guides you through the rest.
4. [Preview it](#preview-renders) to see how it will look on the panel and in the web view.
5. [Open a PR](#open-a-pr).

These four are a must:

- It's cut from a real plate (nothing AI-generated).
- It's free to use: public domain, CC0, CC BY or CC BY-SA. Not "non-commercial" (NC) or "no derivatives" (ND).
- It's the right bird. (Not sure? Just say so in the PR)
- It looks good! Check it yourself in full size, and compare it to the original scan.

Everything below is there to help you, so use what you need. Not perfect? Open the PR anyway, and we'll sort it out there.

## Find what is missing

The admin page's Detector tab counts every bird your station has heard without art, and opens a Missing bird issue
with the list pre-filled or copies it. If you like logs: `journalctl -u fugleramme-frame | grep "No artwork"` lists the ones it skipped recently.

## Source an image

Wikimedia Commons is a good place to find public domain artwork. Search for the scientific
name followed by "illustrations", for example [Streptopelia decaocto illustrations](https://commons.wikimedia.org/w/index.php?search=Streptopelia+decaocto+illustrations&title=Special%3AMediaSearch&type=image). Nothing there? Try the English name (Commons often files birds under older names).

Keep the artist or work name, licence, and link to the original image
for the manifest and `ATTRIBUTION.md` entries. Check the scan's own terms too, some libraries don't allow commercial use. (If Commons and the library disagree, go by the library)

Grab the highest resolution version of the scan you can find. Commons often has a smaller or cropped copy, so follow the Source link to the original. The [Internet Archive](https://archive.org) and [Biodiversity Heritage Library](https://www.biodiversitylibrary.org) have whole books. Check the works we already use in [ATTRIBUTION.md](https://github.com/arnegiacomo/fugleramme/blob/main/assets/artwork/classic/ATTRIBUTION.md) too, there are likely many plates in those we haven't cut yet.

Once cut out, the bird should be at least 600 px tall or wide, otherwise it'll look ugly when the frame shows it in a single-bird mode. Don't upscale a small one, find a bigger scan instead.

Make sure the plate actually shows your bird. Names have changed over the years, and titles on Commons are sometimes wrong. If the plate has another name on it, mention it in the PR.

Hand-drawn birds on plain paper cut out best. Painted scenery doesn't, because the background bleeds into the feathers. (Visible printing dots, like on Fuertes' plates, are fine)

## Prepare the image

Krita is my preferred manual tool of choice here (it's free and easy to use)

### Cut out the bird

Use the Polygonal Selection Tool with anti-aliasing enabled. Soft edges stop the bird looking cut out with scissors.

Select the bird or the excess. Invert the selection if necessary, then delete
the background.

Once the background is gone, you don't have to crop the image. `add_bird` does that for you.

Keep the whole branch or stem if you can. If you have to cut it, either fade it into the paper or cut it round so that it looks natural. A flat cut can be jarring.

### One species per image

Each image shows only its own species. Remove any other species on the plate.

- If the bird in question can't be separated without cutting through it, keep the whole plate and add it under each species' name, with each copy's [bird box](#box-the-bird) round its own bird. Add both files to `SHARED` in `tests/test_artwork_duplicates.py` too, otherwise the tests fail them as duplicates.
- If the birds interact in a meaningful way, like a cuckoo fed by its host, keep the whole plate under the species it's about (in this case the cuckoo).
- Several birds of the same species can stay together. (Split them if there's a gap between them)

### Plants, objects and background

Keep the whole plate if you can, and only remove the paper. Trim it if the bird gets lost in it, but try to keep at least the perch or ground it sits on, since a bird cut off its perch might look amputated.

- A plain sky, tint or wash behind the bird is best removed (but not required). Keep it when you can't remove it without damaging the rest.
- Drawn scenery like ground, water, hills and rocks should stay. If the plate is more than about four times as long as the bird you can trim it, as long as it looks natural.
- Don't add anything the plate didn't have. Repairing damage is fine, and [Contributing](https://github.com/arnegiacomo/fugleramme/blob/main/CONTRIBUTING.md#artwork) explains how. It should still look like the original plate.

Use common sense, and if you're unsure, ask in the PR or open an issue.

### Match the colour

Old scans are often yellowed. Start by fixing that, so the paper and white feathers aren't yellow. Then leave the colours alone, unless the bird looks washed out or too strong next to the birds already in the set. If it looks washed out, raise the saturation or contrast a little. Every bird should look like they're printed with the same strength.

### Styles without a paper halo

For clean cut-outs, put an optional `artwork.json` beside the style’s `birds/` and `perches/` folders. This keeps pale feathers from being mistaken for scan paper. The frame still softens edges and draws the usual page background.

```json
{"schema_version": 1, "rendering": {"paper_halo": false, "padding": 14}}
```

Without this setting the frame treats the artwork as a scan. Individual credits still belong in `manifest.json`.

The optional `padding` leaves room around each bird and its label in a collage. Set it independently of `paper_halo`. It takes a whole number from 0 to 60 per side, measured on a page with a 1200-pixel short side. At 14, two neighbouring birds leave 28 pixels between them at that size. Spotlight keeps the larger of this and its usual allowance. Omit it or use 0 for the usual close fit. If the birds cannot fit, the frame retries without extra padding before dropping labels.

### Add the halo

The ring of paper around the bird helps us blend it to the page. The frame retones it to the sheet's own colour and feathers its edge, so the join disappears instead of reading as a cut-out pasted on. It also allows for less precise cutouts, backgrounds between legs or behind feathers, and gives some natural spacing.

Scan-paper left inside the outline, like between the legs or under the tail, has to match the halo's colour. Either cut it out, or re-tone the paper and the halo to each other.

Use **Image > Flatten Image** first.

1. Set the foreground colour to `#F0ECE5`.
2. Use **Select > Select Opaque**.
3. Use **Select > Grow Selection...** with a radius of about 18 px (more on a big image, e.g. 45 px at 3000 px).
4. Use **Layer > New > Paint Layer**, then drag the layer below the bird.
5. Use **Edit > Fill with Foreground Color**.
6. Use **Select > Deselect**, then **Image > Flatten Image**.
7. Export as PNG and tick **Store alpha channel**.

### Compare to original

Compare the bird next to the original scan, and look for:

- White or pale feathers that got bleached or removed. Removing the background often damages the throat, belly or tail tips (easy to miss!)
- Missing toes and claws, or clipped bill or tail.
- Loose specks, foxing (brown ageing spots), signatures, plate numbers and scale marks
- A halo that's uneven, or cut off by the edge

### Or try to let an agent cut it

If you use Claude Code, the repo ships a `plate-review` skill that does the cutting and the halo from a small spec, then opens a review page where you can compare it to the original and come with feedback. Type `/plate-review` in the repo and give it the scan url. See `tools/platereview/`. Contributed by [erendrake](https://github.com/erendrake).

### Or let an agent take it end to end

[fugleramme-artkit](https://github.com/N-Soder/fugleramme-artkit) is a Python tool you drive from an agent: it finds the birds missing for your country, sources a plate and its licence, cuts it, checks it for the faults reviews have caught before, and imports it with this repo's tools. You approve each step in its review UI. By [N-Soder](https://github.com/N-Soder).

## Add the bird to a style

Use the artwork tool to give a finished cut-out a BirdNET-compatible filename,
place it in a style, and record its artist/source and original plate:

```bash
uv run python tools/add_bird.py ~/Desktop/bird.png
```

The tool asks for anything not supplied as an input parameter. Species and existing
artist/source names are searched interactively. It uses `fzf` if available. Attribution is required; the link to the original source is optional (but strongly recommended).

<details markdown="1">
<summary>File formats and dry-running</summary>

Export from your editor in whatever format suits you and the tool re-encodes the asset as WebP.
Transparency is kept, and the file becomes about a sixth the size of the same image as PNG (keep repo and container image smaller).

PNG are still supported. Drop one into your own `custom/` folder and the frame picks it up. WebP is only a rule for artwork committed to the repo.

It supports dry-running:

```bash
uv run python tools/add_bird.py ~/Desktop/bird.png \
  --preview /tmp/bird-preview.png \
  --dry-run
```

Run `uv run python tools/add_bird.py --help` for options such as `--style`,
`--species`, `--source`, `--url`, and `--pose`.

</details>

## Box the bird

The frame renders bird sizes based on real mass, so it needs to know what part of an image is a bird. On a plate carrying several birds or foliage, the bird would be rendered very small.

A long bill, tail, legs or outstretched wings would make the bird too small, so leave the outer part of them outside the bounding box. But don't overdo it, or the opposite happens. On a pair, box the biggest one.

`add_bird` tries to spot the bird and draw a bounding box. Then it opens an editor in your browser so you can adjust any inaccuracies and compare it to other birds. (It autosaves your changes)

![The box editor, with the box drawn round the upper redpoll](assets/bird-box.png)

<details markdown="1">
<summary>Fix the box later, or many at a time</summary>

This can be performed on many at the time:

```bash
# one plate, by path or by filename
uv run python tools/bird_box.py assets/artwork/classic/birds/strix-aluco.webp

# the ones with no bounding box yet
uv run python tools/bird_box.py --missing

# everything added or changed but not yet committed
git ls-files -om --exclude-standard 'assets/artwork/classic/birds/*' \
  | uv run python tools/bird_box.py --only -

# a list you wrote yourself, one plate per line
uv run python tools/bird_box.py --only ~/Desktop/wrong.txt

# the whole style
uv run python tools/bird_box.py
```

Named plates and `--only` both take filenames or paths, so anything that prints a list of plates can feed it.

</details>

Finding the bird runs an object detector on your own machine. The first run downloads PyTorch and the model's weights (~2 GB). You will be prompted before download.
`--no-detect` skips it and just selects the whole plate, `--no-box` skips the editor. A plate nobody boxes falls back to the whole image.

## Set the pose

`add_bird` also asks what the bird is standing on:

- `branch` - a twig, reed, trunk, stump or post
- `ground` - grass, shore, mud or rock. (Also standing in shallow water)
- `flight` - nothing (the bird is in the air)
- `water` - the bird is swimming

Some are harder to call:

- Two birds doing different things? Go with the lower one. A flying bird above a perched one is `branch`.
- Nothing drawn under a standing bird? Look at the feet - gripping is `branch`, flat is `ground`.
- A lake or a landscape painted behind the bird? - `ground` (even if it sits on a branch).

<details markdown="1">
<summary>Picked the wrong one, or have many to set?</summary>

It works like the box editor, with one press per plate. (It autosaves your changes)

```bash
# the ones with no pose yet
uv run python tools/bird_pose.py --missing

# one plate, by path or by filename
uv run python tools/bird_pose.py assets/artwork/classic/birds/strix-aluco.webp
```

</details>

(A pose is only required in a PR. Your own `custom/` folder works without.)

## Preview renders

To preview your assets in a collage, on the web and dithered on the panel:

```bash
uv run python tools/preview_plates.py /tmp/preview assets/artwork/classic/birds/strix-aluco.webp
```

Creates `web.png` and `panel.png` in the target folder. (Also automatically generated on PRs)

## Open a PR

Happy with the bird and want to share it with others? Open a PR. See [Contributing](https://github.com/arnegiacomo/fugleramme/blob/main/CONTRIBUTING.md#artwork) for what to include. (Never opened a PR before? [First Contributions](https://github.com/firstcontributions/first-contributions) walks you through it)

> [!WARNING]
> Working on your frame's own Pi? That's fine, but open the PR before the next update - updating resets `manifest.json` and `geometry.json`.

## Tips

- Always look at `--preview` before you commit. It puts the bird on the frame's own paper with the frame's own halo, which is the only honest check of whether it blends.
- Nothing that separates the bird from the page: no drop shadows, no glows
- A second (or more) plate of the same bird is worth adding - the frame picks one per bird per day, so variants show up over days rather than all at once (e.g. variation for male/females, different poses like `"ground"` or `"flight"`, or different coats or scenery).
