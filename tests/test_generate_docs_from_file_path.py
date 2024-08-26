import logging
import os
from pathlib import Path

from resources import DATA_PATH
from scilons_harvesting.grobid_to_parquet import generate_docs_from_file_path
from scilons_harvesting.llm_datasets.grobid_config import GrobidConfig
from tests.resources import TEST_DATA_PATH

logger = logging.getLogger(__name__)


def test_generate_docs_from_file_path():
    # PEGASUS: /netscratch/mostendorff/datasets/scilons/unpaywall/0000/tei.zip
    zip_file_path = Path(TEST_DATA_PATH) / "0000_tei.zip"
    file_idx = 0
    files_count = 1
    config = GrobidConfig(
        table="text",
        reference_markers="original",
        bibliographical_section=False,
        formula="semantics",
        fasttext_langid_model=os.path.join(DATA_PATH, "models", "lid201-model.ftz"),

    )
    args = file_idx, files_count, zip_file_path, config

    docs = []

    for i, doc in enumerate(generate_docs_from_file_path(args)):
        logger.info(f"Processing doc #{i}")
        if doc:
            docs.append(doc)

        if i > 10:
            break

    pass


if __name__ == "__main__":
    logging.basicConfig(
        format="%(asctime)s - %(levelname)s - %(name)s -   %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        level=logging.INFO,
        handlers=[logging.StreamHandler()],
    )

    test_generate_docs_from_file_path()
