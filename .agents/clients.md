# The clients

Covers what core owes the programs that show the page on other devices.

- They live in [fugleramme/clients](https://github.com/fugleramme/clients), a community repo under the fugleramme org. The `@fugleramme/maintainers` team maintains it together, and anyone who brings a working client for new hardware joins it. The people who own a board look after its folder.
- The contract is `/frame.e6`, `/frame.png`, `/frame.json`, `/press`, `/collage.png` and `/collage.json`, with their response headers, as `docs/screens.md` documents them. Each `.json` lists the birds, the perch and the border on the `.png` of the same name, and `/frame.json` also answers for an Inky alone, where `/frame.png` is a 404. `/collage.png` promises no size: it is whatever the web view is set to. Nothing else is promised to a client: not `/state`, not any query parameter a client adds.
- Programs outside this repo read the JSON, and nobody can update them with the frame. A field may be added, never renamed, removed or given another meaning, and there is no version number. It holds only what describes the picture: detections, counts and confidence are BirdNET-Go's API.
- The frame only answers, it never sends: no MQTT and no webhooks in core. A program that wants to push polls the JSON and forwards it.
- A PR that breaks a promised endpoint tags `@fugleramme/maintainers`.
- A bug in a client program, or a PR adding one, belongs in the clients repo: point it there. A bug in the promised endpoints stays here.
- `examples/inky` is the one client core keeps, since it runs on the hardware this repo is tested on. Its installer is curl'd from core's `main`.
