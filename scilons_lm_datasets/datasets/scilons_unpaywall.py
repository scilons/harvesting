from multiprocessing import Pool
from lm_datasets.datasets.base import BaseDataset, Availability, Genre
from pathlib import Path
import zipfile
import os
import logging

from parsers.TEI2text import create_reference_map, convert_tei_file, _load_config

logger = logging.getLogger(__name__)


class ScilonsUnpaywallDataset(BaseDataset):
    """
    Scientific papers:

    Archives are loaded automatically on Pegasus, 3.4TB right now, 2.5M processed articles. It will take likely 10 more weeks at least to reach the 50TB and 35M articles.

    """

    DATASET_ID = "scilons_unpaywall"
    LANGUAGES = ["en"]  # but also other languages
    GENRE = Genre.SCIENCE
    AVAILIBILITY = Availability.PRIVATE

    def get_texts_from_file(self, input_file_path):
        texts = []
        the_config = self.the_config

        # output_zip_file_name = Path(input_file_path).name
        # output_zip_file_name = output_zip_file_name.replace("tei", "txt")
        # if output_zip_file_name == Path(input_file_path).name:
        #     output_zip_file_name = output_zip_file_name.replace(".zip", "_txt.zip")
        # input_file_dir = Path(input_file_path).parent
        logger.info("Reading from %s", input_file_path)

        with zipfile.ZipFile(input_file_path, "r") as archive:
            for i, info in enumerate(archive.infolist()):
                tei_file_in_zip = info.filename
                if not tei_file_in_zip.endswith(
                    ".tei.xml"
                ) or tei_file_in_zip.startswith("__"):
                    continue
                try:
                    # note: we can't read multiple time a zip file from the archive, there is no seek(0)
                    # method for instance to reset the stream, so we have to open two times the zipped file
                    map_reference = None
                    with archive.open(tei_file_in_zip, mode="r") as tei_content_in_zip:
                        if the_config["reference_markers"] != "original":
                            map_reference = create_reference_map(
                                tei_content_in_zip, config=the_config
                            )

                    with archive.open(tei_file_in_zip, mode="r") as tei_content_in_zip:
                        logger.debug("Converting TEI file %s", tei_file_in_zip)
                        txt_content = convert_tei_file(
                            tei_content_in_zip,
                            config=the_config,
                            reference_map=map_reference,
                        )
                        if txt_content == None:
                            continue
                        # output_file = get_output_file_zip(
                        #     tei_file_in_zip, input_file, output_path
                        # )
                        # zip_output.writestr(output_file, txt_content)
                        # print(txt_content)
                        # yield txt_content
                        texts.append(txt_content)

                        if self.limit > 0 and len(texts) >= self.limit:
                            logger.info("Limit reached for %s", input_file_path)
                            break

                except ValueError as e:
                    logger.info("Errors parsing: %s (%s)", input_file_path, e)

        return texts

    def get_input_file_paths(self):
        data_dir = self.get_local_dataset_dir()
        data_dir_path = Path(data_dir)

        for i, file_path in enumerate(data_dir_path.rglob("*.zip")):
            yield file_path

            if self.limit > 0 and i >= self.limit:
                logger.info("Input file limit reached.")
                break

    def get_texts_with_single_thread(self):
        # single thread
        for file_path in self.get_input_file_paths():
            yield from self.get_texts_from_file(file_path)

    def get_texts_with_threads(self):
        with Pool(processes=self.workers) as pool:
            for texts in pool.imap_unordered(
                self.get_texts_from_file, self.get_input_file_paths()
            ):
                for text in texts:
                    yield text

    def get_texts(self):
        self.the_config = _load_config(
            "/netscratch/mostendorff/experiments/scilons-harvesting/config.yml"
        )

        return self.get_texts_with_threads()
