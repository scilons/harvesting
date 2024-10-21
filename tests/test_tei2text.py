import os

import fasttext

from resources import DATA_PATH
from scilons_harvesting.llm_datasets.grobid_config import GrobidConfig
from scilons_harvesting.parsers.TEI2text import convert_tei_file
from tests.resources import TEST_DATA_PATH

LANGID_MODEL_PATH = os.path.join(DATA_PATH, "models", "lid201-model.ftz")
ENGLISH_LANG_CODE = "eng_Latn"

GROBIT_CONFIG = GrobidConfig(
    formula="semantics",
    bibliographical_section=True,
    reference_markers="author_title",
    table="text",
    fasttext_langid_model=LANGID_MODEL_PATH,
)

GROBIT_CONFIG_WITHOUT_REFS = GrobidConfig(
    formula="semantics",
    bibliographical_section=False,
    reference_markers="author_title",
    table="text",
    fasttext_langid_model=LANGID_MODEL_PATH,
)


def test_extract_sample1_with_references():
    with open(os.path.join(TEST_DATA_PATH, "grobid.example.1.tei.xml")) as f:
        output = convert_tei_file(
            f,
            config=GROBIT_CONFIG,
            langid_model=fasttext.load_model(GROBIT_CONFIG.fasttext_langid_model),
        )

        assert len(output) == 2
        document, metadata = output
        assert metadata["language"] == ENGLISH_LANG_CODE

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
    with open(os.path.join(TEST_DATA_PATH, "grobid.example.1.tei.xml")) as f:
        output = convert_tei_file(
            f,
            config=GROBIT_CONFIG_WITHOUT_REFS,
            langid_model=fasttext.load_model(
                GROBIT_CONFIG_WITHOUT_REFS.fasttext_langid_model
            ),
        )

        assert len(output) == 2
        document, metadata = output
        assert metadata["language"] == ENGLISH_LANG_CODE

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

        assert not document.endswith("International Journal of Genomics")

        # assert metadata['journal'] == "Molecular therapy : the journal of the American Society of Gene Therapy"


def test_extract_sample2_with_references():
    with open(os.path.join(TEST_DATA_PATH, "example.2.tei.xml")) as f:
        output = convert_tei_file(
            f,
            config=GROBIT_CONFIG,
            langid_model=fasttext.load_model(GROBIT_CONFIG.fasttext_langid_model),
        )

        assert len(output) == 2
        document, metadata = output
        assert metadata["language"] == ENGLISH_LANG_CODE

        assert document.startswith(
            "Conditional validity of inductive conformal predictors"
        )

        assert (
                metadata["title"]
                == "Conditional validity of inductive conformal predictors"
        )
        assert metadata["authors"] == "Vovk Vladimir"
        assert metadata["pdf_md5_hash"] == ""
        assert metadata["publication_year"] == ""
        assert metadata["doi"] == ""


def test_extract_sample2_without_references():
    with open(os.path.join(TEST_DATA_PATH, "example.2.tei.xml")) as f:
        output = convert_tei_file(
            f,
            config=GROBIT_CONFIG_WITHOUT_REFS,
            langid_model=fasttext.load_model(
                GROBIT_CONFIG_WITHOUT_REFS.fasttext_langid_model
            ),
        )

        assert len(output) == 2
        document, metadata = output
        assert metadata["language"] == ENGLISH_LANG_CODE

        assert document.startswith(
            "Conditional validity of inductive conformal predictors"
        )

        assert (
                metadata["title"]
                == "Conditional validity of inductive conformal predictors"
        )
        assert metadata["authors"] == "Vovk Vladimir"
        assert metadata["pdf_md5_hash"] == ""
        assert metadata["publication_year"] == ""
        assert metadata["doi"] == ""

        assert not document.endswith(", 12:91–96, 1941.")


def test_extract_sample3_with_references():
    with open(os.path.join(TEST_DATA_PATH, "grobid.example.3.tei.xml")) as f:
        output = convert_tei_file(
            f,
            config=GROBIT_CONFIG,
            langid_model=fasttext.load_model(GROBIT_CONFIG.fasttext_langid_model),
        )

        assert len(output) == 2
        document, metadata = output
        assert metadata["language"] == ENGLISH_LANG_CODE

        assert document.startswith(
            "Achievable Rate Optimization for Aerial Intelligent Reflecting Surface-Aided Cell-Free Massive MIMO System"
        )

        assert (
                metadata["title"]
                == "Achievable Rate Optimization for Aerial Intelligent Reflecting Surface-Aided Cell-Free Massive MIMO System"
        )
        assert (
                metadata["authors"]
                == "KUI XU , (Member, IEEE Tao Zhou, Kui Xu, Xiaochen Xia, AND Wei Xie, Jianhui Xu"
        )
        assert metadata["pdf_md5_hash"] == "CF05C13B56078D1ABE5B055610D69C8B"
        assert metadata["publication_year"] == 2021
        assert metadata["doi"] == "10.1109/access.2020.3047450"

        # assert metadata['journal'] == "Molecular therapy : the journal of the American Society of Gene Therapy"


def test_extract_sample3_without_references():
    with open(os.path.join(TEST_DATA_PATH, "grobid.example.3.tei.xml")) as f:
        output = convert_tei_file(
            f,
            config=GROBIT_CONFIG_WITHOUT_REFS,
            langid_model=fasttext.load_model(
                GROBIT_CONFIG_WITHOUT_REFS.fasttext_langid_model
            ),
        )

        assert len(output) == 2
        document, metadata = output
        assert metadata["language"] == ENGLISH_LANG_CODE

        assert document.startswith(
            "Achievable Rate Optimization for Aerial Intelligent Reflecting Surface-Aided Cell-Free Massive MIMO System"
        )

        assert (
                metadata["title"]
                == "Achievable Rate Optimization for Aerial Intelligent Reflecting Surface-Aided Cell-Free Massive MIMO System"
        )
        assert (
                metadata["authors"]
                == "KUI XU , (Member, IEEE Tao Zhou, Kui Xu, Xiaochen Xia, AND Wei Xie, Jianhui Xu"
        )
        assert metadata["pdf_md5_hash"] == "CF05C13B56078D1ABE5B055610D69C8B"
        assert metadata["publication_year"] == 2021
        assert metadata["doi"] == "10.1109/access.2020.3047450"

        assert not document.endswith(
            "D. Tse and P. Viswanath, Fundamentals of Wireless Communication. Cambridge, U.K.: Cambridge Univ. Press, 2005."
        )

        # assert metadata['journal'] == "Molecular therapy : the journal of the American Society of Gene Therapy"
