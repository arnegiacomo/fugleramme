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

`docs/adding-artwork.md` says how the plate should look, from "One species per image" to "Compare
to original". Read it before cutting: it is the only copy of those rules.

## Workflow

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
   - `outline`: a hand-traced edge, only for a bird on painted ground. Follow it with
     `snap.py spec.json <ymin>`, which pulls the trace onto the inked edge and keeps the
     original as `outline_traced`. Check the result with `overlay.py`.
   - `paper_clean` (default 241), `seal`, `regrow`: see Faults.
   `plate.py cut spec.json` writes `cut.png` and `check.jpg` on a loud ground.
4. **Finish.** `finish.py cut.png final.png` crops, downscales to 1200 px in floating point
   and sets the soft edge to the exact halo tone. A faded scan's bird is deepened to match
   the shipped plates; it prints how much (`graded 0%` leaves the cut alone). A bird that is
   too strong is left for the user to judge. Hand `final.png` to `tools/add_bird.py`, never
   `cut.png`. Mention a colour correction in the PR.
5. **Add.** `tools/add_bird.py final.png --style classic --key <key> --source <name> --url <plate page> --pose <pose> --preview <png>`.
   Take the key from `fugleramme.names.normalize`, not from the BirdNET label. The pose is
   what `final.png` has drawn under the bird - `branch`, `ground`, `flight` or `water` - by
   the rule in `.agents/artwork.md`; choose it yourself, the tool stops without one. Add `--no-box`,
   or it opens the box editor and waits; the box is set with `tools/bird_box.py`. To replace a
   plate, remove the file and add again: the tool gives the first free name. If the manifest
   entry already exists, check `git diff` afterwards and restore it if only the URL changed.
6. **Review.** List the plates in `<review>/plates.json` (`id`, `name`, `pr`, `plate`, `scan`,
   `cut`) and run `build.py <review> [ids]`, which writes `birds.js` and `img/`. The page is
   `tools/platereview/index.html`, checked in and never generated; `review.sh` serves a folder
   for a browser that refuses `file://`. The user toggles scan against plate, reads the zooms,
   marks Pass or Needs work, and pastes "Copy review notes" back.
   Mode 3: red is flat paper where the bird should be; magenta is the dotted ring. Red between
   legs and a perch is a declared gap and fine. On a bird cut from painted ground, red along
   the traced edge is a false alarm.
   Mode 4 compares the scan with the shipped plate's alpha. Blue is drawn ink the plate no
   longer shows: grass, a branch, a neighbour, or anything the halo painted over. Red is a
   pixel the plate shows that the scan never drew on: a hole, or a declared gap. The slider
   sets how dark counts as drawn; pale plumage speckles red as you raise it, so move the
   slider before calling red a fault.
   Mode 5 is that same RGBA plate on `check.jpg`'s blue ground: the halo shows as a band,
   so its width and evenness are read there.
7. **Fix and rebuild** until the user passes every plate. Verdicts live in the browser and
   survive a rebuild, so tell the user which birds changed. **Look at the whole preview after
   every re-cut**, not only the region you edited - a heron once lost both legs while every
   crop being checked looked right. Fix only what is marked, and compare that spot with the scan
   before saying it is fixed. Do not add or commit a plate before the user has passed it.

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
- **A cut branch.** A flat end or a perfect half circle looks clipped. Keep the artist's own end
  where there is one, otherwise cut unevenly along the grain, a little rounded, with a fade.
- **A sky or tint that has to stay.** Fade its outer edge into the paper, so it does not end in a
  line.
- **A hard edge.** On printed plates the outline can go straight from dark ink to paper. Fade the
  outer 2-3 px towards the halo tone. Do not blur it, and skip thin parts like claws and bills.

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
image rather than hunt for pixel thresholds; agents burn long runs that way.

## The PR

Describe any retouching, colour correction and hidden edge. Keep the text short, with a preview of
every bird. Repairing damage follows `CONTRIBUTING.md`.
