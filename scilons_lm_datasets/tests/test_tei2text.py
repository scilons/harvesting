import os

from parsers.TEI2text import convert_tei_file
from scilons_lm_datasets.tests.resources import TEST_DATA_PATH


def test_extract_sample1():
    config = {
        "formula": "semantics",
        "bibliographical_section": True,
        "reference_markers": "author_title",
        "table": "text"
    }
    output = convert_tei_file(os.path.join(TEST_DATA_PATH, "grobid.example.1.tei.xml"), config=config)

    assert len(output) == 3
    document, lang, biblio = output
    assert lang == "en"

    assert document.startswith("MicroRNA as a Potential Biomarker and Treatment Strategy for Ischemia-Reperfusion Injury")

    assert biblio['title'] == 'MicroRNA as a Potential Biomarker and Treatment Strategy for Ischemia-Reperfusion Injury'
    assert biblio['authors'] == 'Mingming Cao, Wenjing Song, Runyu Liang, Lili Teng, Mei Zhang, Jiyao Zhang, Luwen Zhu'
    assert biblio['hash'] == 'F1AD4364BDB49FD087000857310930FE'
    assert biblio['publication_year'] == 2021
    assert biblio['doi'] == '10.1155/2021/9098145'

