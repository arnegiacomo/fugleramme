# Other artwork styles

> [!WARNING]
> This page is for v1.4.0, which isn't out yet.

The 1800s natural history artworks that come by default with Fugleramme are in a style called **Classic**. You can also install styles other people have made, or use your own. The frame only draws the birds that have an image in the style you've picked.

## Install a style

1. Press **More styles…** under **Artwork** on the admin page's Display tab.
2. Press **Install** on the one you want.
3. Pick it under **Artwork**, and press **Save**.

You update and remove styles in the same window. The frame can also auto-update, if you have enabled **Install updates automatically** on the System tab. (Doesn't work in container mode)

<details markdown="1">
<summary>From the terminal</summary>

On a Pi:

```bash
ssh <user>@<host>.local
cd ~/fugleramme
uv run fugleramme-styles
```

In the container:

```bash
docker compose exec fugleramme fugleramme-styles --config /data/settings.json
```

</details>

If a style isn't on the official list, put its folder in `~/fugleramme/detector/data/artwork/` on a Pi, or `/data/artwork/` in the [container](container.md). Then pick it the same way. (You can copy it with [the commands below](#use-your-own-images))

## Use your own images

1. Put your images in `~/fugleramme/detector/data/artwork/custom/birds/` on a Pi, or `/data/artwork/custom/birds/` in the [container](container.md). Use WebP or PNG with a transparent background, at most 3 megapixels (like 2000 x 1500), and name them after the bird's [scientific name](species.md), like `turdus-merula.webp`.
2. Pick **Custom** under **Artwork** on the admin page's Display tab, and press **Save**.

You can have several images of the same bird. Name them `turdus-merula.webp`, `turdus-merula-2.webp` and so on, and the frame picks one of them each day.

If there's no "paper" around your birds, add a [`style.json`](#stylejson) in `custom` with `{"paper_halo": false, "spacing": 14}`. Otherwise the frame might recolour pale feathers.

<details markdown="1">
<summary>Copying the images from your computer</summary>

Put them in a folder called `birds`, inside a folder called `custom`. If you have a `style.json`, put it in `custom` too.

To a Pi, from the folder `custom` is in:

```bash
ssh <user>@<host>.local mkdir -p fugleramme/detector/data/artwork
scp -r custom <user>@<host>.local:fugleramme/detector/data/artwork/
```

To the container, with `custom` next to your `docker-compose.yml`:

```bash
docker compose exec fugleramme mkdir -p /data/artwork
docker compose cp custom fugleramme:/data/artwork/
```

</details>

## Create a style to share with others

The easiest way is to start from [the template](https://github.com/fugleramme/artwork-template).

A style can include the following files next to the `birds` folder:

```
my-style/
├── birds/                     # at most 3 megapixels per image
│   ├── turdus-merula.webp
│   └── turdus-merula-2.webp   # variant of the same bird
├── perches/                   # drawn when no birds have been heard
│   └── oak.webp
├── style.json                 # how the birds are drawn, and how others can use your style
├── manifest.json              # credits for each image (who, where and licence)
├── geometry.json              # where the bird is in each image
└── ATTRIBUTION.md             # more about the artists and sources
```

A style only **needs** `birds`, but if you want to share it publicly, then it should say who made the images and how others can use them. Fugleramme will ignore any other files, like a README.

### style.json

```json
{
  "paper_halo": false,
  "spacing": 14,
  "terms": "CC BY-SA 4.0",
  "url": "https://example.org/my-style"
}
```

- `paper_halo`: use `false` for clean cut-outs, so the frame leaves the images as they are. Use `true` for scans that still have some paper around the bird, like in Classic. The frame then blends the paper into the page, as long as it's light. Default is `true`.
- `spacing`: the space between the birds, a whole number from -8 to 60. `14` gives a small gap. With `0` the birds can touch, and with `-2` they overlap slightly, like in Classic. Default is `0`.
- `terms`: how others can use (or distribute) your style, shown at the bottom of the info panel on the kiosk.
- `url`: a link to info about your style, like your website, a photo album or a GitHub repo. It's shown in the info panel and the admin.

### manifest.json

You can skip this file if you made all the images yourself. Add your name to `terms` in `style.json` instead, like `CC BY-SA 4.0, Arne Giacomo Munthe-Kaas`.

If every image has the same licence, you can put that in `terms` too, and leave out `licence` and `licence_url` here.

```json
{
  "birds/turdus-merula.webp": {
    "source": "Arne Giacomo Munthe-Kaas",
    "url": "https://example.org/blackbird",
    "licence": "CC BY 4.0",
    "licence_url": "https://creativecommons.org/licenses/by/4.0/"
  }
}
```

Perches go in the same file, as `perches/oak.webp`. Give each of them a `region`, so people can choose the ones from where they live. (`europe`, `asia`, `north-america`, `central-south-america`, `africa` or `oceania`) If you have this file, every image has to be in it, with at least a `source`.

### geometry.json

This file says where the bird is in each image, so the frame can draw it at the right size. Without it, a bird on a long branch becomes too small. (You don't need it if the birds fill your images)

The box editor creates the file for you. Run it in a checkout of [the Fugleramme repo](https://github.com/arnegiacomo/fugleramme) ([uv](https://docs.astral.sh/uv/) needed), and draw a box round the bird in each image:

```bash
uv run python tools/bird_box.py --style ~/my-style
```

See [Box the bird](adding-artwork.md#box-the-bird) for more.

### Verify your style

The frame might ignore an image or a setting if there's a mistake in it, like a misspelled bird name. To list any mistakes, run this in a checkout of [the Fugleramme repo](https://github.com/arnegiacomo/fugleramme) ([uv](https://docs.astral.sh/uv/) needed, and WSL on Windows):

```bash
uv run python tools/verify_style.py ~/my-style
```

It can't tell if a licence is right, so you have to check that yourself.

The template also runs this as a GitHub workflow. If you didn't start from the template, copy [its `verify.yml`](https://github.com/fugleramme/artwork-template/blob/main/.github/workflows/verify.yml) to the same place in your repo.

## Submit your style to the official list

To get your style available under **More styles…** on everyone's admin page, open a PR that adds it to [`assets/styles.json`](https://github.com/arnegiacomo/fugleramme/blob/main/assets/styles.json).

Your style has to:

- be free, and in a public GitHub repo of at most 500 MB
- say in `terms` how others can use it, and properly credit the images in `manifest.json` if others made them
- pass [the verification](#verify-your-style) without warnings
- say how the images were made/acquired, in its README. If you used AI it should be properly and clearly disclosed.

Add it to `styles`:

```json
{
  "id": "8-bit",
  "about": "8-bit artwork of Japanese birds",
  "by": "Arne Giacomo Munthe-Kaas",
  "description": "8-bit artwork of 256 Japanese birds. All made by hand with Aseprite in the style of classic Nintendo games.",
  "terms": "CC BY-SA 4.0",
  "url": "https://github.com/arnegiacomo/artwork-8-bit",
  "repo": "arnegiacomo/artwork-8-bit",
  "commit": "0123456789abcdef0123456789abcdef01234567"
}
```

- `id`: the name of your style, with only lowercase a-z, numbers and hyphens.
- `commit`: the version people get. Click the newest commit in your repo and copy its full ID. When you've updated your style, open a new PR with the new one.

Never opened a PR before? [First Contributions](https://github.com/firstcontributions/first-contributions) walks you through it step by step, or ask in [Discussions](https://github.com/arnegiacomo/fugleramme/discussions).
