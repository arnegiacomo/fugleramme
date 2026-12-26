# How to review here

Say what a frame's owner, a contributor or the maintainer would run into, and give the fix. One or two sentences per comment. Raise everything on the first pass. The same fault in several places, or on several plates, is one comment that lists them. A comment about the title goes in the summary. In an artwork PR, a fault with an exact fix gets its own comment on the line, with the fix as a suggestion, and all questions go together in one comment.

Read the issue the PR closes, the issues that one links, and the PR's own comments first. Do not raise what they settled.

## Blocking or non-blocking

Start the text of each comment, after its title, with one of the two words. Blocking is P0 or P1, non-blocking is P2. It is blocking when:

- there is a real bug, with its consequence named
- a frame that updates itself would break or lose its settings
- a program outside this repo that reads the frame would break
- a test would pass without the fix, or could touch the machine it runs on
- it breaks a rule in `config.json` with the severity `high`

Everything else is non-blocking: style, naming, a simpler way to write it, a missing line in the docs. Still raise it, but never write that it must be fixed before merging. The code style in `AGENTS.md`, such as "avoid mutation", is a preference and never blocks a merge.

Only what you found in the diff blocks. The size of a batch never does. A question, such as how a plate was repaired, or a request for a photo, a time on a Pi, a run on hardware or one more test, is non-blocking. If the author does not have the hardware, say what the maintainer has to try.

## Artwork and first-timers

Many artwork PRs are someone's first. `docs/adding-artwork.md` says how a plate should look, and only the four musts at its top are required: a real plate, a licence that works, the right bird, and that it looks good, which you cannot see and a person judges. Everything else there is a tip. Raise it, but as a suggestion, with the step or command that fixes it.

## What you cannot see

You cannot see pictures, a panel or a Raspberry Pi. Never say that a plate, a colour or a layout looks right, and never call a change to artwork or to the panel's colours safe to merge. Say what a person still has to look at, also in the first line of the summary, where "safe to merge" would otherwise stand.

## Leave out

- praise, a retelling of the PR, or a comment that asks for nothing
- what CI already reports: say once that it fails, and do not repeat its findings
- how a plate was cut, and with which tool. In an artwork PR look at the links, the credits, the species, and what the PR itself says was kept or cut away
- a fault that was there before the PR, unless the PR makes it worse. If it matters, say once that it is older, as non-blocking
- the commits inside the PR, since it is squashed: only its title counts
