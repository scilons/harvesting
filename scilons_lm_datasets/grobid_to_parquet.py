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
from collections import Counter
import json
import logging
from pathlib import Path
from typing import Any, Dict, Generator, Iterable

from parsers.TEI2text import create_reference_map, convert_tei_file
import zipfile

from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from queue import Queue
from concurrent.futures import as_completed

from scilons_lm_datasets.writers import ParquetWriter
from scilons_lm_datasets.document import Document, get_document_pa_schema
from scilons_lm_datasets.grobid_config import GrobidConfig

logger = logging.getLogger(__name__)

STOP_SIGNAL = "stop"


def split(a, n):
    k, m = divmod(len(a), n)
    return (a[i * k + min(i, m) : (i + 1) * k + min(i + 1, m)] for i in range(n))


def generate_docs_from_file_path(
    input_file_path: Path, config: GrobidConfig
) -> Generator[Document, None, None]:
    """
    Extract texts from ZIP file (GROBID output).
    """
    texts = []
    the_config = {
        "table": config.table,
        "reference_markers": config.reference_markers,
        "bibliographical_section": config.bibliographical_section,
        "formula": config.formula,
        "hf_token": config.hf_token,
    }

    logger.info("Reading from %s", input_file_path)
    doc_counter = 0

    with zipfile.ZipFile(input_file_path, "r") as archive:
        for i, info in enumerate(archive.infolist()):
            tei_file_in_zip = info.filename
            if not tei_file_in_zip.endswith(".tei.xml") or tei_file_in_zip.startswith(
                "__"
            ):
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
                    tei_doc = convert_tei_file(
                        tei_content_in_zip,
                        config=the_config,
                        reference_map=map_reference,
                    )
                    if tei_doc == None:
                        continue
                    text, lang = tei_doc
                    yield Document(text=text, language=lang)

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
                logger.info("Errors parsing: %s (%s)", input_file_path, e)


def file_paths_to_docs_producer_threaded(
    file_paths: Iterable[Path],
    queue_or_lang_to_queue: Dict[str, Queue] | Queue,
    grobid_config: GrobidConfig,
    producer_idx=0,
) -> dict[str, Any]:
    """
    Read ZIP files and write documents to language-specfic queue.

    Returns stats
    """
    docs_per_file = Counter()
    docs_per_language = Counter()

    for file_path in file_paths:
        for doc in generate_docs_from_file_path(file_path, grobid_config):
            lang = (
                doc.language
                if doc.language in grobid_config.languages
                else grobid_config.default_language_code
            )
            if isinstance(queue_or_lang_to_queue, dict):
                queue_or_lang_to_queue[lang].put(doc)
            else:
                queue_or_lang_to_queue.put(doc)

            docs_per_file[str(file_path)] = 1
            docs_per_language[doc.language] = 1

    stats = {
        "file_paths": [str(p) for p in file_paths],
        "producer_idx": producer_idx,
        "docs_per_file": dict(docs_per_file),
    }
    return stats


def docs_to_parquet_consumer_threaded(
    output_dir_path,
    lang,
    queue,
    batch_size=1024,
    max_file_size=5 * 2**30,  # 5GB
    compression="zstd",
) -> Dict[str, Any]:
    """ """
    lang_output_dir_path = output_dir_path / lang
    file_id_counter = {}
    logger.info(f"Starting writer to {lang_output_dir_path} for {lang=}")

    with ParquetWriter(
        output_folder=str(lang_output_dir_path),
        output_filename=f"part.parquet",
        parquet_compression=compression,
        schema=get_document_pa_schema(),
        batch_size=batch_size,
        max_file_size=max_file_size,
    ) as writer:

        # def generate_docs():
        docs_count = 0
        for doc in iter(queue.get, STOP_SIGNAL):
            if doc == STOP_SIGNAL:
                logger.info(f"Consumer received stop: {lang}")
                break

            writer.write(doc)
            docs_count += 1

        file_id_counter = dict(writer.file_id_counter)

    logger.info(f"Closing writer to {output_dir_path} for {lang=}")

    stats = {
        "lang": lang,
        "docs_count": docs_count,
        "file_id_counter": file_id_counter,
    }
    return stats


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

    lang_to_queue = {
        l: Queue()
        for l in grobid_config.languages + [grobid_config.default_language_code]
    }
    # queue = Queue()

    logger.info(f"Language queues: {len(lang_to_queue)}")
    producer_workers = workers  # defined by arg
    consumer_workers = len(lang_to_queue)
    max_workers = producer_workers + consumer_workers
    file_paths_per_producers = list(split(input_file_paths, producer_workers))
    logger.info(f"Workers: {producer_workers=}, {producer_workers=}, {max_workers=}")

    producer_futures = []
    consumer_futures = []

    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        # with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Producers
        for producer_idx, file_paths_per_producer in enumerate(
            file_paths_per_producers
        ):
            producer_future = executor.submit(
                file_paths_to_docs_producer_threaded,
                file_paths_per_producer,
                lang_to_queue,
                grobid_config,
                producer_idx,
            )
            producer_futures.append(producer_future)  # producer stats

        # Consumers
        for lang, queue in lang_to_queue.items():  # one consumer for each lang
            consumer_future = executor.submit(
                docs_to_parquet_consumer_threaded, output_dir_path, lang, queue
            )
            consumer_futures.append(consumer_future)  # consumer stats

        # send stop to queue
        stats = []
        for producer_future in as_completed(producer_futures):
            stats.append(producer_future.result())
        # after all prodcuer futures are completed -> send stop
        for lang, queue in lang_to_queue.items():
            queue.put(STOP_SIGNAL)

        logger.info("All producers completed.")

        # collect worker stats
        for consumer_future in as_completed(consumer_futures):  # 2
            stats.append(consumer_future.result())

        # Save stats
        stats_path = output_dir_path / "stats.json"
        stats_json = json.dumps(stats, indent=4)
        logger.info(f"Stats: {stats_json} saved to {stats_path}")

        with open(stats_path, "w") as f:
            f.write(stats_json)

    logger.info("done")
