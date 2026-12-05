# Hacking on the bird watcher

Notes for the agent or developer who changes the ESP32 sketch or the
Pi setup. The user-facing picture is in `README.md` next to this.

## Toolchain

- `arduino-cli`, no Arduino IDE, no PlatformIO. The sketch is a plain
  `.ino` project and compiles as one.
- Verified combination: core `esp32:esp32@3.3.12`,
  `GFX Library for Arduino@1.7.0`, `PNGdec@1.1.6`. The reference
  `sd-card/Doku/MQTT2TFT/readme.md` was tested with 3.3.10 and GFX
  1.6.6 - if the display ever misbehaves after an update, that
  version gap is the first suspect.
- The FQBN that builds, exactly:

  ```
  esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,CDCOnBoot=default
  ```

  The option is `CDCOnBoot`, not `USBCDC` - the latter does not exist
  and arduino-cli rejects the whole FQBN.
- Port access: the account needs to be in `dialout`. In an agent or
  service session that did not inherit the group after a
  `usermod -aG dialout`, wrap commands in `sg dialout -c '...'`.
- After every upload the board keeps running the old app: the upload's
  RTS reset does not restart it. Pulse DTR/RTS with pyserial or
  power-cycle. A fresh sketch that never shows up in the serial log:
  suspect a stale `~/.cache/arduino/sketches/` build first.

## PNGdec, three things that will bite

- **The buffer patch is mandatory.** In
  `~/Arduino/libraries/PNGdec/src/PNGdec.h`,
  `PNG_MAX_BUFFERED_PIXELS` must cover the 1152 px wide page:
  `((1152*4 + 1)*2)`. A fresh library install ships 320 and wide PNGs
  then fail with error 2. `SystemTools::preCheck` prints the required
  value when it is wrong.
- **`getLineAsRGB565` must get `0x0FFFFFFF` as the background
  parameter.** `0xFFFFFFFF` makes PNGdec 1.1.6 crash (Guru Meditation)
  on certain RGBA PNGs. The comment in `drawPngLine` records it.
- **Vertical mapping must match the horizontal one.** The page is
  1152x720 and the panel 800x480. `drawPngLine` resamples each line
  1152 -> 800 and maps source rows with the same 800/1152 factor.
  Resampling horizontally but mapping rows 1:1 distorts the page and
  runs the bottom ~30 % off the screen - that bug shipped once, so
  never touch one axis without the other.

## The fetch loop

- `HTTPClient` reports a 304 as `GET()` returning 304 with
  `getSize()` -1, so the loop is `if (code == 304) return;`.
- `http.header("ETag")` is empty unless
  `http.collectHeaders({"ETag"}, 1)` runs before `begin()`.
- `http.getStream()` returns a reference; use `getStreamPtr()` for a
  pointer. `Stream::read(buf, len)` does not exist on it; use
  `NetworkClient::read(uint8_t*, size_t)`.
- The ETag lives only in RAM, so the first fetch after every boot is
  always a 200. That is deliberate: a `/collage.png` truncated by a
  power cut then heals itself on the next boot.
- `fetchCollage()` logs around every GET (`GET <url>`, `code=`,
  `gespeichert:`). A fetch once hung in complete silence and the log
  could not show where; keep those lines when refactoring.
- The ESP32-S3 is 2.4 GHz only: it must join the router's 2.4 GHz
  band, not its 5 GHz SSID.
- The Pi is found by name (`FRAME_HOST`), so the router's lease is
  important: swapping the Pi board changes the MAC and silently
  breaks it. The fix lives in the README's install steps.

## The Pi side

- fugleramme stays read-only towards BirdNET-Go: the API on `/api/v2`
  is the interface, never its database (`.agents/detector.md`).
  Anything that edits detections belongs to BirdNET-Go, and the
  deletion recipe in `README.md` is how its own API does it.
- Every write to BirdNET-Go - PATCH and DELETE alike - needs its CSRF
  token, even with no password set. The recipe is in
  `pi-deployment-helper.md`; without it the answer is a 403 with an
  empty body, not a 401.
- The Pi runs web-only: no Inky attached, the kiosk takes its shape
  from the Aspect/Resolution admin settings. Do not "fix" anything
  that assumes a panel.
- Credentials never belong in a commit: the real WiFi password lives
  only on the SD card's `config.ini`; the copy in `FrameTFT/config.ini`
  here is a placeholder.