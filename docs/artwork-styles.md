# Other artwork styles

> [!NOTE]
> This page isn't finished yet. Follow [#463](https://github.com/arnegiacomo/fugleramme/issues/463) for artwork packs.

The artworks that come by default with Fugleramme are in a style called **Classic**. You can add your own styles:

1. Make a folder with the name of your style, and a `birds` folder inside it.
2. Put your images in `birds`, as WebP or PNG with a transparent background. Name them after the bird's scientific name, like `turdus-merula.webp`.
3. Put the whole folder in `artwork` in the data folder. That's `~/fugleramme/detector/data/artwork/` on a Pi and `/data/artwork/` in the [container](container.md).
4. Pick it under **Artwork** on the admin page's Display tab.

See [the custom style's README](https://github.com/arnegiacomo/fugleramme/blob/main/assets/artwork/custom/README.md) for more options.

## Create a style to share with others

A style can include the following files next to the `birds` folder:

```
my-style/
├── birds/
│   ├── turdus-merula.webp
│   └── turdus-merula-2.webp   # variant of the same bird
├── perches/                   # drawn when no birds have been heard
│   └── oak.webp
├── style.json                 # how the birds are drawn, and how others can use your style
├── manifest.json              # credits for each image (who, where and licence)
├── geometry.json              # bird location/size (e.g. if it doesn't fill the whole image)
└── ATTRIBUTION.md             # more about the artists and sources
```

A style only **needs** `birds`, but if you want to share it publicly, then it should say who made the images and how others can use them (and optionally contribute). You can add any other files you want, like a README. Fugleramme will ignore any unknown files (`ATTRIBUTION.md` included).

Then share the folder however you like, e.g. a zip file or a GitHub repo.

> [!NOTE]
> Run the commands below in a checkout of [the Fugleramme repo](https://github.com/arnegiacomo/fugleramme). ([uv](https://docs.astral.sh/uv/) needed)

### style.json

```json
{
  "paper_halo": false,
  "spacing": 14,
  "terms": "CC BY-SA 4.0",
  "url": "https://example.org/my-style"
}
```

- `paper_halo` and `spacing`: how the birds are drawn, see [the custom style's README](https://github.com/arnegiacomo/fugleramme/blob/main/assets/artwork/custom/README.md). (Values above are recommended for clean cut-outs)
- `terms`: how others can use (or distribute) your style, shown at the bottom of the info panel on the kiosk.
- `url`: a link to info about your style, like your website, a photo album or a GitHub repo. It's shown in the info panel and the admin.

### manifest.json

Who made each image, where it's from, and its licence.

> [!TIP]
> Made them all yourself? Add your name to `terms` in `style.json`, like `CC BY-SA 4.0, Arne Giacomo Munthe-Kaas`, and skip this file.
>
> Same licence for every image? Put it in `terms` too, and skip `licence` and `licence_url`.

```json
{
  "birds/turdus-merula.webp": {
    "source": "Arne Giacomo Munthe-Kaas",
    "url": "https://example.org/blackbird",
    "licence": "CC BY 4.0",
    "licence_url": "https://creativecommons.org/licenses/by/4.0/"
  },
  "perches/oak.webp": {
    "source": "Arne Giacomo Munthe-Kaas",
    "url": "https://example.org/oak",
    "licence": "CC BY 4.0",
    "licence_url": "https://creativecommons.org/licenses/by/4.0/",
    "region": "europe"
  }
}
```

`region` is currently only used for perches, so people can choose the ones from where they live. (`europe`, `asia`, `north-america`, `central-south-america`, `africa` or `oceania`)

### geometry.json

Where the bird is located in each image, so the frame can draw it at the right size. Without it, a bird on a long branch becomes too small.

> [!TIP]
> Skip if the birds fully fill your images.

The box editor will create the file. Draw a box round the bird in each image:

```bash
uv run python tools/bird_box.py --style ~/my-style
```

See [Box the bird](adding-artwork.md#box-the-bird) for more.

### Verify your style

If something is wrong, like a misspelled bird name, the frame might ignore it. This lists any errors/mistakes:

```bash
uv run python tools/verify_style.py ~/my-style
```

> [!IMPORTANT]
> It can't tell if a licence is right, so that part relies on you.

<details markdown="1">
<summary>Want to run it as a GitHub workflow?</summary>

Is your style in its own GitHub repo? Add this as `.github/workflows/verify.yml`, and it's verified every time you change something:

```yaml
on: [push, pull_request]

jobs:
  verify:
    uses: arnegiacomo/fugleramme/.github/workflows/verify-style.yml@main
```

It fails on warnings too.

</details>

## Submit your style to the official list

The styles under **More styles…** on the admin page can be installed by anyone with just a couple of clicks. To get yours there, open a PR that adds it to [`assets/styles.json`](https://github.com/arnegiacomo/fugleramme/blob/main/assets/styles.json).

Your style has to:

- be free, and in a public GitHub repo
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

- `id`: the name of your style, with only lowercase a-z, numbers, and hyphens instead of spaces.
- `about` and `description`: a few words shown under the name, and a bit more for those who want to know.
- `commit`: the pinned version people get when installing via the admin interface. Click the relevant (usually newest) commit in your repo and copy its full ID.

Updated your style? Open a new PR with the new `commit` hash.

Never opened a PR before? [First Contributions](https://github.com/firstcontributions/first-contributions) walks through it step by step, or ask in [Discussions](https://github.com/arnegiacomo/fugleramme/discussions).
