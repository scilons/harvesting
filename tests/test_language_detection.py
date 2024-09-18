from scilons_harvesting.utils.lang_detector import LangDetector


def test_line_by_line_language_detection():
    detector = LangDetector()

    lines = [
        "This is a pen.",
        "これはペンですで。",
        "I need a pen not an apple.",
        "根据全国天气预报，明天早上我们将看到从天而降的香肠。",
    ]
    weighted_scores = detector.compute_weighted_scores(lines)
    lang, _ = weighted_scores.get_best_lang()
    assert lang == "en"
