# The manual, the README and admin hints

- **Write what a person would say out loud**, not in the voice of these files. Say what to do, then why, and leave the mechanism out unless the reader has to act on it. Literal verbs: a program is slow or returns nothing, it does not know, want or refuse.
- **It is one person's manual**: "I recommend", never "we".
- **New text earns its place.** Try one sentence in a section that exists first, at the length of its neighbours. Link to another page instead of repeating it. A whole sentence beats a clipped one.
- **A setting** says what it is, "Default is **X**.", then at most one practical sentence. It gets its own `###`, unless it belongs to another setting, as **Spotlight mode** does to Layout: then it is a paragraph there. Name it in bold exactly as the admin does. One a container can use also needs its line in `docs/container.md`, which lists the values by hand, so a new border, font or mode is added there too. A new layout needs its row in `docs/display.md`.
- **A way to show the page** touches `docs/screens.md` and `docs/assets/screens.svg` with its `<desc>`, and one for an external e-ink panel also the hints on **External e-ink panel** and **External panel size** in the admin. What an endpoint returns goes in `docs/dev/endpoints.md`, for people making a program.
- **Only hardware the maintainer has and tests on is "officially supported".** Anything else is reported working: by whom, on which model and firmware.
- **A diagram is an SVG** in the look of `docs/assets/screens.svg`, never Mermaid, which can draw an arrow behind a box and loads a script from another site.
- Callouts are GitHub's `> [!NOTE]`, which `hooks/callouts.py` turns into MkDocs ones. `mkdocs build --strict` (without `-q`, which hides it) fails on a link in `docs/` to a missing heading. It does not see links from the README, `CONTRIBUTING.md`, `SECURITY.md` or the admin's templates, so search those after renaming a heading, nor a page left out of `nav` in `mkdocs.yml`, so add a new page there.
- **A page's first paragraph is its description** in search results and link previews (`hooks/descriptions.py`), so open with a sentence saying what the page is for. The landing page's title is in `overrides/main.html`, its description in `mkdocs.yml`.
- The Pimoroni links and the code `ARNE` pay the maintainer a commission; never call them a discount.
