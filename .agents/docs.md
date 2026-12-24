# The manual, the README and admin hints

- **Write what a person would say out loud**, not in the voice of these files. Say what to do, then why, and leave the mechanism out unless the reader has to act on it. Literal verbs: a program is slow or returns nothing, it does not know, want or refuse.
- **It is one person's manual**: "I recommend", never "we".
- **New text earns its place.** Try one sentence in a section that exists first, at the length of its neighbours. Link to another page instead of repeating it. A whole sentence beats a clipped one.
- **A setting** says what it is, "Default is **X**.", then at most one practical sentence. It gets its own `###`, unless it belongs to another setting, as **Spotlight mode** does to Layout: then it is a paragraph there. Name it in bold exactly as the admin does. One a container can use also needs its line in `docs/container.md`, which lists the values by hand, so a new border, font or mode is added there too. A new layout needs its row in `docs/display.md`.
- **A way to show the page** touches `docs/screens.md` and `docs/assets/screens.svg` with its `<desc>`, and one for an external e-ink panel also the hints on **External e-ink panel** and **External panel size** in the admin.
- **Only hardware the maintainer has and tests on is "officially supported".** Anything else is reported working: by whom, on which model and firmware.
- Callouts are GitHub's `> [!NOTE]`, which `hooks/callouts.py` turns into MkDocs ones. `mkdocs build --strict` fails on neither a missing anchor nor a page left out of `nav` in `mkdocs.yml`: after renaming a heading check the links to it by hand, and add a new page to `nav`.
- The Pimoroni links and the code `ARNE` pay the maintainer a commission; never call them a discount.
