# FAQ

The questions that have been asked the most. If what you're wondering isn't here, see [the end of this page](#i-have-a-question-a-bug-or-something-to-contribute).

## Do I need a Raspberry Pi?

Only for the panel. It plugs straight onto a Pi's pins and uses Pimoroni's driver.

Everything else runs wherever Python or Docker does - a NAS, a homelab, an old laptop. See [Container](container.md).

## Do I need the e-ink panel?

No. It is what makes this look like a picture frame instead of a screen, but fugleramme serves the same page over HTTP either way, in the shape of whatever shows it - a TV, an HDMI display straight from the Pi, any device on the network, or even your desktop wallpaper/screensaver. See [Screens](screens.md).

## Do I need a mic?

No. Without one, the frame can use a public BirdWeather station instead - your own or anyone's. See [Using BirdWeather instead of BirdNET-Go](operations.md#using-birdweather-instead-of-birdnet-go). If you have a mic, BirdNET-Go is still what I recommend.

## Does it record me?

It can. BirdNET-Go listens all the time, but it only saves short clips (15 seconds) when it thinks it heard a bird, so you can listen to it afterwards. Voices, vehicles and other background sounds included.

BirdNET-Go has a privacy filter, on by default, that discards a detection when it also hears someone talking. (Don't count on it for everything)

Clips are kept on the machine BirdNET-Go runs on, and aren't uploaded anywhere unless you set that up yourself, e.g. with BirdWeather. You can turn off saving clips in BirdNET-Go's settings.

Without a mic, like when using a BirdWeather station, Fugleramme doesn't listen to anything at all.

## Which Raspberry Pi?

A Pi 5 for the full build, because BirdNET-Go classifies around the clock. For a frame that only draws, any 40-pin Pi does - a Pi 4, a Pi 3A+ and a Pi Zero 2 W are all officially supported. The smaller boards take a little longer to draw a collage, see [Supported hardware](hardware.md#supported-hardware).

## Can I use a smaller or a different Inky?

Yes. The Spectra 6 Inky Impressions work and fugleramme reads the resolution automatically. The older 7-colour ones are untested. You lose size and sharpness, and below 13.3" the birds get small fast - so cap how many birds land on the page, under [Species on the page](display.md#species-on-the-page-collage-only). See [Supported hardware](hardware.md#supported-hardware).

## What does it cost?

The panel is most of it. Here are some rough ranges (prices fluctuate a lot at the time of writing):

| Build | Roughly |
| --- | --- |
| **Full 13.3"** - Pi 5, cooler, PSU, card, Inky Impression 13.3", Clippy EM272Z1 + sound card, frame | €380-450 / $420-500 |
| **Full build, cheaper** - the same on a Pi 4, with an Inky Impression 7.3" and a USB lavalier mic | €170-220 / $190-240 |
| **Frame only**, reading a BirdNET-Go you already run, or BirdWeather - Pi Zero 2 W, PSU, card, panel, frame | €110-270 / $120-300, depending on the panel |

[Hardware](hardware.md#full-build-with-birdnet-go) has what I actually use, recommend and why.

## Can I buy a kit?

Not from me - you source the parts yourself, and [Hardware](hardware.md) lists them. Teddy Warner sells [kits](https://theodore.net/store/) for [AvianVisitors](https://theodore.net/projects/AvianVisitors/), which uses the same panel. They're made for his frame, so getting fugleramme running on one might require some tinkering.

## Will it work where I live?

BirdNET works basically everywhere. The artwork is the limiting factor. Coverage is best across Europe, North America, Australia and northern Asia, and good in New Zealand, North Africa and East Asia. South Africa is catching up quickly. It's thinner in the tropics and South America thus far - however, it's quickly growing! Pick your location in [Species coverage](species.md) to see which of your local birds are supported.

If your local regulars never show up, open a [Missing bird](https://github.com/arnegiacomo/fugleramme/issues/new/choose) issue - that is how the list grows. Better still, [cut one yourself](adding-artwork.md) and open a PR.

## Is it always right?

No. It sometimes mistakes another sound for a bird, or one bird for another. Setting your location and being a bit strict about what counts as a detection helps a lot, see [Avoiding false detections](birdnetgo-config.md#avoiding-false-detections).

## Does it support my language?

The species names come in any of BirdNET-Go's 40+ species languages, or BirdWeather's if you use that. Fugleramme's UI currently only supports English. See [Languages](languages.md).

## Why isn't a bird I heard on the page?

Four possibilities, in the order worth checking:

- **There is no artwork for it.** The admin page greys the species out with "no art", and the Detector tab counts all birds your station has heard without art. See [Adding artwork](adding-artwork.md).

  ```bash
  journalctl -u fugleramme-frame | grep "No artwork"
  ```

- **It isn't a bird.** See [What about bats, frogs and squirrels?](#what-about-bats-frogs-and-squirrels)

  ```bash
  journalctl -u fugleramme-frame | grep "Not a bird"
  ```

- **BirdNET-Go never recorded it.** Open its dashboard on `:8090` (or the station's page on BirdWeather). If it isn't there either, it's a detection question rather than a frame one.

- **There wasn't room.** The collage shows at most 40 birds by default (configurable), see [Species on the page](display.md#species-on-the-page-collage-only). It also only shows birds heard within the [lookback window](display.md#lookback-window-collage-only).

## When do I get a newly added bird or feature?

New birds and features land on the main branch on GitHub first, and reach your frame with the next release (with no fixed release schedule - I cut releases by hand). Once it's out, press **Install** on the admin page's System tab, or toggle on *Install new releases automatically* and the frame does it for you. See [Updates](operations.md#updates).

## I'm getting birds that can't possibly be here

That is BirdNET-Go's side, and mostly comes down to your location, gear and its confidence thresholds - see [Avoiding false detections](birdnetgo-config.md#avoiding-false-detections). Marking a detection as a false positive in BirdNET-Go also removes it from fugleramme.

## What about bats, frogs and squirrels?

Fugleramme currently only draws birds - it's a bird frame, and there isn't the historic plate coverage to do the rest justice. See [Species on the page](display.md#species-on-the-page-collage-only).

Let me know if you have some good ideas for how to get other animals up too.

## Which microphone?

Any USB mic works, but it's worth spending a little extra on, and it needs a windshield and some weather protection - see [Microphones](hardware.md#microphones).

## Where does the artwork come from?

Public-domain natural-history plates, mostly from Wikimedia Commons and rawpixel. Every cut-out records the plate it came from in its style's [manifest.json](https://github.com/arnegiacomo/fugleramme/blob/main/assets/artwork/classic/manifest.json), and the works and their terms are listed in [ATTRIBUTION.md](https://github.com/arnegiacomo/fugleramme/blob/main/assets/artwork/classic/ATTRIBUTION.md). On the web page, the info icon in the top left links each bird on the page to the plate it was cut from.

## Is any of the included art AI-generated?

No. Every bird is cut from a plate drawn by a real person, and retouched with conventional tools. A generative model may at most patch a small spot of damage - see [Artwork](https://github.com/arnegiacomo/fugleramme/blob/main/CONTRIBUTING.md#artwork).

## Can I use my own images?

Yes. It's your frame, so put whatever you like on it. You can also add artwork other people have made. See [Other artwork styles](artwork-styles.md).

## Can I point it at a BirdNET-Go I already run?

Yes. It can be on the same machine or anywhere on your network, so the frame can hang in a nice room while the mic sits wherever the birds are. Set it during the [install](install.md#where-birdnet-go-lives), later in the [settings](operations.md#pointing-the-frame-at-a-different-birdnet-go), or with an environment variable in the [container](container.md#just-the-frame).

Already using `:8080` for BirdNET-Go? The installer lets you put the frame on [another port](install.md#ports).

## Can the detector be on mobile data?

Yes. Its recommended to set **Detector polling** to a longer time so the frame asks less often, see [A detector on a slow or metered connection](operations.md#a-detector-on-a-slow-or-metered-connection).

## Where are the settings?

On `http://<host>.local:8080/admin`. The root path is the kiosk, which is deliberately just the picture. Tap it or move the mouse, and the gear icon in the top right corner opens the settings.

## What's planned?

The [open issues](https://github.com/arnegiacomo/fugleramme/issues) are the roadmap. Anything still half-formed is in [Discussions](https://github.com/arnegiacomo/fugleramme/discussions).

## I have a question, a bug, or something to contribute

- **Something is broken** - see [Troubleshooting](troubleshooting.md), then a [bug report](https://github.com/arnegiacomo/fugleramme/issues/new/choose)
- **A question, an idea, or a frame you have built** - [Discussions](https://github.com/arnegiacomo/fugleramme/discussions)
- **A fix, a doc change, or a bird you have cut** - open a PR, no issue needed

This is a hobby project maintained by one person, so replies may take a few days. [CONTRIBUTING.md](https://github.com/arnegiacomo/fugleramme/blob/main/CONTRIBUTING.md) has the details.
