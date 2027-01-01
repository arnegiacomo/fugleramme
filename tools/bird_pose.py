"""Set the pose of a style's birds, one plate at a time, in the browser.

A pose says what the plate has drawn under the bird - a branch, the ground, water
or nothing - which is what placing ground birds low and flying birds high would
need to know (#437). It is the lowest thing on the plate, so one look at the
bottom settles it, and one key records it and brings up the next plate.

Usage:
    uv run python tools/bird_pose.py --missing
    uv run python tools/bird_pose.py assets/artwork/classic/birds/strix-aluco.webp
    uv run python tools/bird_pose.py --only ~/Desktop/wrong.txt
    uv run python tools/bird_pose.py --style ~/my-style --port 8090

The queue is named the way `tools/bird_box.py` names it: plates on the command
line, `--only` for a file of them, or the whole style, which comes artist by artist
so similar plates sit together. `--missing` keeps only the ones with no pose yet.
Every key saves to the style's manifest, so Ctrl-C is the way out and `--missing`
picks up where you stopped.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from bird_box import (
    ARTWORK,
    DEFAULT_PORT,
    HOST,
    HTML,
    JSON,
    PNG,
    TEXT,
    lookup,
    named,
    plate_png,
    style_of,
)

from fugleramme.names import BIRDS, MANIFEST, POSES, artwork_in

log = logging.getLogger(__name__)

Listed = dict[str, dict[str, str]]

# A key is a read-modify-write of the whole manifest, and the server answers each
# request on its own thread: two quick keys would otherwise lose the first.
_writing = threading.Lock()


def listed_in(style: Path) -> Listed:
    """The style's manifest as it is on disk, read fresh: this tool writes it, and
    `add_bird` may write it beside this one."""
    path = style / MANIFEST
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def saved_pose(listed: Listed, name: str) -> str:
    """The pose on record, or "" - which is also what a misspelt one counts as, so
    `--missing` brings it back up."""
    pose = listed.get(f"{BIRDS}/{name}", {}).get("pose", "")
    return pose if pose in POSES else ""


def save_pose(style: Path, name: str, pose: str) -> None:
    """Write one plate's pose, or drop it for "", leaving the rest of its entry and
    the file's layout as `add_bird.record` wrote them."""
    key = f"{BIRDS}/{name}"
    path = style / MANIFEST
    with _writing:
        listed = listed_in(style)
        rest = {field: text for field, text in listed.get(key, {}).items() if field != "pose"}
        entry = {**rest, "pose": pose} if pose else rest
        others = {other: value for other, value in listed.items() if other != key}
        tmp = path.with_suffix(".tmp")
        kept = {**others, key: entry} if entry else others
        text = json.dumps(kept, indent=2, sort_keys=True, ensure_ascii=False)
        tmp.write_text(text + "\n", encoding="utf-8")
        os.replace(tmp, path)
    # Every key saves itself, so the terminal is the only record of what changed.
    print(f"  {name}  {pose or '-'}")


def queue(style: Path, given: list[str], only: Path | None, missing: bool) -> list[Path]:
    """The plates to work through: the ones named, in the order given, or the whole
    style by artist - narrowed to those with no pose if asked."""
    birds = style / BIRDS
    listed = listed_in(style)
    if given:
        plates = lookup(birds, given)
    elif only is not None:
        plates = named(birds, only)
    else:
        plates = sorted(artwork_in(birds), key=lambda path: (_source(listed, path.name), path.name))
    return [path for path in plates if not saved_pose(listed, path.name)] if missing else plates


def _source(listed: Listed, name: str) -> str:
    return listed.get(f"{BIRDS}/{name}", {}).get("source", "")


def listing(style: Path, plates: list[Path]) -> dict[str, object]:
    """The poses there are to choose from, and the queue with what each plate has."""
    listed = listed_in(style)
    return {
        "poses": POSES,
        "plates": [
            {
                "name": path.name,
                "source": _source(listed, path.name),
                "pose": saved_pose(listed, path.name),
            }
            for path in plates
        ],
    }


def make_handler(style: Path, plates: list[Path]) -> type[BaseHTTPRequestHandler]:
    queued = {path.name for path in plates}  # also stops a request naming a path of its own

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            log.debug("%s %s", self.address_string(), fmt % args)

        def _send(self, status: int, body: bytes, content_type: str, cache: str = "no-store"):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache)
            self.end_headers()
            self.wfile.write(body)

        def _route(self) -> tuple[str, str]:
            route, _, name = urlparse(self.path).path.strip("/").partition("/")
            return route, unquote(name)

        def do_GET(self):
            route, name = self._route()
            if route == "":
                self._send(200, PAGE.encode(), HTML)
                return
            if route == "plates":
                self._send(200, json.dumps(listing(style, plates)).encode(), JSON)
                return
            if route != "plate" or name not in queued:
                self._send(404, b"not found", TEXT)
                return
            # Cacheable, unlike the rest: the page fetches the plates ahead of the
            # one on screen, and the browser has to be allowed to keep them.
            self._send(200, plate_png(style, name), PNG, "private, max-age=600")

        def do_PUT(self):
            route, name = self._route()
            if route != "pose" or name not in queued:
                self._send(404, b"not found", TEXT)
                return
            length = int(self.headers.get("Content-Length", 0))
            pose = self.rfile.read(length).decode().strip()
            if pose and pose not in POSES:
                self._send(400, f"pose must be one of {', '.join(POSES)}".encode(), TEXT)
                return
            save_pose(style, name, pose)
            self._send(200, pose.encode(), TEXT)

    return Handler


def serve(style: Path, plates: list[Path], port: int = DEFAULT_PORT) -> None:
    """Run the page until Ctrl-C, with a browser pointed at it."""
    httpd = ThreadingHTTPServer((HOST, port), make_handler(style, plates))
    url = f"http://{HOST}:{port}/"
    print(f"{len(plates)} plates in {style.name}  -  {url}")
    webbrowser.open(url)  # the socket is listening already, so a race here only queues
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        httpd.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "plates", nargs="*", help="plates to pose, by path or filename; default the whole style"
    )
    parser.add_argument("--style", help="style folder to work in (default classic)")
    parser.add_argument(
        "--only", type=Path, help="file listing the plates to pose, one per line; - for stdin"
    )
    parser.add_argument(
        "--missing", action="store_true", help="only the plates that have no pose yet"
    )
    parser.add_argument(
        "--port", type=int, default=DEFAULT_PORT, help=f"port to serve on (default {DEFAULT_PORT})"
    )
    args = parser.parse_args()

    if args.plates and args.only:
        sys.exit("name the plates or give --only, not both")
    style = ARTWORK / style_of(args.plates, args.style)
    if not (style / BIRDS).is_dir():
        sys.exit(f"no such style: {style}")
    plates = queue(style, args.plates, args.only, args.missing)
    if not plates:
        sys.exit(f"no plates to pose in {style.name}")
    serve(style, plates, args.port)


PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>Bird poses</title>
<style>
  :root { color-scheme: light }
  body { margin: 0; height: 100vh; overflow: hidden; background: #e6e4df; color: #222;
         font: 15px/1.5 system-ui, -apple-system, sans-serif }
  /* One screenful: the plate scales to whatever room is left rather than the page growing. */
  main { display: grid; grid-template-columns: minmax(0, 1fr) 440px; gap: 24px; padding: 20px;
         height: 100vh; box-sizing: border-box }
  .plate { display: flex; align-items: center; justify-content: center; min-height: 0 }
  aside { min-height: 0; overflow-y: auto }
  h1 { font-size: 20px; margin: 0 }
  h2 { font-size: 14px; margin: 24px 0 6px; text-transform: none }
  #frame { display: inline-block; line-height: 0; background: #fcfbf9;
           box-shadow: 0 0 0 1px #c9c5bc; max-height: 100% }
  #art { display: block; max-height: calc(100vh - 40px); max-width: 100%;
         width: auto; height: auto }
  .bar { display: flex; align-items: baseline; gap: 12px; margin-bottom: 12px }
  .count { margin-left: auto; color: #6b6b6b; font-variant-numeric: tabular-nums }
  .state { margin-left: auto; display: inline-flex; align-items: center; gap: 6px;
           font-size: 13px; color: #6b6b6b; font-variant-numeric: tabular-nums }
  .state::before { content: ''; width: 7px; height: 7px; border-radius: 50%;
                   background: #5d9c61 }
  .state[data-s="unsaved"] { color: #96702a }
  .state[data-s="unsaved"]::before { background: #d3a03c }
  .state[data-s="saving"]::before { background: #9a968c }
  button { cursor: pointer; background: #fff; border: 1px solid #c9c5bc; border-radius: 5px;
           font: inherit; color: #222 }
  button:hover { background: #f4f2ee }
  button:active { background: #ebe8e2 }
  button kbd { background: #f0eee9; border-color: #d8d4cc; color: #6b6b6b }
  #poses { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-top: 18px }
  #poses button { display: flex; flex-direction: column; align-items: flex-start; gap: 4px;
                  padding: 10px; text-align: left }
  #poses b { font-size: 16px }
  #poses small { font-size: 12px; line-height: 1.35; color: #6b6b6b }
  #poses button.on { border-color: #c0392b; box-shadow: inset 0 0 0 1px #c0392b }
  .acts { display: flex; gap: 8px; margin: 14px 0 18px }
  .acts svg { width: 14px; height: 14px; stroke: #555; stroke-width: 1.6; fill: none;
              stroke-linecap: round; stroke-linejoin: round }
  .acts button { display: inline-flex; align-items: center; gap: 7px; padding: 6px 10px;
                 font-size: 13px }
  #finished { margin: 0 0 12px; padding: 8px 10px; background: #eef4ec;
              border: 1px solid #b9d3b5; border-radius: 5px }
  .help { color: #444 }
  .help ul { margin: 0; padding-left: 18px }
  .help li { margin: 4px 0 }
  kbd { background: #fff; border: 1px solid #bbb; border-bottom-width: 2px; border-radius: 3px;
        padding: 0 4px; font: 12px/1.4 ui-monospace, monospace }
</style>
<main>
  <section class="plate">
    <div id="frame"><img id="art" alt=""></div>
  </section>
  <aside>
    <div class="bar">
      <h1 id="name">loading</h1>
      <span class="count"><span id="at">0</span> / <span id="count">0</span>
        &middot; <span id="left">0</span> left</span>
    </div>
    <div class="bar"><span id="source"></span>
      <span class="state" id="state" data-s="saved">saved</span></div>
    <p id="finished" hidden>Every plate in this queue has a pose.</p>
    <div id="poses"></div>
    <div class="acts">
      <button data-do="prev">
        <svg viewBox="0 0 16 16"><path d="M10 3 5 8l5 5"/></svg>Previous <kbd>p</kbd></button>
      <button data-do="next">
        <svg viewBox="0 0 16 16"><path d="M6 3l5 5-5 5"/></svg>Skip <kbd>n</kbd></button>
      <button data-do="revert">
        <svg viewBox="0 0 16 16"><path d="M5.5 3 2.5 6l3 3"/><path d="M2.5 6h6a4 4 0 0 1 0 8H6"/>
        </svg>Revert <kbd>u</kbd></button>
    </div>
    <section class="help">
      <h2>Which pose</h2>
      <ul>
        <li>Look at the bottom of the plate, not at what the bird is doing.</li>
        <li>Two birds doing different things? The lowest thing on the plate decides.</li>
        <li>Standing in or beside water is ground. Water is only a bird afloat.</li>
        <li>A scene painted behind the bird, like a lake or a shoreline? The plate is
          ground, whatever the bird sits on.</li>
        <li>A standing bird with nothing drawn under it? Go by its feet: gripping is
          branch, flat is ground.</li>
      </ul>
      <h2>Controls</h2>
      <ul>
        <li><kbd>h</kbd><kbd>j</kbd><kbd>k</kbd><kbd>l</kbd> set the pose and bring up
          the next plate.</li>
        <li>Skip a plate <kbd>n</kbd> <kbd>w</kbd> <kbd>]</kbd>,
          back one <kbd>p</kbd> <kbd>b</kbd> <kbd>[</kbd>.</li>
        <li>Saves as you go. <kbd>u</kbd> puts the plate back to how it opened.</li>
      </ul>
    </section>
  </aside>
</main>
<script>
const KEYS = ['h', 'j', 'k', 'l'];  // one per pose, in the order the server lists them
const AHEAD = 2;  // plates fetched before they are asked for, so a key never waits on one
const art = document.getElementById('art');
const posesEl = document.getElementById('poses');
const stateEl = document.getElementById('state');

let plates = [];
let at = 0;
let opened = '';  // the pose this plate had on arrival, for revert
const byKey = {};

// Nothing here has a save button, so the state says so as it happens.
function state(name, text) {
  stateEl.dataset.s = name;
  stateEl.textContent = text;
}

function url(index) {
  return '/plate/' + encodeURIComponent(plates[(index + plates.length) % plates.length].name);
}

function draw() {
  const plate = plates[at];
  const left = plates.filter(each => !each.pose).length;
  document.getElementById('name').textContent = plate.name;
  document.getElementById('source').textContent = plate.source;
  document.getElementById('at').textContent = at + 1;
  document.getElementById('left').textContent = left;
  document.getElementById('finished').hidden = left > 0;
  for (const button of posesEl.children) {
    button.classList.toggle('on', button.dataset.pose === plate.pose);
  }
}

function show(index) {
  at = (index + plates.length) % plates.length;
  opened = plates[at].pose;
  art.src = url(at);
  for (let step = 1; step <= AHEAD; step++) new Image().src = url(at + step);
  draw();
}

function save(pose) {
  const plate = plates[at];
  plate.pose = pose;
  state('saving', 'saving');
  fetch('/pose/' + encodeURIComponent(plate.name), {method: 'PUT', body: pose})
    .then(response => { if (!response.ok) throw new Error(response.status); })
    .then(() => state('saved', 'saved ' + new Date().toLocaleTimeString()))
    .catch(() => state('unsaved', 'not saved: ' + plate.name));
}

function choose(pose) {
  save(pose);
  // On the last one there is nowhere to go: stay, and let the note say it is done.
  if (plates.some(each => !each.pose)) show(at + 1); else draw();
}

const ACTIONS = {
  next() { show(at + 1); },
  prev() { show(at - 1); },
  revert() { save(opened); draw(); },
};

function button(pose, hint, key) {
  const made = document.createElement('button');
  made.dataset.pose = pose;
  for (const [tag, text] of [['kbd', key], ['b', pose], ['small', hint]]) {
    made.appendChild(document.createElement(tag)).textContent = text;
  }
  // Blur, or the button keeps the focus and swallows the keys it is a twin of.
  made.addEventListener('click', () => { choose(pose); made.blur(); });
  return made;
}

for (const button of document.querySelectorAll('.acts button')) {
  button.addEventListener('click', () => { ACTIONS[button.dataset.do](); button.blur(); });
}

addEventListener('keydown', event => {
  // A held key would pose a run of plates, and cmd-l is the address bar, not water.
  if (event.repeat || event.metaKey || event.ctrlKey || event.altKey || !plates.length) return;
  if (byKey[event.key]) { choose(byKey[event.key]); return; }
  const action = {
    w: 'next', ']': 'next', n: 'next',
    b: 'prev', '[': 'prev', p: 'prev',
    u: 'revert', U: 'revert',
  }[event.key];
  if (action) ACTIONS[action]();
});

fetch('/plates').then(response => response.json()).then(listed => {
  plates = listed.plates;
  Object.entries(listed.poses).forEach(([pose, hint], index) => {
    byKey[KEYS[index]] = pose;
    posesEl.appendChild(button(pose, hint, KEYS[index]));
  });
  document.getElementById('count').textContent = plates.length;
  show(0);
});
</script>
</html>
"""

if __name__ == "__main__":
    main()
