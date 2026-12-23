"""A few published figures, asked from the real WebAPI. Run with: pytest -m live"""

import re
from pathlib import Path

import pytest

from bps_core import concepts
from bps_core.client import BpsClient
from bps_core.dataset import Selection
from bps_core.refs import table_ref
from bps_core.regions import all_regions
from bps_core.service import Service

pytestmark = pytest.mark.live


@pytest.fixture(scope="module")
def live() -> Service:
    return Service(BpsClient())


def test_poverty_in_jawa_timur_in_march_2025(live: Service) -> None:
    result = live.data("var:3500:497", Selection(2025, 2025, rows=("Jawa Timur",)))
    assert [row[-1] for row in result["rows"]] == [9.5]


def test_search_finds_the_poverty_table_of_jawa_timur(live: Service) -> None:
    found = live.search("persentase penduduk miskin", region="Jatim")
    assert any(str(item["ref"]).startswith("var:3500:") for item in found["items"])


def test_the_region_list_still_has_38_provinces(live: Service) -> None:
    provinces = [region for region in all_regions(live.client) if region.level == "province"]
    assert len(provinces) == 38


def test_every_table_named_in_a_note_exists(live: Service) -> None:
    listed = live.client.pages(
        "/v1/api/list/model/tablestatistic/domain/0000", {"perpage": 100}, ttl=0, limit=200
    ).items
    known = {str(table_ref(row["id"], "0000")) for row in listed}
    named = {ref for note in concepts.notes() for ref in note.tables if ":0000:" in ref}
    assert named - known == set()


def test_every_reference_used_as_an_example_exists(live: Service) -> None:
    plugin = Path(__file__).parent.parent / "plugins" / "acuandata"
    files = [path for path in plugin.rglob("*") if path.suffix in (".md", ".py")]
    texts = [path.read_text(encoding="utf-8") for path in files if path.parent.name != "konsep"]
    examples = set(re.findall(r"\b(?:var|static|brs|pub|news):\d{4}:\d+", "\n".join(texts)))
    assert len(examples) >= 3
    for ref in examples:
        opened = live.document(ref) if ref.startswith(("brs", "pub", "news")) else live.describe(ref)
        assert opened["title"]
