"""Write ``llms.txt`` with the docs: the file in which a site tells LLMs what to read (https://llmstxt.org).

A Sphinx extension. When the pages are written, it lists them with a link and what each is about: its ``description``
(``.. meta::``), or else its first sentence. Read the Docs serves the file of the project's default version as
``/llms.txt``, away from the pages, so the links are whole addresses.

It needs only the standard library, so the tests can use :func:`text` without Sphinx.
"""

import os
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

SITE = "https://myraf.readthedocs.io/en/latest/"

Page = tuple[str, str, str]
"""The address of a page within the site, its title, and what it is about."""


def sentence(paragraph: str) -> str:
    """Return the first sentence of ``paragraph`` in one line."""
    return re.split(r"(?<!e\.g\.)(?<=\.) ", " ".join(paragraph.split()))[0].rstrip(".:")


def text(site: str, about: str, sections: Mapping[str, Sequence[Page]]) -> str:
    """Return ``llms.txt`` for the pages of ``site``: ``sections`` has those of each heading."""
    lines = ["# MYRaf", "", f"> {about}", ""]
    for heading, pages in sections.items():
        lines += [f"## {heading}", "", *(f"- [{title}]({site}{page}): {words}" for page, title, words in pages), ""]
    return "\n".join(lines)


def _write(app: Any, exception: Exception | None) -> None:
    if exception is not None or app.builder.name != "html":
        return
    from docutils import nodes
    from sphinx.util import logging

    def about(name: str) -> str:
        page = app.env.get_doctree(name)
        words = next((found["content"] for found in page.findall(nodes.meta) if found.get("name") == "description"),
                     "") or next((sentence(found.astext()) for found in page.findall(nodes.paragraph)), "")
        if not words:
            logging.getLogger(__name__).warning("llms.txt: the page has no sentence that says what it is about",
                                                location=name)
        return words

    def page(name: str) -> Page:
        return app.builder.get_target_uri(name), app.env.titles[name].astext(), about(name)

    below = app.env.toctree_includes
    guide = ("guide.md", "The guide for LLMs", "read this first; it is short, and `myraf guide` prints it")
    sections = {"Start here": [guide], "Pages": []}
    for name in below[app.config.root_doc]:
        if name == "llms":  # the guide, as a page for people
            continue
        sections["Pages"].append(page(name))
        if name in below and name != "gui/index":  # an LLM cannot use the window
            sections[app.env.titles[name].astext()] = [page(child) for child in below[name]]
    site = os.environ.get("READTHEDOCS_CANONICAL_URL") or SITE
    Path(app.outdir, "llms.txt").write_text(text(site, about(app.config.root_doc), sections), encoding="utf-8")


def setup(app: Any) -> dict[str, bool]:
    """Called by Sphinx."""
    app.connect("build-finished", _write)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
