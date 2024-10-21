import os

import fasttext

from resources import DATA_PATH
from scilons_harvesting.llm_datasets.grobid_config import GrobidConfig
from scilons_harvesting.utils.lang_detector import LangDetector

LANGID_MODEL_PATH = os.path.join(DATA_PATH, "models", "lid201-model.ftz")
GROBID_CONFIG = GrobidConfig(
    formula="semantics",
    bibliographical_section=True,
    reference_markers="author_title",
    table="text",
    fasttext_langid_model=LANGID_MODEL_PATH,
)
ENGLISH_LANG_CODE = "eng_Latn"


def test_line_by_line_language_detection():
    detector = LangDetector(
        langid_model=fasttext.load_model(GROBID_CONFIG.fasttext_langid_model),
    )

    lines = [
        "This is a pen.",
        "これはペンですで。",
        "I need a pen not an apple.",
        "根据全国天气预报，明天早上我们将看到从天而降的香肠。",
    ]
    weighted_scores = detector.compute_weighted_scores(lines)
    lang, score = weighted_scores.get_best_lang()
    assert lang == ENGLISH_LANG_CODE
    assert score > 0.5


def test_line_by_line_language_detection_nasty_corner_case():
    detector = LangDetector(
        langid_model=fasttext.load_model(GROBID_CONFIG.fasttext_langid_model),
    )

    lines = [
        "",
    ]
    weighted_scores = detector.compute_weighted_scores(lines)
    lang, score = weighted_scores.get_best_lang()
    assert lang == "jpn_Jpan"
    assert score == 0.0
