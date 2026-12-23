#!/usr/bin/env python3
"""Read official Indonesian statistics from the BPS WebAPI on the command line.

This does the same as the AcuanData MCP server, for harnesses without MCP. It needs Python 3.9 or newer and
no other packages. The API key is read from BPS_API_KEY or from ~/.config/acuandata/bps_api_key.

    python3 bps.py search "persentase penduduk miskin" --region "Jawa Timur"
    python3 bps.py describe var:3500:497
    python3 bps.py get var:3500:497 --start 2019 --end 2025 --row "Kota Surabaya"
    python3 bps.py get var:3500:497 --sort highest --limit 10
    python3 bps.py save var:3500:497 --start 2019 --end 2025 --name kemiskinan_jatim --folder data
"""

from __future__ import annotations

import argparse
import getpass
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

if sys.version_info < (3, 9):  # noqa: UP036 - the message is for people who start it with an old Python
    sys.exit("bps.py needs Python 3.9 or newer.")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bps_core import settings
from bps_core.catalog import SEARCH_KINDS, TOPICS
from bps_core.client import BpsClient
from bps_core.dataset import Selection
from bps_core.errors import BpsError
from bps_core.ranking import LEVELS, ORDERS
from bps_core.service import Service
from bps_core.trade import GROUPS

_WAIT = 600  # seconds for the person to find and paste the key
_QUESTION = """\
Tempelkan API key BPS Anda. Key hanya disimpan di komputer ini.

Paste your BPS API key. It is stored on this computer only."""
# AppleScript, because the Python of macOS has no window library that works.
_KEY_WINDOW = f"""\
activate
display dialog "{_QUESTION}" ¬
    with title "AcuanData" default answer "" with hidden answer giving up after {_WAIT}
text returned of result
"""
_COMMAND = f'python3 "{Path(__file__).resolve()}" set-key'
_OWN_TERMINAL = f"Ask the user to run this in their own terminal: {_COMMAND}"
_REF = "ref from a search or browse result, e.g. var:3500:497, or a bps.go.id table address"


def _selection_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--start", type=int, metavar="YEAR", help="first year (default: the latest year only)"
    )
    parser.add_argument("--end", type=int, metavar="YEAR", help="last year")
    parser.add_argument("--row", action="append", default=[], help="row label or code, repeatable")
    parser.add_argument(
        "--category", action="append", default=[], help="category or column label, repeatable"
    )
    parser.add_argument(
        "--period", action="append", default=[], help="month, quarter or semester, repeatable"
    )
    parser.add_argument("--area", help="area of a census dataset")
    parser.add_argument("--level", choices=tuple(LEVELS), help="only regions of this level")
    parser.add_argument("--sort", choices=ORDERS, help="rank all rows by their figure, without the totals")
    _language_option(parser)


def _language_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--language", choices=("id", "en"), default="id")


def _window_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int, default=200)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bps.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)

    search = commands.add_parser("search", help="full-text search")
    search.add_argument("query")
    search.add_argument("--kind", choices=tuple(SEARCH_KINDS), default="table")
    search.add_argument("--region", default="Indonesia", help="name, code, or 'all'")
    search.add_argument("--from", dest="released_from", metavar="YYYY-MM-DD")
    search.add_argument("--to", dest="released_to", metavar="YYYY-MM-DD")
    search.add_argument("--page", type=int, default=1)

    browse = commands.add_parser("browse", help="list what BPS offers on a topic")
    browse.add_argument("topic", choices=TOPICS)
    browse.add_argument("--region", default="Indonesia")
    browse.add_argument(
        "--within", help="subject id or title, census id, goal number or words, depending on the topic"
    )
    browse.add_argument("--year", type=int, help="release year of publications and press releases")
    browse.add_argument("--page", type=int, default=1)

    lookup = commands.add_parser("lookup", help="codes of regions, goods, ports and countries")
    lookup.add_argument("kind", choices=("region", "hs", "port", "country", "concept"))
    lookup.add_argument("text")

    describe = commands.add_parser("describe", help="years, labels, units and notes of a table")
    describe.add_argument("ref", help=_REF)
    _language_option(describe)

    get = commands.add_parser("get", help="figures of a table")
    get.add_argument("ref", help=_REF)
    _selection_options(get)
    _window_options(get)

    trade = commands.add_parser("trade", help="exports and imports by HS code")
    trade.add_argument("flow", choices=("export", "import"))
    trade.add_argument("hs", nargs="+", help="two-digit chapters, or headings and codes of 4 to 8 digits")
    trade.add_argument("--frequency", choices=("annual", "monthly"), default="annual")
    trade.add_argument("--by", action="append", choices=GROUPS, default=[], help="group, repeatable")
    trade.add_argument("--start", type=int, metavar="YEAR")
    trade.add_argument("--end", type=int, metavar="YEAR")
    trade.add_argument("--country", action="append", default=[])
    trade.add_argument("--port", action="append", default=[])
    _window_options(trade)

    document = commands.add_parser("document", help="a publication, press release or news item")
    document.add_argument("ref", help="ref from a search or browse result, e.g. brs:0000:65907")
    document.add_argument("--with-download", action="store_true", help="include the temporary PDF link")

    save = commands.add_parser(
        "save", help="write a table to CSV, Excel and RIS files with its source record"
    )
    save.add_argument("ref", help=_REF)
    save.add_argument("--name", required=True)
    save.add_argument(
        "--folder", help="where to write, inside the home folder (default: Documents/AcuanData)"
    )
    _selection_options(save)

    commands.add_parser(
        "set-key",
        help="ask for your BPS API key, hidden, check it with BPS, and store it in a private file",
    )
    return parser


def _typed_key() -> str:
    """The key as a person types it: in the terminal, or in a window when an AI agent runs this command."""
    # Both, because empty input counts as a terminal on Windows, while an agent always collects the output.
    if sys.stdin.isatty() and sys.stdout.isatty():
        return getpass.getpass("BPS API key (hidden while typing): ")
    try:
        if sys.platform == "darwin":
            command = ["/usr/bin/osascript", "-e", _KEY_WINDOW]
            run = subprocess.run(command, capture_output=True, text=True, check=False)  # noqa: S603
            if run.returncode and "(-128)" not in run.stderr:  # -128: the person chose Cancel.
                raise OSError(run.stderr.strip())
            return run.stdout
        return _window()
    except Exception as error:  # no tkinter, no screen, or a sandbox that forbids windows
        raise BpsError("auth", "No window could be opened to type the key in.", _OWN_TERMINAL) from error


def _window() -> str:
    """The window for Windows and Linux."""
    import tkinter as tk

    typed: list[str] = []
    window = tk.Tk()
    window.title("AcuanData")
    window.resizable(False, False)
    window.attributes("-topmost", True)
    tk.Label(window, text=_QUESTION, justify="left", padx=24, pady=16).pack()
    entry = tk.Entry(window, show="*", width=48)
    entry.pack(padx=24)

    def accept(_: object = None) -> None:
        typed.append(entry.get())
        window.destroy()

    tk.Button(window, text="OK", width=12, command=accept).pack(pady=16)
    window.bind("<Return>", accept)
    window.bind("<Escape>", lambda _: window.destroy())
    window.after(_WAIT * 1000, window.destroy)
    entry.focus_force()
    window.mainloop()
    return "".join(typed)


def _set_key() -> dict[str, str]:
    path = settings.key_file()
    path.parent.mkdir(parents=True, exist_ok=True)  # Fails before the person types, not after.
    key = _typed_key().strip()
    if not key:
        hint = f"Run set-key again. If the user saw no window: {_OWN_TERMINAL}"
        raise BpsError("auth", "No key was entered, so nothing was saved.", hint)
    accepted = "yes"
    try:
        BpsClient(load_key=lambda: settings.checked(key)).get("/v1/api/domain/type/all")
    except BpsError as error:
        if error.kind == "auth":
            raise BpsError("auth", f"{error.message} It was not saved.", error.hint) from None
        if path.is_file():
            problem = f"{error.message} The new key could not be checked, so the one stored before was kept."
            raise BpsError(error.kind, problem, "Run set-key again later.") from None
        accepted = f"not known: {error.message}"
    return {"saved": str(settings.save_key(key)), "accepted_by_bps": accepted}


def _run(service: Service, args: argparse.Namespace) -> Any:
    if args.command == "set-key":
        try:
            return _set_key()
        except OSError as error:
            raise BpsError(
                "unexpected",
                f"The key was not saved: {error}.",
                "Allow this command to write that file, or let the user run it in their own terminal.",
            ) from error
    if args.command == "search":
        return service.search(
            args.query, args.kind, args.region, args.page, args.released_from, args.released_to
        )
    if args.command == "browse":
        return service.browse(args.topic, args.region, args.within, args.year, args.page)
    if args.command == "lookup":
        return service.lookup(args.kind, args.text)
    if args.command == "describe":
        return service.describe(args.ref, args.language)
    if args.command == "document":
        return service.document(args.ref, args.with_download)
    if args.command == "trade":
        wanted = Selection(args.start, args.end, rows=tuple(args.port), categories=tuple(args.country))
        return service.trade(args.flow, args.hs, wanted, args.frequency, args.by, args.offset, args.limit)
    selection = Selection(
        args.start,
        args.end,
        rows=tuple(args.row),
        categories=tuple(args.category),
        periods=tuple(args.period),
        area=args.area,
        language=args.language,
        level=args.level,
        sort=args.sort,
    )
    if args.command == "save":
        folder = str(Path(args.folder).expanduser().absolute()) if args.folder else None
        return service.save(args.ref, selection, args.name, folder)
    return service.data(args.ref, selection, args.offset, args.limit)


def main() -> int:
    args = _parser().parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):  # Windows consoles default to a legacy encoding.
            stream.reconfigure(encoding="utf-8")
    try:
        result = _run(Service(), args)
    except BpsError as error:
        print(json.dumps({"error": error.kind, "message": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
