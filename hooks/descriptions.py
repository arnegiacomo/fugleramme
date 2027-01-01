"""Describe each page to search engines and link previews by its first paragraph.

Front matter would do the same, but GitHub shows it as a table at the top of the
file. The landing page keeps `site_description` from `mkdocs.yml`.
"""

import html
import re

# Starts at the margin with a letter, so never a heading, a callout, a list or a table.
PARAGRAPH = re.compile(r"^[^\W\d_].*(?:\n.+)*", re.MULTILINE)
LINK = re.compile(r"\[([^]]*)\]\([^)]*\)")


def on_page_markdown(markdown: str, page, **_) -> None:
    first = PARAGRAPH.search(markdown)
    if page.is_homepage or not first:
        return
    text = re.sub(r"[*`]", "", LINK.sub(r"\1", first[0]))
    page.meta.setdefault("description", html.escape(" ".join(text.split())))
