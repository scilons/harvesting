"""
Convert Grobid TEI files into a text dataset in language-specific Parquet files.

Usage:

python -m scilons_lm_datasets.grobid_to_parquet \
    --input_dir=/netscratch/mostendorff/datasets/scilons/unpaywall \
    --output_dir=/netscratch/mostendorff/datasets/scilons/unpaywall_texts_pq \
    --workers=12 --max_input_files=100

TODO
- compute tlsh hashes
- extract more metadata (title, abstract, doi, ..., topics)


---> multi thread implementation does not work!

"""

import argparse
import logging
from pathlib import Path
from typing import Generator, Iterable, Tuple
from zipfile import BadZipFile, LargeZipFile
import multiprocess

from parsers.TEI2text import create_reference_map, convert_tei_file
import zipfile


import argparse
import json
import logging
from pathlib import Path
from typing import Iterable
import multiprocess
import pyarrow as pa
from pyarrow.dataset import write_dataset, ParquetFileFormat
from pyarrow import RecordBatch
from dataclasses import asdict

from itertools import islice

from scilons_harvesting.llm_datasets.flatmap import flatmap
from scilons_harvesting.llm_datasets.document import Document, get_document_pa_schema
from scilons_harvesting.llm_datasets.grobid_config import GrobidConfig

logger = logging.getLogger(__name__)

STOP_SIGNAL = "stop"


def split(a, n):
    k, m = divmod(len(a), n)
    return (a[i * k + min(i, m) : (i + 1) * k + min(i + 1, m)] for i in range(n))


def batched(iterable, n):
    "Batch data into lists of length n. The last batch may be shorter."
    # batched('ABCDEFG', 3) --> ABC DEF G
    it = iter(iterable)
    while True:
        batch = list(islice(it, n))
        if not batch:
            return
        yield batch


def record_batch_generator(
    documents: Iterable[Document],
    batch_size: int,
    schema,
) -> Iterable[RecordBatch]:

    for py_batch in batched(documents, batch_size):
        yield pa.RecordBatch.from_pylist([asdict(d) for d in py_batch], schema=schema)


def generate_docs_from_file_path(
    args: Tuple[int, int, Path, GrobidConfig]
) -> Generator[Document, None, None]:
    """
    Extract texts from ZIP file (GROBID output).
    """
    file_idx, files_count, input_file_path, config = args

    texts = []
    the_config = {
        "table": config.table,
        "reference_markers": config.reference_markers,
        "bibliographical_section": config.bibliographical_section,
        "formula": config.formula,
        "hf_token": config.hf_token,
    }

    logger.info("Reading from %s (%i/%i)", input_file_path, file_idx + 1, files_count)
    doc_counter = 0
    # print("y")
    try:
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
                    # print("x")
                    with archive.open(tei_file_in_zip, mode="r") as tei_content_in_zip:
                        logger.debug("Converting TEI file %s", tei_file_in_zip)
                        # pass
                        tei_doc = convert_tei_file(
                            tei_content_in_zip,
                            config=the_config,
                            reference_map=map_reference,
                        )
                        if tei_doc == None:
                            continue

                        text, metadata = tei_doc
                        lang = metadata.get("language", None)

                        if lang is None:
                            lang = "unknown"
                        else:
                            lang = lang.lower()

                            if "-" in lang:
                                # lang code is a lang-country iso code -> take only lang
                                lang = lang.split("-")[0]

                        # for debugging -> save source file info
                        source_file_path = "/".join(input_file_path.parts[-3:])
                        source_zip_content_path = tei_file_in_zip

                        yield Document(
                            text=text,
                            language=lang,
                            source_file_path=source_file_path,
                            source_zip_content_path=source_zip_content_path,
                        )

                        doc_counter += 1

                        # if (doc_counter % 100) == 0:
                        #     logger.info(f"{lang=} {doc_counter=}")

                        if (
                            config.max_docs_per_zip > 0
                            and doc_counter >= config.max_docs_per_zip
                        ):
                            logger.info(
                                "Limit reached for %s: %i", input_file_path, doc_counter
                            )
                            break

                except ValueError as e:
                    logger.error("Errors parsing: %s (%s)", input_file_path, e)

    except (BadZipFile, LargeZipFile) as e:
        logger.error("File error: %s (%s)", input_file_path, e)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input_dir",
        required=True,
        help="Input is read from this directory (<dump>/<language code>_meta/*.jsonl.zstd files)",
    )
    parser.add_argument(
        "--output_dir",
        required=True,
        help="Filtered output is saved here (part*.parquet)",
    )
    parser.add_argument(
        "--workers",
        default=4,
        type=int,
        help="Number of parallel processes (default: 4)",
    )
    parser.add_argument(
        "--max_docs_per_input_file",
        default=0,
        type=int,
        help="Limit the number of docs per input file (default: all docs; ONLY DEBUGGING)",
    )
    parser.add_argument(
        "--max_input_files",
        default=0,
        type=int,
        help="Limit the number of input files (default: all files; ONLY DEBUGGING)",
    )
    parser.add_argument(
        "--max_rows_per_output_file",
        default=1024 * 1024,
        type=int,
        help="Output file settings",
    )
    parser.add_argument(
        "--max_rows_per_output_file_group",
        default=64 * 1024,
        type=int,
        help="Output file settings",
    )
    parser.add_argument(
        "--override", action="store_true", help="Override existing output files"
    )
    parser.add_argument("--debug", action="store_true", help="Verbose logging")

    args = parser.parse_args()

    logging.basicConfig(
        format="%(asctime)s - %(levelname)s - %(name)s -   %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        level=logging.DEBUG if args.debug else logging.INFO,
        handlers=[logging.StreamHandler()],
    )
    logger.info("Starting ...")

    override = args.override
    input_dir = args.input_dir
    output_dir = args.output_dir
    output_dir_path = Path(output_dir)
    workers = args.workers

    input_dir_path = Path(input_dir)
    input_glob_pattern = "*.zip"
    max_docs_per_input_file = args.max_docs_per_input_file
    max_input_files = args.max_input_files
    max_rows_per_output_file = args.max_rows_per_output_file
    max_rows_per_output_file_group = args.max_rows_per_output_file_group

    logger.info(f"Input dir: {input_dir} ({input_glob_pattern=})")
    logger.info(f"Output dir: {output_dir}")

    input_file_paths = list(sorted(input_dir_path.rglob(input_glob_pattern)))

    if max_input_files > 0:
        input_file_paths = input_file_paths[:max_input_files]

    logger.info(f"Input files: {len(input_file_paths):,} ({max_input_files=})")

    """
    BERT config

    table: "text"  #  table formatting, one of "text" or "markdown" (not implemented yet)
    reference_markers: "original" # serialization of reference markers ("original" or "author_title")
    bibliographical_section: false  # bibliographical reference section, if true it will be serialized too
    formula: "semantics"
    """
    grobid_config = GrobidConfig(
        table="text",
        reference_markers="original",
        bibliographical_section=False,
        formula="semantics",
    )
    grobid_config.max_docs_per_zip = max_docs_per_input_file

    # Document generator
    def document_generator():
        worker_args = [
            (i, len(input_file_paths), fp, grobid_config)
            for i, fp in enumerate(input_file_paths)
        ]

        if workers == 1:
            # single process
            logger.warning("Using only a single process (for debugging)")

            for current_worker_args in worker_args:
                for doc in generate_docs_from_file_path(current_worker_args):
                    if doc:
                        yield doc
        else:
            with multiprocess.Pool(workers) as pool:
                for doc in flatmap(
                    pool,
                    generate_docs_from_file_path,
                    worker_args,
                ):
                    if doc:
                        yield doc

    # Document writer
    schema = get_document_pa_schema()

    part_paths = []

    def file_visitor(written_file):
        logger.info(f"Writing to {written_file.path}")
        part_paths.append(written_file.path)

    file_options = ParquetFileFormat().make_write_options(compression="zstd")

    write_dataset(
        data=record_batch_generator(
            document_generator(),
            batch_size=1024,
            schema=schema,
        ),
        base_dir=str(output_dir_path),
        schema=schema,
        partitioning=["language"],
        format="parquet",
        file_options=file_options,
        basename_template="part-{i}.parquet",
        max_rows_per_file=max_rows_per_output_file,
        max_rows_per_group=max_rows_per_output_file_group,
        existing_data_behavior="overwrite_or_ignore",
        file_visitor=file_visitor,
        create_dir=True,
    )

    # rename files with leading zero
    # renamed_paths = []
    # total_parts = len(part_paths)
    # for part_path in part_paths:
    #     part_path = output_dir_path / part_path
    #     match = re.search(r"part-([0-9]+)\.parquet", part_path.name)
    #     if match:
    #         part = int(match.group(1))
    #         new_file_name = f"part-{1+part:04d}-of-{total_parts:04d}.parquet"
    #         new_file_path = output_dir_path / new_file_name

    #         # rename file
    #         logger.info(f"Renaming {part_path} to {new_file_name}")

    #         os.rename(part_path, new_file_path)

    #         renamed_paths.append(new_file_path)
    #     else:
    #         logger.error(f"Could not extract part number from {part_path}")

    # logger.info(f"Saved files: {renamed_paths}")

    logger.info(f"Saved files: {part_paths}")

    logger.info("done")
