"""Command line of the library: the same functions as the MCP server, and its setup."""

from __future__ import annotations

import argparse
import getpass
import json
import logging
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from . import __version__, openrouter, paths, publications, server
from .errors import LibraryError
from .library import LIMIT, MODELS_VARIABLE, Library


def main(argv: Sequence[str] | None = None) -> int:
    options = _parser().parse_args(argv)
    if options.command == "serve":
        server.main()
        return 0
    logging.basicConfig(stream=sys.stderr, level=logging.ERROR)
    try:
        if options.command == "key":
            print(f"Stored in {openrouter.save_key(getpass.getpass('OpenRouter key (not shown): '))}")
            print(f"It is used only when {MODELS_VARIABLE} is set to nemotron.")
            return 0
        library = Library(paths.knowledge_dirs(), paths.data_dir(), paths.cache_dir())
        try:
            _print(_run(library, options))
        finally:
            library.close()
    except LibraryError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def _run(library: Library, options: argparse.Namespace) -> Any:
    if options.command == "setup":
        library.prepare(lambda line: print(line, file=sys.stderr))
    elif options.command == "search":
        return library.search(options.question, options.keyword, limit=options.limit, wait=600)
    elif options.command == "add":
        _ask_consent(options.pdf)
        publications.add(options.pdf, library.publications, title=options.title, source=options.citation)
    elif options.command == "remove":
        publications.remove(library.publications, options.title)
    return library.status()


def _ask_consent(pdf: Path) -> None:
    """A person decides about a file of their own, in a terminal, where programs usually have none."""
    if not sys.stdin.isatty():
        raise LibraryError(
            "A file of your own is added only after you agree, in a terminal.",
            "Run this command yourself in a terminal, or let the assistant add the link from bps.go.id.",
        )
    print(
        f"The text of {pdf.name} will be stored in the library. If you choose Nemotron, now or later, "
        "it is also sent to OpenRouter and NVIDIA, which may keep it. Add only publications of BPS, never a "
        "manuscript or anything private.",
        file=sys.stderr,
    )
    if input("Type yes to add it: ").strip().lower() not in {"yes", "y", "ya"}:
        raise LibraryError("Nothing was added.", "Run the command again if you change your mind.")


def _print(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="acuandata-library", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("serve", help="run the MCP server")
    commands.add_parser("setup", help="download the local model and prepare the indexes")
    commands.add_parser("key", help="store an OpenRouter key in a private file")
    commands.add_parser("status", help="show publications and indexes")
    search = commands.add_parser("search", help="search definitions and publications")
    search.add_argument("question")
    search.add_argument("-k", "--keyword", action="append", default=[], help="a term BPS uses; repeatable")
    search.add_argument("--limit", type=int, default=LIMIT)
    add = commands.add_parser("add", help="add a BPS publication from a file of yours, after asking you")
    add.add_argument("pdf", type=Path)
    add.add_argument("--title", required=True)
    add.add_argument("--citation", required=True, help="with the address of the publication at bps.go.id")
    remove = commands.add_parser("remove", help="remove a publication")
    remove.add_argument("title")
    return parser


if __name__ == "__main__":
    sys.exit(main())
