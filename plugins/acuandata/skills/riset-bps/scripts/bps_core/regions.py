"""Region codes: 0000 for the national office, 3500 for a province, 3578 for a regency or city."""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

from .client import DAY, BpsClient
from .errors import BpsError
from .text import has_words, starts_word, unspaced

NATIONAL = "0000"
_NATIONAL_NAMES = {"pusat", "indonesia", "nasional", "national"}
ALIASES = {
    "nad": "1100",
    "nanggroe aceh darussalam": "1100",
    "dki": "3100",
    "daerah khusus jakarta": "3100",
    "jakarta": "3100",
    "jabar": "3200",
    "jateng": "3300",
    "diy": "3400",
    "yogyakarta": "3400",
    "jogja": "3400",
    "daerah istimewa yogyakarta": "3400",
    "jatim": "3500",
    "ntb": "5200",
    "ntt": "5300",
    "sumut": "1200",
    "sumbar": "1300",
    "sumsel": "1600",
    "babel": "1900",
    "bangka belitung": "1900",
    "kepulauan bangka belitung": "1900",
    "kepri": "2100",
    "kepulauan riau": "2100",
    "kalbar": "6100",
    "kalteng": "6200",
    "kalsel": "6300",
    "kaltim": "6400",
    "kaltara": "6500",
    "sulut": "7100",
    "sulteng": "7200",
    "sulsel": "7300",
    "sultra": "7400",
    "sulbar": "7600",
    "malut": "8200",
    "pangkep": "7309",
    "sidrap": "7314",
}
# The provinces founded in 2022 have yearbook tables, but no office in the list of BPS. The offices they came
# from publish their tables, which was checked on the public pages on 2026-12-23.
_WITHOUT_OFFICE = {
    "9200": ("Papua Barat Daya", "9100"),
    "9500": ("Papua Selatan", "9400"),
    "9600": ("Papua Tengah", "9400"),
    "9700": ("Papua Pegunungan", "9400"),
}
_SPELLING = {"Dki Jakarta": "DKI Jakarta", "Di Yogyakarta": "DI Yogyakarta"}


@dataclass(frozen=True)
class Region:
    code: str
    name: str
    website: str
    office: Region | None = None
    """The office that publishes for this region, if it is not its own."""

    @property
    def domain(self) -> str:
        """The code under which the office of this region lists its material."""
        return self.office.code if self.office else self.code

    @property
    def level(self) -> str:
        if self.code == NATIONAL:
            return "national"
        if self.code.endswith("00"):
            return "province"
        return "city" if self.code[2] == "7" else "regency"

    @property
    def full_name(self) -> str:
        prefix = {"national": "", "province": "Provinsi ", "city": "Kota ", "regency": "Kabupaten "}[
            self.level
        ]
        return "Indonesia" if self.code == NATIONAL else prefix + self.name

    @property
    def publisher(self) -> str:
        if self.office:
            return self.office.publisher
        office = "Badan Pusat Statistik"
        return office if self.code == NATIONAL else f"{office} {self.full_name}"

    @property
    def mfd(self) -> str:
        """The seven-digit code used by the yearbook (SIMDASI) services."""
        return self.code + "000"


def _spelled(name: str) -> str:
    joined = unspaced(name)
    return _SPELLING.get(name, name if joined == name else joined.title())


def name_key(name: str) -> str:
    """A name without spaces, dots and hyphens: Tanjungpinang is Tanjung Pinang."""
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\bkep\b\.? ?", "kepulauan ", name.lower()))


def all_regions(client: BpsClient) -> list[Region]:
    rows = client.page("/v1/api/domain/type/all", ttl=7 * DAY).items
    listed = {
        str(row["domain_id"]): Region(
            str(row["domain_id"]),
            _spelled(str(row["domain_name"])),
            str(row["domain_url"]).rstrip("/"),
        )
        for row in rows
    }
    for code, (name, office) in _WITHOUT_OFFICE.items():
        if code not in listed and office in listed:
            listed[code] = Region(code, name, listed[office].website, listed[office])
    return list(listed.values())


def find_regions(client: BpsClient, text: str) -> list[Region]:
    """Regions to choose from: those with this code or name, or else those with a word that begins like it."""
    level, wanted = stated_level(text)
    exact = _exact(client, level, wanted)
    return exact or [
        region
        for region in all_regions(client)
        if level in (None, region.level) and starts_word(wanted, region.name.lower())
    ]


def stated_level(text: str) -> tuple[str | None, str]:
    """The level that a name states, such as city in `Kota Bandung`, and the name without it."""
    wanted = re.sub(r"\s+", " ", text.strip().lower())
    for prefix, level in (
        ("provinsi ", "province"),
        ("prov. ", "province"),
        ("prov ", "province"),
        ("kabupaten administrasi ", "regency"),
        ("kota administrasi ", "city"),
        ("kabupaten ", "regency"),
        ("kab. ", "regency"),
        ("kab ", "regency"),
        ("kota ", "city"),
    ):
        if wanted.startswith(prefix):
            return level, wanted[len(prefix) :]
    return None, wanted


def _exact(client: BpsClient, level: str | None, wanted: str) -> list[Region]:
    code = None
    if wanted in _NATIONAL_NAMES:
        code = NATIONAL
    elif wanted.isdigit():
        code = {2: wanted + "00", 7: wanted[:4]}.get(len(wanted), wanted)
    elif wanted in ALIASES and level in (
        None,
        "province" if ALIASES[wanted].endswith("00") else "regency",
    ):
        code = ALIASES[wanted]
    if code:
        return [region for region in all_regions(client) if region.code == code]
    return [
        region
        for region in all_regions(client)
        if level in (None, region.level) and name_key(region.name) == name_key(wanted)
    ]


def shared_name(client: BpsClient, text: str) -> list[str]:
    """A warning when a bare name was taken as the province although a city or regency has it as well."""
    level, wanted = stated_level(text)
    if level or wanted.isdigit():
        return []
    named = [region for region in all_regions(client) if name_key(region.name) == name_key(wanted)]
    provinces = [region for region in _exact(client, None, wanted) if region.level == "province"]
    others = [region.full_name for region in named if region.level != "province"]
    if len(provinces) != 1 or not others:
        return []
    return [
        f"'{text}' was taken as {provinces[0].full_name}. If {' or '.join(others)} is meant, ask again with "
        "that full name."
    ]


def without_place(client: BpsClient, text: str) -> str:
    """`text` without years, provinces, and regencies or cities that are called so: `Batu Bara` stays coal."""
    words = [word for word in text.split() if not re.fullmatch(r"(?:19|20)\d\d", word)]
    provinces = {"indonesia"}  # Not `nasional`, which is part of terms such as pendapatan nasional.
    provinces |= {name_key(region.name) for region in all_regions(client) if region.level == "province"}
    provinces |= {name_key(alias) for alias, code in ALIASES.items() if code.endswith("00")}
    start = 0
    while start < len(words):
        for end in range(min(len(words), start + 6), start, -1):
            level, name = stated_level(" ".join(words[start:end]))
            if name_key(name) in provinces if level in (None, "province") else _exact(client, level, name):
                del words[start:end]
                break
        else:
            start += 1
    return re.sub(r"(?:\s+(?:di|menurut))+$", "", " ".join(words))


def resolve(client: BpsClient, text: str) -> Region:
    """The one region meant by `text`. A bare name shared with a province means the province."""
    level, wanted = stated_level(text)
    found = _exact(client, level, wanted)
    if not found:  # A part of a word is not enough here, because nobody sees the other possible names.
        found = [region for region in find_regions(client, text) if has_words(wanted, region.name.lower())]
    if len(found) == 1:
        return found[0]
    provinces = [region for region in found if region.level == "province"]
    if len(provinces) == 1 and name_key(provinces[0].name) == name_key(wanted):
        return provinces[0]
    if found:
        options = "; ".join(f"{region.full_name} ({region.code})" for region in found[:12])
        raise BpsError(
            "ambiguous_region",
            f"The region name '{text}' fits more than one region: {options}.",
            "Ask again with the four-digit code of the intended region.",
        )
    names = [region.name for region in all_regions(client)]
    close = [region.full_name for region in find_regions(client, text)[:5]] or difflib.get_close_matches(
        text.title(), names, n=5, cutoff=0.6
    )
    raise BpsError(
        "unknown_region",
        f"BPS has no region '{text}'." + (f" Similar names: {', '.join(close)}." if close else ""),
        "Use a province, regency or city name, or a four-digit BPS code. 0000 means Indonesia.",
    )
