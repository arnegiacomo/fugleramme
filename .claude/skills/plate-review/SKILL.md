---
name: plate-review
description: Cut a bird out of a scanned public-domain plate for a fugleramme style folder, and build the local review page that toggles each scan against the finished plate. Use when adding or recutting classic artwork for fugleramme, when a maintainer reports blending or outline faults on a plate, or when the user asks to review plates before a PR.
---

# Plate review

The deliverable is a plate the user has looked at. Cut, build the review page, let the user
pass or fail each bird, fix what failed, and only then hand over for commit. Never skip the
review because a contact sheet looked fine: every fault below was invisible at that size.

The scripts are `tools/platereview/` in the repo, with a README covering the same ground for
a person rather than an agent. Run them with a Python that can import `fugleramme`
(`uv run python tools/platereview/plate.py ...`); `build.py` renders through the frame's own
paper code.

`docs/adding-artwork.md` says how the plate should look, from "Cut out the bird" to "Compare to
original". Read it before cutting: it is the only copy of those rules.

## Workflow

Before the first cut, check that the species has a body mass, or the plate cannot ship
(`.agents/artwork.md`). If the drawing runs close to the book's fold, see "At the book's fold".

1. **Crop.** Write `<bird>/spec.json` with `scan`, `box` (scan px), `paper_min` (232 suits
   the Audubon scans) and `seed` (a point inside the bird, crop px). `plate.py crop spec.json`
   writes `crop.png` and a gridded overview. `plate.py zoom spec.json x0,y0,x1,y1 crop.png name [step]`
   gives gridded close-ups for reading coordinates. Leave about 150 scan px round the drawing:
   the halo is drawn inside the crop, and a tight `box` cuts it off flat.
   When the user wants to see the crop first, list the birds in `<review>/crops.json` (`id`,
   `name`, `spec`, and `url` - the full-resolution scan file - when `scan` is not on disk yet)
   and run `crops.py <review> [ids]`. It downloads a missing scan to the spec's `scan` path
   and writes `crops.js`; the page is `crop.html`. The user drags the box where it belongs
   and pastes "Copy crop notes" back, one line a crop: `ACCEPT`, `NEEDS WORK` or `SKIP`, the
   `box` to use, the `seed` re-expressed for a moved box, and their note. Specs on the same
   `scan` are candidates on one page: `SKIP` drops a candidate, and a `NEW` line is a crop
   the user drew that needs a spec. Put the boxes and seeds in the specs and rebuild until
   every crop is accepted or skipped, then crop.
2. **Decide what is bird and what is scenery, before cutting anything.** Read the *scan*,
   zoomed. A feature's identity is not readable from the cut-out or a thumbnail, and getting
   this wrong in either direction wastes a whole round. Plumes have barbs along their length
   and attach to the body; blades and stems are smooth, tapered, and cross the bird. Colour
   helps - on the Audubon scans grass is pale green and plumes are white.
3. **Cut.** Add what the bird needs, all in crop px:
   - `remove`: polygons over branches and neighbours to drop.
   - `discs`: `[x, y, r]` plugs that keep a pale branch sealed at the cut. A bare disc looks like
     a cap, so shape the `remove` polygon along the grain as well, or use `fade`.
   - `fade`: `[polygon, px]`, fades the edge inside the polygon over about `2*px`.
   - `keep`: polygons the paper fill must not enter. Trace them along the drawn outline of white
     plumage before the first cut of any pale bird.
   - `balance`: the scan's paper colour, `[r, g, b]`. `cut` measures it round the bird, corrects
     a yellowed scan by itself and prints what it did. Set it only when that reads wrong. The
     thresholds see the raw scan, so on yellow paper `paper_min` and `paper_clean` have to lie
     below its blue.
   - `gaps`: seeds in enclosed paper (between legs and perch) to tone to the page.
   - `outline`: a hand-traced edge, only for a bird on painted ground or a halftone plate. On
     painted ground, follow it with `snap.py spec.json <ymin>`, which pulls the trace onto the
     inked edge and keeps the original as `outline_traced`. Check the result with `overlay.py`.
   - `paper_clean` (default 241), `seal`, `regrow`: see Faults.
   `plate.py cut spec.json` writes `cut.png` and `check.jpg` on a loud ground. Then check that no
   opaque pixel of `cut.png` lies on the crop's border: the halo ends in a flat line there, and the
   review page does not flag it. Make the `box` bigger and crop again; that moves every coordinate
   in the spec, and rescales them when the crop is over 2400 px. Where the scan itself ends, pad it
   with its own paper colour, not with halo tone: that is darker than `paper_min`, so the cutter
   takes the padding for part of the bird.
4. **Finish.** `finish.py cut.png final.png` crops, downscales to 1200 px in floating point and sets
   the soft edge to the exact halo tone. A faded scan's bird is deepened to match the shipped
   plates; it prints how much (`graded 0%` leaves the cut alone). A bird that is too strong is left
   for the user to judge. Before the user sees it, run `finish.py final.png <scratch>.png` for the
   `ink` it prints, the luma of the darkest ink, and delete the scratch file. Three in four shipped
   plates are at 30 or under and nine in ten at 40 or under. One well above that probably looks
   washed out beside them, unless the bird itself is white or pale grey: compare it with a shipped
   plate of a similar bird. Hand `final.png` to `tools/add_bird.py`, never `cut.png`. Mention a
   colour correction in the PR.
5. **Add**, once the user has passed the plate in step 6. `tools/add_bird.py final.png --style
   classic --key <key> --source <name> --url <plate page> --pose <pose> --preview <png>`. Take
   the key from `fugleramme.names.normalize`, not from the BirdNET label. The pose is what
   `final.png` has drawn under the bird - `branch`, `ground`, `flight` or `water` - by the rule
   in `.agents/artwork.md`; choose it yourself, the tool stops without one. Add `--no-box`, or it
   opens the box editor (`tools/bird_box.py`) and waits; open that only when the user asks for
   it. `--no-box` still runs the bird detector and saves the box it proposes, printed as the
   filename and four numbers. A proposal can be loose, so look at it on the plate and correct the
   numbers in the style's `geometry.json`. No such line means it found no bird: the plate has no
   box, the tests refuse it, and you write the entry yourself, like the others there. If the
   detector is not on the machine, the tool asks to download 2 GB after it has written the plate,
   and stops there without a terminal. Pass `--no-detect` from the start in that case. `uv run
   tools/bird_boxes.py <plate>` prints the missing proposal as JSON later, but downloads the 2 GB
   without asking. If an add stopped, look at `git status` before you run it again, or the bird
   can get a second plate. With the plate and its manifest entry there, only the box is missing;
   a plate without an entry has to be removed first. Do not use `--species` from a script: it
   opens a picker and waits. To replace a plate, remove the file and add again: the tool gives
   the first free name, so check that it is the one you removed. That also replaces its box,
   which may be set by hand: copy the old one out before you remove the file, as
   `.agents/artwork.md` says. If the manifest entry already exists, check `git diff` afterwards
   and restore it if only the URL changed and the scan is still the same one.
6. **Review.** List the plates in `<review>/plates.json` (`id`, `name`, `pr`, `plate`, `scan`,
   `cut`; `plate` is `final.png` until it is added) and run `build.py <review> [ids]`, which writes
   `birds.js` and `img/`. The page warns that a plate has no bird box until it is added. The page is
   `tools/platereview/index.html`, checked in and never generated; `review.sh` serves the folder.
   Use it: opened straight from disk, Chrome shows the page but leaves mode 4 empty. The user
   toggles scan against plate, reads the zooms, marks Pass or Needs work, and pastes "Copy review
   notes" back.
   Mode 3: red is flat paper where the bird should be; magenta is the dotted ring. Red between
   legs and a perch is a declared gap and fine. On a bird cut from painted ground, red along
   the traced edge is a false alarm.
   Mode 4 compares the scan with what the plate shows: opaque, and not halo tone. Blue is drawn ink
   the plate no longer shows: grass, a branch, a neighbour, or anything the halo painted over. Red
   is a pixel the plate shows that the scan never drew on: scan paper left inside the cut, such as a
   gap between legs and perch that still needs a `gaps` seed. A declared gap is halo tone and stays
   grey here. The slider sets how dark counts as drawn; pale plumage speckles red as you raise it,
   so move the slider before calling red a fault. When the user says a line is missing, look here or
   compare `scan.png` with `plate.png` in `img/<id>/`. Do not judge by alpha alone: the halo is
   opaque, so it can cover a faint outline in a place the alpha says was kept.
   Mode 5 is that same RGBA plate on `check.jpg`'s blue ground: the halo shows as a band,
   so its width and evenness are read there.
7. **Fix and rebuild** until the user passes every plate. Each time a cut changes, also one you are
   about to send back, run `finish.py` and then `build.py`: the user reviews the page, and it shows
   the last build. For a plate that was already added, first set `plate` in `plates.json` back to
   `final.png`, or the page keeps showing the old one. `finish.py` writes `final.png` anew and
   `plate.py crop` writes `crop.png` anew, so repeat what you did to those files by hand. Verdicts
   live in the browser and survive a rebuild, so tell the user which birds changed. **Look at the
   whole preview after every re-cut**, not only the region you edited - a heron once lost both legs
   while every crop being checked looked right. Fix only what is marked, and compare that spot with
   the scan before saying it is fixed. Do not commit a plate before the user has passed it.

## Faults this process exists to catch

- **A severed leg, tail or bill.** The cutter keeps only the piece containing `seed`, so a
  spec edit that cuts a thin structure off the body deletes it silently. `cut` prints the
  bird's pixel count and warns `! N px not connected to the seed`; record the count of a cut
  you trust and compare after every edit. A large drop means something came off. Do not edit
  an `outline` by index arithmetic - use `overlay.py` and edit with the shape visible, or
  extend the boundary outward only.
- **Paper fill leaking into pale plumage.** A bill, belly or white tail feather is lighter
  than `paper_min`, and its outline is often faint or dotted. The cutter therefore lets the
  outside in only through clean paper (`paper_clean`), seals openings narrower than `seal`,
  and lets the fill back into clean paper for `regrow` px. A scan whose paper is darker near
  the page edge needs a lower `paper_clean`; a narrow gape or toe gap left scan-white needs
  a larger `regrow`. For a pale bird, draw `keep` polygons first.
- **The dotted ring.** An off colour in the soft edge prints as dots round the bird, since the
  frame draws anything over alpha 24. `finish.py` sets that edge to the halo tone.
  `ringscan.py *.webp` counts the damage; shipped plates must read 0.
- **Loose hand traces.** Pink ground fringes and clipped ink on a bird cut from scenery.
  Use `snap.py`; do not try to remove ground by colour, claws are the same brown.

- **A notch or a bump in the bird's outline.** The cut line is in the wrong place. Move it onto
  the drawn edge, never add feathers or ink.
- **A cut branch or stem.** A flat end or a perfect half circle looks clipped. See "Ending a branch
  or stem".
- **A tint removed by colour.** A threshold cannot tell a tint from the pale stems and leaves on it,
  and leaves them ragged. Divide `crop.png` by a smoothed estimate of the tint, sampled clear of the
  strokes, and multiply by the halo tone: the tint lands on the halo tone and the strokes keep their
  soft edges. On a yellowed scan, first multiply the whole crop, bird included, by the halo tone
  over the scan's paper colour, and take any `balance` out of the spec. Without that the bird stays
  yellow: after the division `cut` finds the paper right and corrects nothing. Leave out the bird,
  and any stem, leaf or ground printed in nearly the tint's own tone, since dividing bleaches them.
  Mask them along the drawn edge: a looser mask leaves a rim of tint. `cut` reads `crop.png`, so
  save the untouched crop under another name first and give that as `scan` in `plates.json`, or the
  review cannot show what the division took. Then set `paper_min` and `paper_clean` to about 215,
  below the halo tone's blue (229), or the cutter keeps the whole background.
- **Scenery stripped of its colour.** The wash on a hill, a rock or a shore is how it is painted, and
  without it only pencil lines are left. Keep the scan's own pixels there and remove only the plain
  sky or mist round it. If the scenery then ends too hard, let the sky fade out gradually from it.
- **A sky or tint that has to stay.** Fade its outer edge into the paper, so it does not end in a
  line.
- **An edge that follows printing dots.** On a halftone plate (Fuertes, Bird-Lore) a threshold
  follows the dots and comes out jagged. Trace a smooth `outline` just outside the ink, without
  `snap.py`, which pulls it back onto the dots. Give the same polygon as `keep`, or the paper fill
  runs in past the trace, and set `balance` to the scan's paper colour, so the strip inside the
  trace matches the halo. For enclosed paper, trace a `remove` polygon and put a `gaps` seed in it.
  Drop the slivers of colour printed out of register.
- **A hard edge.** On printed plates the outline can go straight from dark ink to paper. Fade the
  outer 2-3 px of the finished plate towards the halo tone, measured from the paper outside the
  bird, not from the paper between printing dots. Do not blur it, and skip thin parts like claws and
  bills.

## Ending a branch or stem

Judge each one on the page. Keep the artist's own end where there is one. Where there is none, these
have worked:

- **A thick branch or trunk**: cut unevenly along the grain, a little rounded, with a short fade over
  the last few px. A longer fade can work too.
- **A thin stem, a reed or grass**: let its own ink fade to the halo tone along its length, over about
  25 px of the finished plate, with no rounded end. A leaf in the fading stretch turns into a smudge,
  so take it off whole or end the stem past it.
- **Something you removed lay across it** (another bird, a leaf): keep all of it up to that thing's
  outline, end it along that line, and soften the last few px.
- **The edge of the page cuts it**: complete it from another copy of the book if one shows the rest
  (see "At the book's fold"). Otherwise a fade again, up to about 75 px on long blades and reeds,
  but never on the bird's own bill or feathers: end those at the page edge, with only the last few
  px rounded and softened.
- **It meets the bird**: keep it all the way to the bird, or remove it and let the cut follow the
  bird's outline. A stub on the bird looks like a fault.

If the end still looks wrong, keeping more of the branch usually helps more than reshaping the end.
These lengths are px of the finished plate, while `spec.json` is in crop px: 25 px on the plate is
about 50 when the drawing fills a 2400 px crop. Along a stem no wider than twice its `px`, `fade`
runs about 5 times that `px`: 10 gives those 50 on a stem up to 20 px wide. A wider one keeps a dark
core, so raise `px`. Let the polygon run at least 4 times `px` past the tip and both sides, or a
pale stump stays. If two ends both look fine, show the user both.

## At the book's fold

A page can curl down into the fold, as in the Kansas scans of Gould's *Birds of Australia*. What is
drawn near it is then squashed, not only hidden, and a head or bill flattened that way still looks
like a plausible drawing, so the plate's own scan never shows the fault. Compare it with a scan of
another copy of the book before cutting, and tell the user if you find none.

If the shape differs or a part is hidden, rebuild that part from the other copy, matched to the
colour of yours. Line the two up on the flat part of the page, and never bend the good copy to fit
the squashed one. Keep the untouched crop for `scan` here too. Say so in the PR. The other scan's
licence has to work too, and its library is named in the work's `ATTRIBUTION.md` entry. Where only a
few px are hidden, take just the shape from the other copy and rebuild the part with strokes cloned
from your own scan.

## Occlusion is an outcome, not a fault

Where the artist painted a leaf, a stem or another bird in front of the subject, that edge is
genuinely hidden, and removing the obstruction leaves an edge along that object's own outline. The
alternative is inventing linework the artist never drew, which is worse. Say so in the PR: an
undisclosed edge reads as a cutting defect.

## Delegating a cut

Give a cut to a strong model: cheaper ones have damaged edges and white tails and reported them
as fixed. Tell a cutting agent to **report the bird's pixel count** and **save a compare image**
of its `final.png` beside the scan on a solid ground. Its own report describes what it meant to
do, not what it made, so look at every compare before relaying anything. Tell it to read the
image rather than hunt for pixel thresholds; agents burn long runs that way. If it downloads
anything, tell it to send a generic User-Agent, with no email address, name or other personal data.

## The PR

Describe any retouching, colour correction and hidden edge. Keep the text short, with a preview of
every bird. Repairing damage follows `CONTRIBUTING.md`.
