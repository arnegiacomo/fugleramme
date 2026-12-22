# Container

Fugleramme as a container image, for a homelab or any machine with docker.
Connect it to a BirdNET-Go you already run, bring both up together, or use a
public [BirdWeather station](operations.md#using-birdweather-instead-of-birdnet-go), and see
the collage in a browser.

> [!NOTE]
> The container is web only. It can't run an e-ink panel over SPI yet, so on a
> Pi with a panel attached, use the [normal install](install.md).

## Both at once

```bash
mkdir fugleramme && cd fugleramme
curl -fsSL https://raw.githubusercontent.com/arnegiacomo/fugleramme/main/examples/docker-compose.yml -o docker-compose.yml
docker compose up -d
```

The collage is on `:8080` with settings on `:8080/admin`, and BirdNET-Go's own
dashboard on `:8090`. Configure your location and audio source next: [Configuring BirdNET-Go](birdnetgo-config.md).

> [!NOTE]
> The mic reaches the container through `/dev/snd` (only works on linux)

## Just the frame

```yaml
services:
  fugleramme:
    image: ghcr.io/arnegiacomo/fugleramme:latest
    environment:
      FUGLERAMME_DETECTOR_URL: http://birdnet.local:8080
      TZ: Europe/Oslo
    ports:
      - "8080:8080"
    volumes:
      - fugleramme:/data
    restart: unless-stopped

volumes:
  fugleramme:
```

`docker compose up -d`, then the kiosk is on `:8080` and the admin on
`:8080/admin`. `TZ` sets the frame's date on a plate, when **Today (since midnight)** begins and the hours of **Quiet hours**, and defaults to UTC.

> [!NOTE]
> `127.0.0.1` inside a container is the container itself. Point it at your
> machine's name or network address (or BirdNET-Go's container name, if both
> are on the same Docker network). `network_mode: host` also works, and then the
> `ports` lines can go.

## Settings from environment variables

Every setting on the admin page can be seeded with `FUGLERAMME_<NAME>`:

```yaml
    environment:
      FUGLERAMME_DETECTOR_URL: http://birdnet.local:8080
      FUGLERAMME_DETECTOR_PUBLIC_URL: ""             # only if your browser reaches BirdNET-Go at another address
      FUGLERAMME_DETECTOR_PASSWORD: my-secret-password
      FUGLERAMME_DETECTOR_USERNAME: birdnet-client   # only if you changed BirdNET-Go's client id
      FUGLERAMME_DETECTOR_KIND: birdnet-go           # birdnet-go | birdweather
      FUGLERAMME_DETECTOR_STATION: ""                # BirdWeather station ID(s), comma-separated
      FUGLERAMME_MODE: collage                       # collage | latest | arrival
      FUGLERAMME_WEB_RESOLUTION: 1080p               # 720p | 1080p | 1440p | 4K
      FUGLERAMME_WEB_ASPECT: "4:3"                   # 16:9 | 16:10 | 4:3 | 3:2
      FUGLERAMME_WEB_PORTRAIT: "false"
      FUGLERAMME_ROTATION: 0                         # 0 | 90 | 180 | 270
      FUGLERAMME_EXTERNAL_PANEL: "false"             # serve the page to an external e-ink panel
      FUGLERAMME_EXTERNAL_PANEL_SIZE: "13.3"         # 4 | 5.7 | 7.3 | 7.5 | 13.3 inches, or 13.3-portrait (1200x1600)
      FUGLERAMME_MARGIN: 4                           # percent, 0 to 25
      FUGLERAMME_LOOKBACK_HOURS: 24                  # 0.25 … 720, -1 since midnight, or 0 for all time
      FUGLERAMME_REFRESH_MINUTES: 0                  # 0 | 5 | 10 | 15 | 30 | 60
      FUGLERAMME_POLL_SECONDS: 5                     # 5 | 30 | 60 | 300 | 900
      FUGLERAMME_QUIET_HOURS: "off"                  # off | set (the two below) | birdnet-go (its own)
      FUGLERAMME_QUIET_START: 22                     # 0-23, the hour the panel stops redrawing
      FUGLERAMME_QUIET_END: 7                        # 0-23, the hour it starts again
      FUGLERAMME_SPECIES_LIMIT: 40                   # 0 for no limit
      FUGLERAMME_RANKING: heard                      # heard | rarest | rarest_ever | last_heard
      FUGLERAMME_LAYOUT: spiral                      # spiral | voids
      FUGLERAMME_SPOTLIGHT: "false"                  # spotlight the latest heard bird
      FUGLERAMME_STYLE: classic
      FUGLERAMME_PERCH_REGIONS: ""                   # empty for all, or some of europe, asia, north-america, central-south-america, africa, oceania (comma separated)
      FUGLERAMME_BORDER: ""                          # empty for none, or golden-oak, holly, holly-corners, imbuia, mahogany, pale-oak, walnut
      FUGLERAMME_BORDER_INSIDE: "false"              # draw the border inside the margin
      FUGLERAMME_SHOW_NAMES: "true"
      FUGLERAMME_NAME_KEY: "false"                   # numbered key instead of names beside the birds
      FUGLERAMME_NAME_KEY_FIRST: "false"             # the key left of the birds, or above them in portrait
      FUGLERAMME_NAME_KEY_HIDDEN: "false"            # only the numbers, without the list of names rendered
      FUGLERAMME_PRIMARY_LANGUAGE: nb                # a BirdNET-Go locale, or sci
      FUGLERAMME_SECONDARY_LANGUAGE: ""              # empty for none
      FUGLERAMME_LABEL_FONT: gentium                 # gentium | garamond | cormorant | baskerville | playfair | alegreya | bitter
      FUGLERAMME_LABEL_SIZE: medium                  # small | medium | large | xlarge
      FUGLERAMME_ADMIN_PASSWORD: my-admin-password   # the password the admin page asks for
      FUGLERAMME_REQUIRE_SIGN_IN: "true"             # default false, which leaves the admin page open
      FUGLERAMME_BEHIND_PROXY: "false"               # true if the frame is behind a reverse proxy
```

A value the frame doesn't recognise falls back to the default (same as it would for a
hand-edited settings file).

> [!IMPORTANT]
> These are a **seed, not an override**. The first time you save anything on the admin
> page, all of these variables will be ignored from then on - otherwise your changes
> would be undone on the next `up -d`.

Use the seed values to bring a fresh frame up the way you want it, and the admin page for
everything afterwards. To start over, delete the volume (no detections will be lost - only your settings and any artwork styles you added).

Three more variables are not settings, so they apply on every start:
`FUGLERAMME_DETECTOR_TIMEOUT` (seconds to wait for BirdNET-Go, default 30),
`FUGLERAMME_LOG_LEVEL` (`DEBUG` logs every request to it) and
`FUGLERAMME_BASE_PATH` (serves the frame [under a path](operations.md#under-a-path)).

## The volume

`/data` holds the settings, the cached species names dictionaries,
the rendered page and any [artwork styles](artwork-styles.md) you add. A bind mount instead of a named volume has to be writable by
uid 1000:

```bash
mkdir -p ./data && sudo chown 1000:1000 ./data
```

## Updates

The System tab will still notify if there's a new update, but an image is replaced rather
than updated in place, so there is no Install button:

```bash
docker compose pull && docker compose up -d
```

The volume is untouched. The artwork is split across many layers, so an update
only pulls the part that changed.

If you want that automated, [Watchtower](https://github.com/nicholas-fedor/watchtower)
can do it on a schedule. Set it up yourself if you want it as the compose above
doesn't update on its own.

## Tags

| Tag | Moves |
| --- | --- |
| `latest` | every release |
| `0.28` | patches within a minor version |
| `0.28.0` | never |