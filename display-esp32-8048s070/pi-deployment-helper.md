# Bird watcher Pi - deployment helper

Facts about this deployment that a fresh install is not told. The
setup steps live in `README.md`; this is what an agent or developer
needs on top of them.

## The mic and BirdNET-Go's API

- The mic is a Logitech C920 webcam: ALSA card alias `C920`, stable
  id `usb-id:046d:08e5:AF21D91F` (same board and port twice, but
  re-check with `GET :8090/api/v2/system/audio/devices` - use its
  `stableId`, not the volatile `id`).
- **A fresh BirdNET-Go container starts with no audio source.** Its
  log says "starting without active audio sources" and it classifies
  nothing. Attach the mic live, no restart:

  ```bash
  PATCH :8090/api/v2/settings/realtime
  {"audio": {"sources": [{"name": "C920", "device": "usb-id:046d:08e5:AF21D91F"}]}}
  ```

  `GET :8090/api/v2/system/audio/active` answering `active: true`
  on the device confirms capture.
- **Every write to BirdNET-Go needs its CSRF token** (PATCH and
  DELETE alike, not only the DELETE the README documents): GET any
  endpoint once with a curl cookie jar, send the `csrf` cookie back
  with an `X-CSRF-Token` header carrying the same value. Without it
  a PATCH answers 403 with an empty body.
- BirdNET-Go's settings live inside the container, at
  `/config/config.yaml`, not in the frame's `detector/data`.

## The frame's settings

- They live in `~/fugleramme/detector/data/settings.json`, flat JSON,
  unknown keys ignored, missing ones defaulted. The store reloads the
  file on change - editing it by hand needs no restart, unlike a
  systemd unit change.
- The values this display wants are listed in the README's install
  steps. `detector/data` is BirdNET-Go's data directory as well,
  which is why the frame's settings sit beside its database.

## Decisions taken

- **The admin is left open, no password** (`require_sign_in` off).
  A deliberate choice on both boards, not an oversight - do not
  "fix" it.
- Timezone stays `Europe/Berlin` (`TZ` in `detector/.env`); the
  owner is in Germany.
- USB gadget mode is declined: SSH comes over the network, and a Pi 5
  would need a manual EEPROM update first anyway.
- Auto-update stays off; the admin's System tab toggles it.
- The location is close to Kiel: latitude 54.356, longitude 10.084,
  which gives 125 range-filtered species. A wrong position lies the
  same way: the template default (5.32, 60.39, open Norwegian Sea)
  silently narrowed it to 212, and a swapped pair opened it to 300.