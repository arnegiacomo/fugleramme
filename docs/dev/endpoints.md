# Endpoints

Endpoint documentation for integrating your own or external programs with Fugleramme. Check [fugleramme/clients](https://github.com/fugleramme/clients) first, there might already be one for your device.

These endpoints might be added to, but not meaningfully changed or removed within a major version. After that, whatever gets replaced is unsupported and may be changed or removed.

> [!WARNING]
> Anything not listed here (like `/state`, `/info`, `/species` or `/health`) can change in any release.

| Endpoint | Returns/does | Requires |
| --- | --- | --- |
| `/collage.png` | The web page - full colour | - |
| `/collage.json` | Contents of `/collage.png`, as [JSON](#json-endpoints-collagejson-and-framejson) | - |
| `/frame.png` | The picture for an e-ink panel, six colour dithering (for spectra 6) | **External e-ink panel** |
| `/frame.e6` | The same picture in our [E6 format](#e6-file-format) | **External e-ink panel** |
| `/frame.json` | Contents of the e-ink panel, as [JSON](#json-endpoints-collagejson-and-framejson) | Any e-ink panel (Inky or external) |
| `/status.json` | Status as [JSON](#status-statusjson) | - |
| `/press` | Perform a [button](#buttons) press | **External e-ink panel** |

For endpoints requiring **External e-ink panel**, turn it on in the admin page under **Frame**.

> [!IMPORTANT]
> `/press` and `/status.json` require a password if configured. The other endpoints don't and are open for anyone on the same network.

`/collage.png` and `/frame.png` are [two separate pictures](../screens.md#two-pictures), and may not show the same contents. For e-ink, use `/frame.png` or `/frame.e6`.

## Checking for a new picture

Your program can poll the frame to check if there's a new picture, but most of the time it likely hasn't changed. To avoid downloading and redrawing the same picture (takes time, power and wears out a display), use the `ETag`. It's a header that comes with every picture, and it only changes when the content actually does.

1. Fetch the page, and send the `ETag` you got last time as `If-None-Match`.
2. If you get a `304`, nothing has changed and you're done.
3. If you get an error, keep showing the old picture and retry later. A `404` usually means **External e-ink panel** is off, and a `503` that the frame hasn't drawn anything yet.
4. Check that the size fits your screen, then draw it.
5. Save the new `ETag` after the picture has been drawn on the screen.

Don't use `HEAD` to check for changes, the frame has to do the same work as for a `GET`. (Fugleramme doesn't currently support MQTT or webhooks).

## Headers

### Response

Every response from `/frame.e6`, `/frame.png` and `/frame.json`, errors included, has these headers:

| Header | Example | For |
| --- | --- | --- |
| `Fugleramme-Rotation` | `90` | The **Rotation** setting, in degrees. The picture is already rotated, so you only need this if you draw something yourself, like an error message or other info |
| `Fugleramme-Time` | `2026-11-21T22:15:03+01:00` | The frame's local time, e.g. to sleep through the night |

### Request

Your program can also send request headers whenever it fetches a picture or metadata. These can contain its battery level or other info. The frame will provide the last received values in [`/status.json`](#status-statusjson), so that other programs (like Home Assistant) can read them. They're all optional, not read by Fugleramme itself, and don't change the endpoint responses.

[![An external e-ink panel fetches /frame.e6 with its battery level in a header. Fugleramme shows it in /status.json, where Home Assistant reads it](../assets/client-headers.svg)](../assets/client-headers.svg)

| Header | Example | For |
| --- | --- | --- |
| `Fugleramme-Client-Name` | `kitchen` | Telling your devices apart (without it, address is used) |
| `Fugleramme-Client-Battery` | `3.92` | The battery level, in volts |
| `Fugleramme-Client-...` | - | Anything else you want to show, e.g. `Fugleramme-Client-Last-Error` (up to 20 headers, 100 characters each) |

## Buttons

You can "press" the frame's [buttons](../operations.md#buttons) with a form `POST` to `/press`:

```bash
curl -X POST http://<host>.local:8080/press -d button=A --data-urlencode 'password=<admin password>'
```

- `button` - `A`, `B`, `C` or `D` (no 5 second hold for the Wi-Fi setup)
- `password` - only if the admin page requires sign-in (URL-encode it)

| Response | Meaning |
| --- | --- |
| `204` | Success |
| `400` | Unknown button |
| `401` | Wrong or missing password |
| `404` | **External e-ink panel** is off |
| `429` | Too many attempts, wait 15 minutes (also in `Retry-After`) |

The frame needs a few seconds to draw the new page, so you might get the old one if you fetch it right away. (Not every press changes the page either)

> [!NOTE]
> If the frame is reachable from the internet, use HTTPS [behind a reverse proxy](../operations.md#behind-a-reverse-proxy) to protect your password.

## JSON endpoints (collage.json and frame.json)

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

- `number` - the bird's number when [**Numbered key**](../display.md#labels) is enabled, otherwise `null`
- `names` - the primary language first, then the second (if set and different)
- `scientific_name` - the same in every language (you can use this as an ID)
- `new` - `true` if first heard in the last 24 hours
- `credit` - artwork source, or `null` if unknown (`url` can also be `null`)

The rest of the page:

- `perch` - only included if not showing birds, otherwise `null`
- `border` - the border, or `null` if not configured

## Status (status.json)

The frame's status (currently only the [headers](#headers) from each client)

```json
{
  "clients": [
    {
      "name": "kitchen",
      "address": "192.168.1.40",
      "seen": "2026-12-22T22:15:03+01:00",
      "report": {"battery": "3.92"}
    }
  ]
}
```

- `name` - `null` if not sent
- `address` - the client's IP address
- `seen` - last time it sent any headers (Clients that stop stay in the list)
- `report` - other headers, as text (e.g. `Fugleramme-Client-Last-Error` becomes `last_error`)

> [!NOTE]
> Only the last 10 clients are kept, and restarting the frame clears them.

If the admin page requires sign-in, use the admin password (any username works). Errors are the same as for [`/press`](#buttons). [Your own domain name](../troubleshooting.md#the-admin-page-does-not-work-on-your-own-domain-name) only works with sign-in turned on.

```bash
curl -u 'admin:<admin password>' http://<host>.local:8080/status.json
```

<details markdown="1">
<summary>Example: show battery level in Home Assistant</summary>

```yaml
sensor:
  - platform: rest
    name: Kitchen battery
    resource: http://<ip address>:8080/status.json
    authentication: basic # this and the next two only if the admin page requires sign-in
    username: admin
    password: '<admin password>'
    scan_interval: 300
    device_class: voltage
    state_class: measurement
    unit_of_measurement: V
    value_template: >
      {{ value_json.clients | selectattr('name', 'eq', 'kitchen')
         | map(attribute='report.battery') | first | default(none) }}
```

</details>

## E6 file format

This isn't an official standard. It's a small header followed by the actual pixels, so a microcontroller can send them straight to the panel. Check that the header matches your panel before you draw anything.

<details markdown="1">
<summary>Header and pixels</summary>

The header is 20 bytes, little-endian:

| Offset | Size | Field |
| --- | --- | --- |
| 0 | 4 | `E6F1` |
| 4 | 2 | Version, `1` |
| 6 | 1 | Encoding, `1` (the colour codes below) |
| 7 | 1 | Poll minutes, from **Panel refresh** (`0` is **As soon as it changes**) |
| 8 | 2 | Width |
| 10 | 2 | Height |
| 12 | 4 | Length of the pixels |
| 16 | 4 | CRC-32 of the pixels |

A `304` has no poll minutes, so keep the last value.

The pixels follow, two to a byte with the left one in the high half: black `0`, white `1`, yellow `2`, red `3`, blue `5`, green `6`. They're in the order the panel's controllers read them, top to bottom:

| Panel | Width × height | Length | Order |
| --- | --- | --- | --- |
| 7.3" | 800 × 480 | 192000 | Row by row |
| 7.5" | 1024 × 600 | 307200 | Row by row, 256 bytes for the left controller, then 256 for the right |
| 13.3" | 1200 × 1600 | 960000 | The left half of every row for the first controller (480000 bytes), then the right halves for the second |

</details>
