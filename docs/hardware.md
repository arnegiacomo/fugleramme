# Hardware

There are multiple ways of assembling a fugleramme frame. Other hardware variants and combinations might work, but haven't been verified. If you come up with
something cool, let me know!

> [!NOTE]
> I'm affiliated with Pimoroni. Buying through the links on this page, or using the code `ARNE` at checkout, supports this project.

## Supported hardware

Officially supported (maintainer-verified):

| Board | Runs | Notes |
| --- | --- | --- |
| [Pi 5](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-5) | [Full build](#full-build-with-birdnet-go) | Recommended |
| [Pi 4](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-4) | [Full build](#full-build-with-birdnet-go) | |
| [Pi 3A+](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-3-a-plus) | [Frame only](#frame-only-external-or-existing-birdnet-go) | About as fast as the Zero 2 W |
| [Pi Zero 2 W](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-zero-2-w) | [Frame only](#frame-only-external-or-existing-birdnet-go) | Recommended. Renders 15 birds in about 12 seconds and 50 in about 35 (before the panel's own refresh) |

| Panel | Notes |
| --- | --- |
| [Inky Impression 13.3"](https://shop.pimoroni.com/discount/ARNE?redirect=/products/inky-impression) (Spectra 6) | Recommended |
| [Inky Impression 7.3"](https://shop.pimoroni.com/discount/ARNE?redirect=/products/inky-impression%3Fvariant%3D55186435244411) (Spectra 6) | The birds get small fast, so cap the [species on the page](display.md#species-on-the-page-collage-only). With a mic, its USB cable needs a notch cut in the frame, see [Mounting](mounting.md#73-in-a-rodalm-13x18) |

The older 7-colour Inkys (4", 5.7" and the older 7.3") are untested, and the colours will likely come out wrong. (If you have one of these - feel free to help!)

Other hardware may well work, I just can't test it all.

<details markdown="1">
<summary>Reported working by others</summary>

- **Boards:** a Pi 3B (frame only).
- **Panels on a board of their own**, with a program from [fugleramme/clients](https://github.com/fugleramme/clients): the Seeed and Waveshare 13.3" on a XIAO EE02, the Seeed 7.3" on a XIAO EE04, an Inky Impression 13.3" on an Adafruit Feather ESP32-C6, and the Sunton ESP32-8048S070 LCD.
- **Panels on firmware of their own:** the Seeed reTerminal E1004 and the BigMe F7 Pro.
- **A 13.3" paperlesspaper frame** on its own offline firmware, with no client program. It takes portrait images only, so pick the 1200x1600 **External panel size**.
- **Without a Pi**, web only: Docker on x86, Unraid, Synology, QNAP, Proxmox, Kubernetes and Podman. See [Container](container.md).

</details>

## Full build (with BirdNET-Go)

The full build, from hearing the birds in your own garden to drawing them on the display. If you already run
BirdNET-Go somewhere, skip to [Frame only](#frame-only-external-or-existing-birdnet-go) below.

| Part | What I recommend |
| --- | --- |
| Board | [Raspberry Pi 5](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-5), 2 GB |
| Storage | [microSD card](https://shop.pimoroni.com/discount/ARNE?redirect=/products/microsd-card-with-raspberry-pi-os) (32 GB or more) |
| Cooling | [Raspberry Pi Active Cooler](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-5-active-cooler) |
| Panel | [Inky Impression 13.3"](https://shop.pimoroni.com/discount/ARNE?redirect=/products/inky-impression) (Spectra 6, 1600x1200) |
| Mic | [Clippy EM272Z1 mono](https://micbooster.com/product/clippy-em272-microphone/), the 3.5 mm one (in the EU it's easier from [Veldshop](https://www.veldshop.nl/en/clippy-em272z1-mono-microphone.html)) |
| Sound card | [UGREEN USB audio adapter](https://www.amazon.co.uk/dp/B01N905VOY), model US205 (article number 30724) |
| Power | [Official Raspberry Pi 27W USB-C power supply](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-27w-usb-c-power-supply) |
| Frame | [IKEA RÖDALM 21x30](https://www.ikea.com/gb/en/p/roedalm-frame-oak-effect-50566393/) (A4) |

<details markdown="1">
<summary>Why these</summary>

- **2 GB RAM** is enough to run everything. BirdNET-Go does the classifying and the frame only
  renders a collage every few minutes, and at the time of writing Pis with more
  RAM are very expensive.
- **32 GB or more storage**, to hold the sound clips and the artwork.
- **The active cooler is not optional.** BirdNET-Go runs the classifier
  continuously, and the Pi 5 runs surprisingly hot.
- **The official power supply.** Anything weaker and the Pi throttles or browns
  out under load.
- **The mic matters more than the Pi.** Detection is BirdNET-Go's job, and how
  well it does comes down mostly to the mic, how you configure it and where you
  put it. The EM272Z1 is the gold standard for the birding and field-recording
  crowd - see [Microphones](#microphones) below.
- **The sound card, because the Clippy is analogue.** The Pi has no audio input,
  and the mic needs plug-in power on a 3.5 mm jack. The UGREEN supplies it and
  needs no drivers.
- **NVMe instead of microSD** spares the card BirdNET-Go's constant writes, but the HAT/Base adds cost, height and heat for a mostly idle workload - and the drives are crazy expensive right now.

</details>

## Frame only (external or existing BirdNET-Go)

No mic, no sound card, no BirdNET-Go on the Pi. It reads from one
you already run elsewhere on the network, or from a public
[BirdWeather](operations.md#using-birdweather-instead-of-birdnet-go) station, so the frame
can hang anywhere.

| Part | What I recommend |
| --- | --- |
| Board | [Pi Zero 2 W](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-zero-2-w) with the 40-pin header installed |
| Storage | [microSD card](https://shop.pimoroni.com/discount/ARNE?redirect=/products/microsd-card-with-raspberry-pi-os), 16 GB or more |
| Panel | [Inky Impression 13.3"](https://shop.pimoroni.com/discount/ARNE?redirect=/products/inky-impression) (Spectra 6, 1600x1200) |
| Power | [Official Raspberry Pi 5 V micro-USB power supply](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-12-5w-micro-usb-power-supply) |
| Frame | [IKEA RÖDALM 21x30](https://www.ikea.com/gb/en/p/roedalm-frame-oak-effect-50566393/) (A4) |

<details markdown="1">
<summary>Good to know</summary>

- **The other supported boards work too:** a [Pi 3A+](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-3-a-plus), [Pi 4](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-4) or [Pi 5](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-5) (1 GB is plenty). Get the official supply for whichever board: the same micro-USB one for a 3A+, 15 W USB-C for a Pi 4 and [27 W USB-C](https://shop.pimoroni.com/discount/ARNE?redirect=/products/raspberry-pi-27w-usb-c-power-supply) for a Pi 5.
- **The cooler is optional.** Nothing is classifying around the clock here, so
  the Pi pretty much idles between renders.
- **Less storage.** No sound clips, no detection database.
- **You do need a BirdNET-Go it can reach, or a public BirdWeather station.** Give
  BirdNET-Go's address during the install (see
  [Where BirdNET-Go "lives"](install.md#where-birdnet-go-lives)), or set either
  later on the admin page.

</details>

## Smaller/cheaper frame

Either build also fits the smaller [Inky Impression 7.3"](https://shop.pimoroni.com/discount/ARNE?redirect=/products/inky-impression%3Fvariant%3D55186435244411) (Spectra 6, 800x480) in an [IKEA RÖDALM 13x18](https://www.ikea.com/gb/en/p/roedalm-frame-oak-effect-10566390/).

## Battery-powered frame (external Fugleramme)

This build is community-contributed. For firmware, and support, see [fugleramme/clients](https://github.com/fugleramme/clients).

This setup swaps the Raspberry Pi for a small, power-efficient microcontroller that drives the E Ink panel. Your existing Raspberry Pi with BirdNET-Go and Fugleramme does the heavy lifting, and the microcontroller simply downloads the raw image data from it to its own screen (letting you run from a battery).

| Part | What works |
| --- | --- |
| Board | [XIAO ePaper Display Board EE02](https://www.seeedstudio.com/XIAO-ePaper-Display-Board-ESP32-S3-EE02-p-6639.html) |
| Panel | [Seeed Studio 13.3" e-ink](https://www.seeedstudio.com/13-3inch-Six-Color-eInk-ePaper-Display-with-1200x1600-Pixels-p-6569.html) (Spectra 6, 1600x1200) |
| Power | [Rechargeable single-cell lithium battery](https://docs.soldered.com/li-ion-battery/overview/) (3.7 V, with a JST 2.0 connector to match the XIAO board) |
| Frame | [IKEA RÖDALM 21x30](https://www.ikea.com/gb/en/p/roedalm-frame-oak-effect-50566393/) (A4) |

Seeed Studio also sells the board and panel together as a [kit](https://www.seeedstudio.com/XIAO-ePaper-DIY-Kit-EE02-for-13-3-Spectratm-6-E-Ink.html).

## Microphones

Any USB mic works - `run.sh` picks the capture device from `arecord -l`, and you
select it in [BirdNET-Go's settings](birdnetgo-config.md#setting-up-the-microphone-required).
Re-run `./run.sh` after swapping mics. It's still the one part worth spending
money on.

I recommend the [Clippy EM272Z1 mono](https://micbooster.com/product/clippy-em272-microphone/) on the UGREEN sound card for the best performance: low noise, high sensitivity and a 1 m cable.

Cheaper alternatives: USB lapel mics do the job. I originally built with a Boya BY-M3 (no longer made), and the [Neewer USB lapel mic](https://www.amazon.co.uk/dp/B0DP48MZ4Q) is Pimoroni's recommended stand-in.

BirdNET-Go has [its own hardware page](https://github.com/tphakala/birdnet-go/wiki/hardware), which goes deeper on the audio side than I do here (more sound cards, DIY
capsules, and what you need if you wanna hear bats).

Whatever you pick, put a windshield (and environmental protection) on it if it lives outdoors (wind straight on
the capsule drowns out everything else).

Put the mic outside (it won't hear birds through a closed window). Mine is taped under a ledge, with the window shut on the cable.

Can't get a cable to the Pi? BirdNET-Go can also listen over the network (RTSP), e.g. to an IP camera or another Pi running [birdnet-go-remote-mic](https://github.com/tphakala/birdnet-go-remote-mic) (not tested myself, but it should work).

---

Got all the parts? For putting it together, airflow, and standing or hanging it see [Mounting](mounting.md).
