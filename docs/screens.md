# Screens

Fugleramme serves the rendered images over HTTP, so they can show on more than the e-ink panel.

## Two pictures

The frame draws two pictures of the same birds:

- **The panel's page** is for the e-ink panel: six colours, at the panel's size and **Rotation**. It changes at most as often as [**Panel refresh**](frame.md#panel-refresh) allows, and stays up while the detectors are unreachable.
- **The web page**, at `/collage.png`, is for everything else: full colour, textured paper, at the **Resolution** you pick. It is drawn each time a screen asks for it, so **Panel refresh** does not affect it. Its shape is its own **Aspect**, or the panel's with **Lock to panel** on.

The preview on the admin page is the panel's page in full colour, with the changes you have not saved yet. Without a panel it is the web page.

![Overview of different rendering endpoints](assets/screens.svg)

The ways to show them, easiest first.

## From another device

Open `http://<host>.local:8080/` (or whichever address you have Fugleramme running on) on a phone, tablet or laptop on the same network.

Tap the page or move the mouse and two icons appear. The info icon in the top left lists the birds on the page, how often each was heard and where the artwork came from. The gear in the top right opens the settings.

On a tablet, add the page to the home screen and it opens like an app, with its own icon and no address bar:

- **iPad**: in Safari, tap Share, then **Add to Home Screen**.
- **Android**: in Chrome, open the ⋮ menu, then **Add to home screen**.

> [!NOTE]
> The icon remembers the address it was saved with, so use the hostname, or give the machine running Fugleramme a static IP lease in your router.

## On an e-reader or old browser

An old browser, such as on an e-reader, cannot run the normal page: it stays blank or looks wrong. Open `http://<ip address>:8080/plain` instead. It is only the picture, with no settings button, and it reloads itself every 2 minutes.

![An old Kindle held in a hand, showing a Pied Currawong in greyscale](assets/plain-kindle.jpg)

Contributed by [@fred-dev](https://github.com/fred-dev) and tested on a Kindle (7th generation, firmware 5.12.2.2).

- The browser might not find the frame by hostname, so use the IP address of the machine running Fugleramme.
- The Kindle's own browser keeps its address bar on screen. To hide it, jailbreak the Kindle and open the page with [fred-dev's fork of WebLaunch](https://github.com/fred-dev/WebLaunch).

Newer Kindles, from 2018 on, are reported to have a newer browser that may show the normal page. (untested)

Tried it on a Kobo, a newer Kindle or another old browser? [Open an issue](https://github.com/arnegiacomo/fugleramme/issues) and tell me how it went!

## On HDMI, Raspberry Pi OS Desktop

When the frame can't connect to a network, the screen shows the [Wi-Fi setup](wifi.md).

The desktop OS already has a browser and a session to run it in:

```bash
chromium --kiosk http://localhost:8080/
```

To start it with the desktop, add the same line to `~/.config/labwc/autostart`
(create the file if it isn't there):

```bash
chromium --kiosk http://localhost:8080/ &
```

> [!NOTE]
> The package is `chromium` on Trixie. Older guides say `chromium-browser`,
> which is now an empty package that pulls in `chromium` anyway.

## On HDMI, Raspberry Pi OS Lite

Lite has no browser **and no display server**, so installing `chromium` on its
own is not enough. It needs a compositor and a
session too. [`cage`](https://www.hjdskes.nl/projects/cage/) is the smallest one
that will do: it runs a single app fullscreen and has nothing to configure.

```bash
ssh <user>@<host>.local
sudo apt install --no-install-recommends chromium cage
```

`cage` draws a mouse pointer in the middle of the screen, even with no mouse
plugged in, and the page can't hide it. A cursor theme whose cursors are a
single transparent pixel does:

```bash
sudo mkdir -p /usr/share/icons/invisible/cursors
sudo python3 - <<'EOF'
import struct
# An Xcursor file: a header, one table-of-contents entry and one transparent 1x1 image.
IMAGE, SIZE = 0xFFFD0002, 1
header = b"Xcur" + struct.pack("<III", 16, 0x10000, 1)
toc = struct.pack("<III", IMAGE, SIZE, 28)
chunk = struct.pack("<IIIIIIIII", 36, IMAGE, SIZE, 1, 1, 1, 0, 0, 0) + struct.pack("<I", 0)
open("/usr/share/icons/invisible/cursors/default", "wb").write(header + toc + chunk)
EOF
for name in left_ptr arrow pointer hand1 hand2 text xterm watch wait progress crosshair grab grabbing; do
  sudo ln -sf default /usr/share/icons/invisible/cursors/$name
done
printf '[Icon Theme]\nName=invisible\n' | sudo tee /usr/share/icons/invisible/index.theme
mkdir -p ~/.icons/default
ln -sfn /usr/share/icons/invisible/cursors ~/.icons/default/cursors
```

The browser picks the theme up through `XCURSOR_THEME` in the service below.
`cage` loads the theme called `default` no matter what that says, which is
what the last two lines are for.

Then a service, so it comes up with the Pi. `PAMName` and `TTYPath` are what
give the browser a login session and a seat on the screen, which is the part
that is missing on Lite:

```bash
sudo tee /etc/systemd/system/fugleramme-kiosk.service <<'EOF'
[Unit]
Description=Fugleramme HDMI kiosk
After=systemd-user-sessions.service getty@tty1.service fugleramme-frame.service
Conflicts=getty@tty1.service

[Service]
User=<user>
PAMName=login
TTYPath=/dev/tty1
TTYReset=yes
TTYVHangup=yes
StandardInput=tty-force
Environment=XCURSOR_THEME=invisible
ExecStart=/usr/bin/cage -- /usr/bin/chromium --kiosk --ozone-platform=wayland --noerrdialogs --disable-infobars http://localhost:8080/
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl disable getty@tty1.service
sudo systemctl enable --now fugleramme-kiosk
```

Replace `<user>` with your username, and `8080` with `FRAME_PORT` if you changed
it.

Disabling `getty@tty1` is not optional. Without it the login prompt and the
kiosk are both pulled in by the same boot transaction, systemd drops one of the
two conflicting jobs, and often it is the kiosk - which starts fine by hand and
then doesn't come back after a reboot.

> [!IMPORTANT]
> This gives up the login prompt on the attached screen, so SSH becomes the only
> way in. `sudo systemctl enable getty@tty1.service` puts it back.

Logs, when it doesn't come up:

```bash
journalctl -u fugleramme-kiosk -f
```

> [!NOTE]
> A portrait screen is rotated by the display, not by the frame. The
> **Rotation** setting on the admin page changes the shape of the page, or
> **Portrait** does with **Lock to panel** off, and only the e-ink panel turns
> its own pixels; for HDMI, rotate the output in
> `/boot/firmware/cmdline.txt` (e.g. `video=HDMI-A-1:1920x1080@60,rotate=90`).

## On a Samsung Frame TV

Courtesy of Conrad Jackson ([@conradj](https://github.com/conradj)):
[fugleramme-samsung-frame](https://github.com/conradj/fugleramme-samsung-frame)
sends the collage to a Samsung Frame TV while it is in Art Mode. It runs next
to the frame and checks for a new collage every 15 minutes. Setup is in that
repo's README.

The TV only offers its own mats when the picture is exactly its size. For
that, turn off **Lock to panel** on the admin page and set **Resolution** to 4K
and **Aspect** to 16:9. Set [Margin](frame.md#margin) to 0 too, since the TV
adds its own mat - with an e-ink panel beside it, turn off **Uniform** first, so the panel keeps its own margin.

![A Samsung Frame showing a Fugleramme collage among framed artwork in a living room](assets/samsung-frame-room.jpg)

![Close-up of the collage on the Samsung Frame](assets/samsung-frame-tv.jpg)

Photos by Conrad Jackson, from
[Fugleramme for Samsung Frame TV](https://github.com/arnegiacomo/fugleramme/discussions/145).

## On an external colour screen

A colour screen driven by another device can fetch the web page from `http://<host>.local:8080/collage.png` and draw it. Like the kiosk, it needs no sign-in.

Turn off **Lock to panel** on the admin page and set **Resolution** and **Aspect** to fit your screen.

A program that checks often does not have to re-download the same picture twice: the response has an `ETag` header, and a request that sends it back as `If-None-Match` gets `304` and no picture until the page actually changes.

While the detectors are unreachable the frame keeps sending its last page, and answers `503` only if it has none yet.

`/collage.json` returns what's on the page as JSON, see [JSON endpoints](#json-endpoints).

Programs for such screens live in [fugleramme/clients](https://github.com/fugleramme/clients).

## On an external e-ink panel

Fugleramme provides image data endpoints which allow an e-ink panel driven by
another device to render its content:

- `/frame.png` returns the page as a six-color, dithered PNG in the panel's
  native orientation, which can be passed straight to the `inky` Python
  library for an Inky Impression.
- `/frame.e6` returns a custom image format that's convenient to use with the
  [Seeed Studio 13.3" Spectra 6 panel](https://www.seeedstudio.com/13-3inch-Six-Color-eInk-ePaper-Display-with-1200x1600-Pixels-p-6569.html)
  on a
  [XIAO EE02](https://www.seeedstudio.com/XIAO-ePaper-Display-Board-ESP32-S3-EE02-p-6639.html),
  or the
  [Seeed Studio 7.3" Spectra 6 panel](https://www.seeedstudio.com/7-3inch-Six-Color-eInk-ePaper-Display-with-800x480-Pixels-p-6567.html)
  on a
  [XIAO EE04](https://www.seeedstudio.com/XIAO-ePaper-Display-Board-EE04-p-6560.html),
  or the 7.5" Spectra 6 panel of a
  [Bigme F7 Pro](https://store.bigme.vip/products/bigme-7-3f7-pro-smart-digital-color-e-ink-photo-frame)
  photo frame.
- `/frame.json` returns what's on the page as JSON, see
  [JSON endpoints](#json-endpoints).

> [!IMPORTANT]
> Like the kiosk, `/frame.e6`, `/frame.png` and `/frame.json` need no sign-in: anyone who can
> reach the frame can read them.

To activate `/frame.png` and `/frame.e6`, enable **External e-ink panel** on the admin page,
under **Frame**. Fugleramme then serves the pages as
`http://<host>.local:8080/frame.png` and `http://<host>.local:8080/frame.e6`,
already dithered and rotated as necessary.

Choose your panel size under **External panel size**. **Rotation**, **Margin** and
**Panel refresh** all apply to it. Until you choose one, it gets the same as the Inky connected to this frame, or a 13.3" page if there is none.

**External panel size** and **Rotation** are separate choices: the first is the width × height your panel takes, the second is how the frame actually hangs. If the panel refuses the image, the size is likely wrong. If it shows sideways, check the size first, then Rotation.

Several panels can share one Fugleramme as long as they share size and rotation. If not, run one for each.

Every response from `/frame.e6`, `/frame.png` and `/frame.json`, errors included, has these headers:

| Header | Example | For |
| --- | --- | --- |
| `Fugleramme-Rotation` | `90` | The **Rotation**, to draw stuff the right way up |
| `Fugleramme-Time` | `2026-11-21T22:15:03+01:00` | The frame's local time, e.g. for quiet window |

### Buttons

An external panel's buttons work just like the [frame's own](operations.md#buttons), through a form `POST` to `/press`:

```bash
curl -X POST http://<host>.local:8080/press -d button=A -d password=<admin password>
```

- `button` - `A`, `B`, `C` or `D` (there is no 5 second hold for the Wi-Fi setup)
- `password` - only needed if the admin page requires sign-in

Responses: `204` on success, `400` for an unknown button, `401` for a wrong or missing password, `429` after too many attempts (wait 15 minutes), and `404` if **External e-ink panel** is not enabled.

The frame needs a few seconds to draw the new page after a button-press. If your program fetches it right away, it might get the old one, so retry every 2-3 seconds until it changes, or fetch on a delay. Give up after 30 seconds, since not every press changes the page.

The password is sent unencrypted over plain HTTP. If the frame is reachable from the internet or an unsafe network, serve it over HTTPS [behind a reverse proxy](operations.md#behind-a-reverse-proxy).

### Inky example code

[`examples/inky/main.py`](https://github.com/arnegiacomo/fugleramme/blob/main/examples/inky/main.py)
is a Python program for a Pi with an Inky Impression, acting as a client of a
remote Fugleramme. It checks `/frame.png` every 5 seconds and downloads it only
if it has changed. If the frame can't be reached, the panel keeps showing its
last page. The panel's buttons trigger the corresponding actions on the remote
frame via [`/press`](#buttons).

Tick **External e-ink panel** on the frame's admin page and set **External panel size** to match your panel, then on the Pi with the Inky, one command:

```bash
curl -fsSL https://raw.githubusercontent.com/arnegiacomo/fugleramme/main/examples/inky/install.sh | bash
```

It asks for the frame's address and the admin password (leave it empty if auth is not enabled), enables SPI and I2C, and sets the client up as a systemd service. If it tells you to **reboot**, do it - an image should show on the display once the Pi is online. Rerun command again to update; your answers are kept.

Logs: `journalctl -u fugleramme-client -f`

Contributed by [MT Lewis](https://github.com/mtlewis). Tested on a 13.3"
panel with a Pi Zero 2 W.

### Other devices

Programs for other devices, like a battery-powered XIAO EE02 or EE04 driving an
e-ink panel, live in [fugleramme/clients](https://github.com/fugleramme/clients).
They are made and maintained by the community, each with its own install
instructions. Got Fugleramme running on something new? Add your program there!

![Collage on a framed Spectra 6 13.3" eInk display](assets/spectra-13_3.jpg)

### E6 file format

The E6 file format is not an official standard. It simply consists of a stream
of ink values, one pixel at a time. Upon request, a microcontroller downloads
the stream and uses it directly to program its connected e-ink panel.

To avoid programming corrupted data or pixels laid out for a different screen
size (i.e., when the configuration does not match the e-ink panel), a header
with all relevant configuration details is sent ahead of the payload. If the
header's configuration does not match the microcontroller's, the payload is
discarded.

The header is 20 bytes long, little-endian, and is followed directly by the
pixel data.

| Offset | Size | Field |
| --- | --- | --- |
| 0 | 4 | `E6F1` |
| 4 | 2 | Version, `1` |
| 6 | 1 | Encoding, `1` (the colour codes below) |
| 7 | 1 | Poll minutes, from **Panel refresh** |
| 8 | 2 | Width, `1200` on the 13.3", `1024` on the 7.5", `800` on the 7.3" |
| 10 | 2 | Height, `1600` on the 13.3", `600` on the 7.5", `480` on the 7.3" |
| 12 | 4 | Length of the pixels, `960000` on the 13.3", `307200` on the 7.5", `192000` on the 7.3" |
| 16 | 4 | CRC-32 of the pixels |

The pixels are already oriented the way the panel's controllers read them, so
a client only needs to stream them. Two pixels to a byte, the left one in the
high half; black `0`, white `1`, yellow `2`, red `3`, blue `5`, green `6`. The
13.3" panel has two controllers, one per half: the first 480000 bytes are the
left half of every row, top to bottom, for the first controller, and the rest
are the right halves for the second. The 7.3" panel has one, which takes every
row in turn, top to bottom. The 7.5" panel has two, side by side, each
512×600: every row in turn, top to bottom, is 256 bytes for the left
controller followed by 256 bytes for the right. With a different Inky
connected, the file carries that panel's page, which its width and height
reveal, so check them.

The response carries an `ETag`; send it back as `If-None-Match` and an
unchanged page responds with `304` and nothing to download. It has no poll minutes either, so keep the last value. `404` means the
setting is off or the panel size is not 7.3", 7.5" or 13.3", and `503` that
the frame has not drawn a page yet.

## JSON endpoints

Return what's on the page as JSON, e.g. to show the names on a second screen or in Home Assistant:

- `/frame.json` - what's in `/frame.png`. (Needs an Inky or **External e-ink panel** enabled, otherwise returns `404`)
- `/collage.json` - what's in `/collage.png`. (Always available)

These are [two separate pictures](#two-pictures), and may not show the same birds at the same time. Use the one that matches your shown medium.

```json
{
  "birds": [
    {
      "number": 1,
      "names": ["Spettmeis", "Eurasian Nuthatch"],
      "scientific_name": "Sitta europaea",
      "new": true,
      "credit": {"name": "von Wright", "url": "https://commons.wikimedia.org/wiki/File:..."}
    }
  ],
  "perch": null,
  "border": {
    "credit": {"name": "Warby", "url": "https://commons.wikimedia.org/wiki/File:..."}
  }
}
```

Each bird has:

- `number` - the number next to the bird, or `null` if bird names or **Numbered key** are off (and in the single-bird modes)
- `names` - the primary language first, then the second language (if set and different)
- `scientific_name` - the scientific name, unaffected by language settings (use this as a consistent identifier)
- `new` - `true` if the bird was heard for the first time in the last 24 hours
- `credit` - the source of the artwork and a link to it, or `null` if unknown (`url` can also be `null`)

The rest of the page:

- `perch` - the source of the perch shown when there are no birds, otherwise `null`
- `border` - the source of the border, or `null` if **Border** is **None**

If the source is unknown, `credit` is `null` here too.

More fields may be added, but these won't be renamed or removed.

No sign-in needed. Both endpoints have an `ETag` like the images, and return `503` until the first page is drawn.

## As a desktop wallpaper and/or screensaver (MacOs)

Turn off **Lock to panel** on the admin page and
set **Resolution** and **Aspect** to match your screen, then:

```bash
curl -fsSL https://raw.githubusercontent.com/arnegiacomo/fugleramme/main/examples/wallpaper-macos.sh | sh -s -- http://<your-fugleramme-address>:8080
```

Add `--every x` after the address to fetch every x minutes (default 15).
The five last rendered pages stay in `~/Pictures/Fugleramme`.

![A MacBook with the collage as its desktop picture](assets/macos-desktop.jpg)

For the screen saver, open System Settings, Screen Saver, set **Use Screen Saver** to Custom and pick **Photos** under Other. Under **Options**, choose the Fugleramme-folder as the source. The screen saver reads the folder when it starts and will shuffle between the 5 last renders.

![The screen saver settings: Photos under Other, then Options, Source and Choose Folder](assets/macos-screen-saver.jpg)


It should look something like:
<video src="../assets/macos-screen-saver.mp4" autoplay loop muted playsinline width="360" aria-label="The screen saver crossfading from one collage to the next on a MacBook"></video>

Not set fugleramme up yourself yet? Point it at a demo, `https://fugleramme.arnegiacomo.dev` or any [showcase](showcase.md) address.

Run this to disable:
```Bash
curl -fsSL https://raw.githubusercontent.com/arnegiacomo/fugleramme/main/examples/wallpaper-macos.sh | sh -s -- --remove
```

![The collage on the lock screen of a MacBook](assets/macos-lock-screen.jpg)
