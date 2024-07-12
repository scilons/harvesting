from pathlib import Path
from scilons_lm_datasets.document import get_document_pa_schema, Document
from scilons_lm_datasets.writers import ParquetWriter

from pyarrow import parquet as pq

import tempfile
import logging


def test_parquet_writer():

    with tempfile.TemporaryDirectory() as output_dir:

        output_dir_path = Path(output_dir)
        n = 10_000
        texts = ["#".join([f"doc_{i}"] * 1000) for i in range(n)]

        # write
        with ParquetWriter(
            output_folder=str(output_dir_path),
            output_filename=f"part.parquet",
            parquet_compression="zstd",
            schema=get_document_pa_schema(),
            batch_size=10,
            max_file_size=10 * 2**10,
        ) as writer:
            for i in range(n):
                writer.write(Document(text=texts[i], language="en"))

        # load
        loaded_n = 0
        for i, input_file_path in enumerate(sorted(output_dir_path.glob("*.parquet"))):
            parquet_metadata = pq.read_metadata(input_file_path)

            loaded_n += parquet_metadata.num_rows

        assert n == loaded_n


if __name__ == "__main__":
    logging.basicConfig(
        format="%(asctime)s - %(levelname)s - %(name)s -   %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        level=logging.INFO,
        handlers=[logging.StreamHandler()],
    )

    test_parquet_writer()
