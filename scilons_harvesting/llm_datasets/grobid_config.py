from dataclasses import dataclass
from typing import Literal


@dataclass
class GrobidConfig:
    table: Literal["text", "markdown"] = (
        "text"  # table formatting, one of "text" or "markdown" (not implemented yet)
    )

    # serialization of reference markers, one of "original" for original callout or "author_title" for replacing reference
    # markers by these two metadata (like Galactic)
    reference_markers: Literal["original", "author_title"] = "original"

    # bibliographical reference section, if true it will be serialized too
    bibliographical_section: bool = True

    # formula serialization, one of "tex" (original latex formula) or "semantics" (series of symbols rendered in the
    # right encoding, e.g. n−∑j=β)
    formula: Literal["tex", "semantics"] = "semantics"

    hf_token: str = "~"  # HuggingFace account token to upload stuff on HuggingFace dataset storage, however not used in this project

    max_docs_per_zip: int = 0
    default_language_code: str = "other"
    languages = ["en", "fr", "es", "it", "de", "pt", "nl", "zh", "ar", "hi", "ru"]
    # languages = []

    # https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.bin
    # lid.176.bin
    # lid.176.ftz
    # https://github.com/laurieburchell/open-lid-dataset
    # lid201-model.ftz
    # https://data.statmt.org/lid/lid201-model.ftz
    fasttext_langid_model: str = "resources/models/lid201-model.ftz"
