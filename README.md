# fugleramme
A picture frame that listens to the birds outside and shows them as hand-drawn illustrations from the 1800s. Runs on your own hardware, like a Raspberry Pi or a NAS, and works with e-ink panels, TVs and any other screen.

<p align="center">
  <img src="docs/assets/hero.jpg" width="520"
       alt="The frame standing on a windowsill showing a collage of birds heard in the garden, a window feeder on the glass behind it">
</p>

<p align="center">
  <a href="https://fugleramme.arnegiacomo.dev"><img src="https://img.shields.io/website?url=https%3A%2F%2Ffugleramme.arnegiacomo.dev&style=flat-square&label=live%20demo&up_message=online&down_message=offline&up_color=brightgreen" alt="Live demo"></a>
  <a href="https://github.com/arnegiacomo/fugleramme/releases"><img src="https://img.shields.io/github/v/release/arnegiacomo/fugleramme?style=flat-square&color=blue" alt="Latest release"></a>
  <a href="#license"><img src="https://img.shields.io/badge/license-MIT%20%2B%20art%20CC--BY--SA-green?style=flat-square" alt="License: MIT, artwork CC BY-SA 4.0"></a>
  <a href="https://github.com/sponsors/arnegiacomo"><img src="https://img.shields.io/badge/sponsor-%E2%9D%A4-ea4aaa?style=flat-square&logo=githubsponsors&logoColor=white" alt="Sponsor"></a>
  <br>
  <a href="https://github.com/arnegiacomo/fugleramme/stargazers"><img src="https://img.shields.io/github/stars/arnegiacomo/fugleramme?style=flat-square&color=yellow" alt="Stars"></a>
  <a href="https://github.com/arnegiacomo/fugleramme/graphs/contributors"><img src="https://img.shields.io/github/contributors/arnegiacomo/fugleramme?style=flat-square&color=orange" alt="Contributors"></a>
  <a href="#art"><img src="https://img.shields.io/endpoint?url=https%3A%2F%2Farnegiacomo.dev%2Ffugleramme%2Fbadges%2Fartwork.json&style=flat-square" alt="Artwork"></a>
  <a href="#art"><img src="https://img.shields.io/endpoint?url=https%3A%2F%2Farnegiacomo.dev%2Ffugleramme%2Fbadges%2Fspecies.json&style=flat-square" alt="Species"></a>
</p>

<p align="center">
  <a href="https://spotlight.gosim.org/shenzhen2026/"><img src="docs/assets/gosim-spotlight.svg" alt="Featured in the GOSIM Spotlight, Shenzhen 2026" width="250" height="55"></a>
  <a href="https://trendshift.io/repositories/204367?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-204367"><img src="https://trendshift.io/api/badge/repositories/204367" alt="arnegiacomo%2Ffugleramme | Trendshift" width="250" height="55"></a>
  <a href="https://hackergit.org/r/arnegiacomo/fugleramme"><img src="https://hackergit.org/badge/arnegiacomo/fugleramme.svg?style=rank&rank=year" alt="Hacker News" width="250" height="55"></a>
</p>

Live demo: **[fugleramme.arnegiacomo.dev](https://fugleramme.arnegiacomo.dev)** shows the birds heard in my garden in Bergen, Norway, right now. More frames around the world in the [Showcase](https://arnegiacomo.dev/fugleramme/showcase/). Full docs: **[arnegiacomo.dev/fugleramme](https://arnegiacomo.dev/fugleramme/)**

Like what you see? Check out [the other official fugleramme projects](https://github.com/fugleramme):

- **[Fugle](https://fugle.arnegiacomo.dev)** - the daily bird-guessing game played on fugleramme's artwork ([source](https://github.com/fugleramme/fugle))
- **[fugleramme/clients](https://github.com/fugleramme/clients)** - programs and setups for other devices, community-maintained
- **[fugleramme/artwork-template](https://github.com/fugleramme/artwork-template)** - make your own artwork style

## Inspiration

A [WWF Verdens naturfond poster by Axel Thorenfeldt](https://www.axelthorenfeldt.com/news/wwf-verdens-naturfonds-fugleskole)
hangs on my wall, and I wanted a version of it showing the actual birds in my garden. The idea of a live bird
collage on an e-ink frame came from Teddy Warner's [AvianVisitors](https://theodore.net/projects/AvianVisitors/).

## How it works

[BirdNET-Go](https://github.com/tphakala/birdnet-go) listens on a mic and identifies the
birds. Fugleramme polls its API, matches each species to an illustration, packs them onto a
page, and redraws only when the birds change - on an
[Inky Impression](https://shop.pimoroni.com/discount/ARNE?redirect=/products/inky-impression)
e-ink panel or any screen. An admin page lets you configure what to show, and the frame
updates itself.

<p align="center">
  <img src="docs/assets/redraw.webp" width="360"
       alt="The 13.3-inch e-ink panel flashing through its colours and then drawing a collage of birds">
  <br>
  <em>Full e-ink redraw (2x speed).</em>
</p>

Already run BirdNET-Go? Point the frame at it, on the same machine or anywhere on your network.

No mic or few birds in your area? Point it at a public [BirdWeather](docs/operations.md#using-birdweather-instead-of-birdnet-go) station instead - your own or anyone's.

> [!TIP]
> The e-ink panel on a Pi is what makes it a picture frame, but neither is required. Fugleramme also runs in a
> container on basically anything - a homelab, a NAS, an old laptop - and the page takes the shape of whatever
> shows it: a TV, an HDMI display, [an external e-ink panel](#on-other-devices), any browser, or your desktop wallpaper. With BirdNET-Go,
> everything runs on your own hardware and works fully offline. See [Container](docs/container.md) and
> [Screens](docs/screens.md).

## Hardware

A Raspberry Pi 5, an [Inky Impression](https://shop.pimoroni.com/discount/ARNE?redirect=/products/inky-impression)
13.3" or 7.3" (Spectra 6), a mic and an IKEA frame. Parts list and supported alternatives in **[Hardware](docs/hardware.md)**,
putting it together in **[Mounting](docs/mounting.md)**. The parts cost about €170-220 for a small frame or €380-450 for a big one.

I'm affiliated with Pimoroni - buying through the Pimoroni links or using the code `ARNE` at checkout supports this project.

## Art

Half the point of this project is showing off some amazing public-domain natural-history
illustrations. Over 2100 cut-outs covering over 1300 species, every one taken from a
real plate and hand-curated for this project (no art is AI-generated).

Each bird is sized by real body mass, the larger ones toward the centre, on a textured paper page.

Coverage is best across Europe, North America, Australia and northern Asia, and good in New Zealand, North Africa and East Asia. South Africa is catching up quickly, and more birds are added all the time. Pick your
location in [Species coverage](https://arnegiacomo.dev/fugleramme/species/) to see which of your local birds are
covered, or [cut one yourself](docs/adding-artwork.md).

Want a different look? Install [another artwork style](docs/artwork-styles.md), or use your own images.

Species names in 40+ languages, see [Languages](docs/languages.md).

<p align="center">
  <img src="docs/assets/frame-key.jpg" width="32%"
       alt="The frame showing a collage with a numbered key of the names in Chinese">
  <img src="docs/assets/frame-collage.jpg" width="32%"
       alt="The frame showing a collage of birds">
  <img src="docs/assets/frame-single.jpg" width="32%"
       alt="The frame showing a single Eurasian Tree Sparrow with its name and the time it was heard">
</p>

## Install on a Raspberry Pi

On the Pi:

```bash
curl -fsSL https://raw.githubusercontent.com/arnegiacomo/fugleramme/main/install.sh | bash
```

It asks where BirdNET-Go should run and which ports to use, then installs everything and starts the frame as a
service. A fresh system usually needs a reboot. Starting from a blank SD card? See the [install guide](docs/install.md).

## Run in a container

```bash
docker run -d -p 8080:8080 -v fugleramme:/data \
  -e FUGLERAMME_DETECTOR_URL=http://birdnet.local:8080 \
  ghcr.io/arnegiacomo/fugleramme
```

Kiosk on `:8080`, admin on `:8080/admin`, everything it persists in `/data`.

On a Linux box with a USB mic, this brings up BirdNET-Go alongside it:

```bash
curl -fsSL https://raw.githubusercontent.com/arnegiacomo/fugleramme/main/examples/docker-compose.yml -o docker-compose.yml
docker compose up -d
```

See **[Container](docs/container.md)** for more info.

## Run on Proxmox

On the Proxmox host's shell:

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/dmellok/proxmox-fugleramme/main/ct/fugleramme.sh)"
```

See **[Proxmox](docs/proxmox.md)** for more info.

## On other devices

Like building your own stuff, or got old hardware gathering dust? Fugleramme serves its page over HTTP, so almost anything with a screen and a network connection can show your birds. Hang a battery-powered e-ink frame anywhere in Wi-Fi range, with no wires, or give an old e-reader a second life.

**[fugleramme/clients](https://github.com/fugleramme/clients)** collects programs and setups for other devices, made by the community. Got Fugleramme running on something cool? Share it there!

## Run locally (for development)

```bash
uv sync                                       # set up venv
uv run fugleramme-fake-detector               # stand-in BirdNET-Go on :8090
uv run fugleramme-dev                         # start service on :8080 with hot-reload
```

The fake detector's flags, and working against a real station instead:
[Running it without a Pi](CONTRIBUTING.md#running-it-without-a-pi).

## Contributing

Contributions are very welcome - fixes, docs and artwork most of all. Thanks to
[everyone who has contributed](https://github.com/arnegiacomo/fugleramme/graphs/contributors)
and [sponsored](https://github.com/sponsors/arnegiacomo) so far ❤️

<a href="https://github.com/arnegiacomo/fugleramme/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=arnegiacomo/fugleramme" alt="Contributors">
</a>

Want to help?

- **Something is broken** - a [bug report](https://github.com/arnegiacomo/fugleramme/issues/new/choose)
- **A question, an idea, or a frame you have built** - the
  [FAQ](https://arnegiacomo.dev/fugleramme/faq/) first, then
  [Discussions](https://github.com/arnegiacomo/fugleramme/discussions)
- **A fix, a doc change, or a bird you have cut** - open a PR, no issue needed
- **Don't know where to start** - the [good first issues](https://github.com/arnegiacomo/fugleramme/labels/good%20first%20issue)

See **[Contributing](CONTRIBUTING.md)** for more info. For anything else, you can reach me through
[arnegiacomo.dev](https://arnegiacomo.dev/).

## Similar projects

- [AvianVisitors](https://github.com/Twarner491/AvianVisitors) - the original live bird collage, on BirdNET-Pi with AI-generated illustrations, also sold as [kits](https://theodore.net/store/)
- [inky-bird](https://github.com/veteranbv/inky-bird) - BirdNET, field-journal illustrations on an Inky panel
- [HABirdDashboard](https://github.com/adamoberley/HABirdDashboard) - BirdNET-Go, a collage card for Home Assistant
- [belkins-birdnet](https://github.com/Belkins/belkins-birdnet) - BirdNET-Pi, AI-generated kachō-e style illustrations
- [featherframe](https://github.com/wr/featherframe) - BirdNET-Pi, Audubon plates on an ESP32 e-ink panel
- [birdframe](https://github.com/simenf/birdframe) - BirdNET-Go, several art styles on a Samsung Frame TV
- [Backyard Birds](https://github.com/dmellok/tesserae-widget-backyard-birds) - BirdNET-Go, natural-history plates as a [Tesserae](https://github.com/dmellok/tesserae) widget for several e-ink panels

Fugleramme shares no code or art with them.

## Built on fugleramme

- [tesserae-widget-fugleramme](https://github.com/dmellok/tesserae-widget-fugleramme) - fugleramme modes and art as a widget for Tesserae
- [fugleramme-samsung-frame](https://github.com/conradj/fugleramme-samsung-frame) - sends the collage to a Samsung Frame TV in Art Mode
- [birdframe](https://github.com/ben-gy/birdframe) - the collage in greyscale on a QuirkLogic Papyr 13.3" e-ink tablet
- [birdsong](https://github.com/dopeytree/birdsong) - the classic artwork as one plate of the birds heard, sized by calls, with a card for each bird
- [Cobalt Birds](https://github.com/BandarLabs/Cobalt/tree/main/apps/birds) - the collage on a Kobo e-reader running Cobalt

## License

- Code: MIT - see [`LICENSE`](LICENSE).
- Detection ([BirdNET-Go](https://github.com/tphakala/birdnet-go), installed
  separately as a container): CC BY-NC-SA 4.0, non-commercial only. BirdNET model
  by the Cornell Lab of Ornithology and Chemnitz University of Technology,
  taxonomy data powered by eBird.org.
- Bird images: each style folder carries its own terms and sources, and its
  manifest links the plate every file was cut from. `classic` is
  CC BY-SA 4.0 - see
  [`assets/artwork/classic/ATTRIBUTION.md`](assets/artwork/classic/ATTRIBUTION.md).
  Every release releases the classic style as a
  [zip](https://github.com/arnegiacomo/fugleramme/releases/latest/download/classic.zip).
- Borders (`assets/borders/`): CC BY-SA 4.0 - see
  [`assets/borders/ATTRIBUTION.md`](assets/borders/ATTRIBUTION.md).
- Label fonts (`assets/fonts/`): SIL OFL 1.1 - see
  [`assets/fonts/ATTRIBUTION.md`](assets/fonts/ATTRIBUTION.md).
- Bird sizes (`assets/bird_sizes.csv`): body mass from AVONET (Tobias et al.
  2022, Ecology Letters, [doi:10.1111/ele.13898](https://doi.org/10.1111/ele.13898)),
  and from BIRDBASE (Şekercioğlu et al. 2025, Scientific Data,
  [doi:10.1038/s41597-025-05615-3](https://doi.org/10.1038/s41597-025-05615-3))
  for the species AVONET has no row for. Both CC BY 4.0; each row names its source.
- BirdNET scientific-name aliases (`assets/birdnet_aliases.json`):
  [OpenFauna](https://github.com/tphakala/openfauna)'s compiled taxonomic alias
  map, CC BY-SA 4.0 - see [`assets/ATTRIBUTION.md`](assets/ATTRIBUTION.md).
- Bird labels (`assets/bird_labels.txt`): the birds among the labels of
  BirdNET v2.4, BirdNET+ v3.0 and Perch v2, the newer two Apache 2.0 - see
  [`assets/ATTRIBUTION.md`](assets/ATTRIBUTION.md#bird-labels).
- Kiosk icons (`src/fugleramme/web/static/`): cut from a von Wright plate,
  CC BY-SA 4.0 - see [`assets/ATTRIBUTION.md`](assets/ATTRIBUTION.md#kiosk-icons).
- Docs search (`docs/assets/fuse.min.js`): [Fuse.js](https://www.fusejs.io/) by
  Kiro Risk, Apache 2.0.
