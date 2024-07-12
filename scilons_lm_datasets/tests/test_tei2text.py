import os

from parsers.TEI2text import convert_tei_file
from scilons_lm_datasets.tests.resources import TEST_DATA_PATH


def test_extract_sample1_with_references():
    config = {
        "formula": "semantics",
        "bibliographical_section": True,
        "reference_markers": "author_title",
        "table": "text",
    }
    with open(os.path.join(TEST_DATA_PATH, "grobid.example.1.tei.xml")) as f:
        output = convert_tei_file(f, config=config)

        assert len(output) == 2
        document, metadata = output
        assert metadata["language"] == "en"

        assert document.startswith(
            "MicroRNA as a Potential Biomarker and Treatment Strategy for Ischemia-Reperfusion Injury"
        )

        assert (
                metadata["title"]
                == "MicroRNA as a Potential Biomarker and Treatment Strategy for Ischemia-Reperfusion Injury"
        )
        assert (
                metadata["authors"]
                == "Mingming Cao, Wenjing Song, Runyu Liang, Lili Teng, Mei Zhang, Jiyao Zhang, Luwen Zhu"
        )
        assert metadata["pdf_md5_hash"] == "F1AD4364BDB49FD087000857310930FE"
        assert metadata["publication_year"] == 2021
        assert metadata["doi"] == "10.1155/2021/9098145"

        # assert metadata['journal'] == "Molecular therapy : the journal of the American Society of Gene Therapy"


def test_extract_sample1_without_references():
    config = {
        "formula": "semantics",
        "bibliographical_section": True,
        "reference_markers": "author_title",
        "table": "text",
    }
    with open(os.path.join(TEST_DATA_PATH, "grobid.example.1.tei.xml")) as f:
        output = convert_tei_file(f, config=config)

        assert len(output) == 2
        document, metadata = output
        assert metadata["language"] == "en"

        assert document.startswith(
            "MicroRNA as a Potential Biomarker and Treatment Strategy for Ischemia-Reperfusion Injury"
        )

        assert (
                metadata["title"]
                == "MicroRNA as a Potential Biomarker and Treatment Strategy for Ischemia-Reperfusion Injury"
        )
        assert (
                metadata["authors"]
                == "Mingming Cao, Wenjing Song, Runyu Liang, Lili Teng, Mei Zhang, Jiyao Zhang, Luwen Zhu"
        )
        assert metadata["pdf_md5_hash"] == "F1AD4364BDB49FD087000857310930FE"
        assert metadata["publication_year"] == 2021
        assert metadata["doi"] == "10.1155/2021/9098145"

        # assert metadata['journal'] == "Molecular therapy : the journal of the American Society of Gene Therapy"


def test_extract_sample2_with_references():
    config = {
        "formula": "semantics",
        "bibliographical_section": True,
        "reference_markers": "author_title",
        "table": "text",
    }
    with open(os.path.join(TEST_DATA_PATH, "example.2.tei.xml")) as f:
        output = convert_tei_file(f, config=config)

        assert len(output) == 2
        document, metadata = output
        assert metadata["language"] == "en"

        assert document.startswith(
            "Conditional validity of inductive conformal predictors"
        )

        assert (
                metadata["title"]
                == "Conditional validity of inductive conformal predictors"
        )
        assert (
                metadata["authors"]
                == 'Vovk Vladimir'
        )
        assert metadata["pdf_md5_hash"] == ""
        assert metadata["publication_year"] == ""
        assert metadata["doi"] == ""


def test_extract_sample2_without_references():
    config = {
        "formula": "semantics",
        "bibliographical_section": True,
        "reference_markers": "author_title",
        "table": "text",
    }
    with open(os.path.join(TEST_DATA_PATH, "example.2.tei.xml")) as f:
        output = convert_tei_file(f, config=config)

        assert len(output) == 2
        document, metadata = output
        assert metadata["language"] == "en"

        assert document.startswith(
            "Conditional validity of inductive conformal predictors"
        )

        assert (
                metadata["title"]
                == "Conditional validity of inductive conformal predictors"
        )
        assert (
                metadata["authors"]
                == 'Vovk Vladimir'
        )
        assert metadata["pdf_md5_hash"] == ""
        assert metadata["publication_year"] == ""
        assert metadata["doi"] == ""
