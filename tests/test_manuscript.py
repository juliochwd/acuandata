"""The manuscript checker, on small texts with known mistakes."""

from __future__ import annotations

import zipfile
from pathlib import Path

from check_manuscript import check

ABSTRACT = (
    "**Introduction/Main Objectives:** a **Background Problems:** b **Novelty:** c **Research Methods:** d "
    "**Finding/Results:** " + "word " * 160
)
GOOD = f"""# JUDUL
## Abstract
{ABSTRACT}
Keywords: Kemiskinan; Maluku; Panel; Regresi; Statistik
## 1. Pendahuluan
{"kata " * 3000}
Persentase turun menjadi 18,60 persen (Badan Pusat Statistik [BPS], 2026). Lihat Tabel 1.
Menurut Sari dan Putra (2024) hal ini wajar (Lewis et al., 2023; BPS, 2026). Survei (Maret 2025) dipakai.
## 2. Metodologi
Tabel 1. Data
## 3. Hasil dan Pembahasan
isi
## 4. Simpulan dan Saran
isi
## Ethics approval
isi
## Competing interests/conflict of interest
isi
## Daftar Pustaka
[1] Badan Pusat Statistik. (2026). Judul. Diakses 23 Desember 2026, dari https://www.bps.go.id/x
[2] Lewis, A., & Tan, B. (2023). Title. https://doi.org/10.1/x
[3] Sari, D., & Putra, E. (2024). Judul.
"""


def problems(tmp_path: Path, text: str, profile: str = "jstar") -> list[str]:
    file = tmp_path / "naskah.md"
    file.write_text(text, encoding="utf-8")
    found = check(file, profile)["problems"]
    assert isinstance(found, list)
    return found


def test_a_clean_manuscript_has_no_findings(tmp_path: Path) -> None:
    assert problems(tmp_path, GOOD) == []


def test_mistakes_are_found(tmp_path: Path) -> None:
    broken = (
        GOOD.replace("Kemiskinan; Maluku", "Maluku; Kemiskinan")
        .replace("## Ethics approval\n", "")
        .replace("Lihat Tabel 1.", "Nilai p 0,000 (MGD, 10pt).")
        .replace("doi.org/10.1", "doi.org/https://doi.org/10.1")
        .replace("Lewis et al., 2023", "Budi, 2020")
        .replace("Finding/Results", "Results")
    )
    text = "\n".join(problems(tmp_path, broken))
    for expected in (
        "Sections not found: Ethics approval",
        "labels not found: Finding/Results",
        "alphabetical",
        "template instruction",
        "0.000",
        "doubled prefix",
        "Tabel 1 is not mentioned",
        "Cited but not in the reference list: Budi (2020)",
        "In the reference list but not cited: [2] Lewis",
    ):
        assert expected in text


def test_short_texts_and_api_addresses(tmp_path: Path) -> None:
    text = "\n".join(problems(tmp_path, GOOD.replace("kata " * 3000, "https://webapi.bps.go.id/v1/api/x")))
    assert "More than 3,000" in text
    assert "WebAPI address" in text


REFERENCES = "\n".join(
    f'[{n}] A. Author, "Title," Journal, vol. 1, pp. 1990-1999, 2024, doi: 10.1/2001.' for n in range(1, 21)
)
ASKS = f"""# Title
## Abstract
{ABSTRACT}
Keywords: Inequality; Panel; Poverty; Regression; Statistics
## 1. Introduction
Poverty fell [1], [2]. Others agree [3]–[19]. See Table 1. The interval was kept [20].
## 2. Material and Methods
Table 1. Data
## 3. Results and Discussion
text
## 4. Conclusion
text
## Ethics approval
Not required.
## Acknowledgments
text
## Competing interests
text
## Funding
text
## Underlying data
text
## Credit Authorship
text
## Declaration of AI use
text
## References
{REFERENCES}
"""


def test_asks_has_its_own_rules(tmp_path: Path) -> None:
    assert problems(tmp_path, ASKS, "asks") == []
    broken = (
        ASKS.replace("## Declaration of AI use\n", "")
        .replace("[3]–[19]", "[4]–[19], [3], [25]")
        .replace("Table 1. Data", "Tabel 1. Data")
        .replace("2024, doi", "2010, doi", 10)
        .replace("[20] A.", "[21] A.")
        .replace("Material and Methods", "Method, Data, and Analysis")
    )
    text = "\n".join(problems(tmp_path, broken, "asks"))
    for expected in (
        "Material and Methods (the text has '2. Method, Data, and Analysis')",
        "No statement on the use of AI",
        "Indonesian caption",
        "About 10 references",
        "not in the reference list: [20]",
        "not in the reference list: [25]",
        "but not cited: [21]",
        "[3] comes after",
    ):
        assert expected in text


THESIS = """Bab 4
Tabel 4.1 dan Tabel 4.2 memuat hasil, dan Gambar 4.1 menunjukkan tren (Sari, 2024). Tabel 5.1 merangkumnya.
Tabel 4.1 Hasil
Tabel 4.2. Uji
Gambar 4.1 Tren
Tabel 5.1 Ringkasan
Daftar Pustaka
Sari, D. (2024). Judul.
Lampiran 1. Data
Angka dari Badan Pusat Statistik (2020).
"""


def test_a_thesis_numbers_tables_by_chapter_and_has_appendices(tmp_path: Path) -> None:
    assert problems(tmp_path, THESIS, "general") == []
    text = "\n".join(problems(tmp_path, THESIS.replace("Tabel 4.2", "Tabel 4.3"), "general"))
    assert "Tabel numbers have a gap: 4.1, 4.3" in text
    text = "\n".join(problems(tmp_path, "Table 2 Result\nText without it.", "general"))
    assert "Table 2 is not mentioned" in text


def test_numbered_citations_are_recognised_without_a_profile(tmp_path: Path) -> None:
    assert problems(tmp_path, ASKS, "general") == []
    assert "not cited: [1]" in "\n".join(problems(tmp_path, ASKS.replace("[1], [2]", "[2]"), "general"))
    assert problems(tmp_path, GOOD, "general") == []


def test_a_similar_heading_is_named(tmp_path: Path) -> None:
    text = "\n".join(problems(tmp_path, GOOD.replace("## 2. Metodologi", "## 2. METODE PENELITIAN")))
    assert "Metodologi (the text has '2. METODE PENELITIAN')" in text


def test_general_profile_has_no_jstar_rules(tmp_path: Path) -> None:
    assert problems(tmp_path, "# Bab 1\nisi pendek", "general") == []


def test_word_files_are_read(tmp_path: Path) -> None:
    space = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = "".join(f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>" for text in ("Abstract", "satu dua", "Dst."))
    file = tmp_path / "naskah.docx"
    with zipfile.ZipFile(file, "w") as archive:
        archive.writestr(
            "word/document.xml", f'<w:document xmlns:w="{space}"><w:body>{body}</w:body></w:document>'
        )
    result = check(file, "jstar")
    assert result["words"] == {"before the abstract": 0, "Abstract": 3}
    assert any("Dst." in problem for problem in result["problems"])  # type: ignore[attr-defined]
