from collections import Counter, defaultdict
import dataclasses
import logging
from typing import IO, Callable

from datatrove.io import DataFolderLike
import os.path
from abc import abstractmethod
from collections import Counter
from string import Template
from typing import IO, Callable

from datatrove.io import DataFolderLike, get_datafolder


from scilons_lm_datasets.document import Document

logger = logging.getLogger(__name__)


class DiskWriter(object):
    """
        Base writer block to save data to disk.

    Args:
        output_folder: a str, tuple or DataFolder where data should be saved
        output_filename: the filename to use when saving data, including extension. Can contain placeholders such as `${rank}` or metadata tags `${tag}`
        adapter: a custom function to "adapt" the Document format to the desired output format
    """

    default_output_filename: str = None

    def __init__(
        self,
        output_folder: DataFolderLike,
        output_filename: str = None,
        # compression: str | None = "infer",
        mode: str = "wt",
        # expand_metadata: bool = False,
        max_file_size: int = -1,  # in bytes. -1 for unlimited
    ):
        super().__init__()
        # self.compression = compression
        self.output_folder = get_datafolder(output_folder)
        output_filename = output_filename or self.default_output_filename
        # if self.compression == "gzip" and not output_filename.endswith(".gz"):
        #     output_filename += ".gz"
        self.max_file_size = max_file_size
        self.file_id_counter = Counter()
        if self.max_file_size > 0 and mode != "wb":
            raise ValueError(
                "Can only specify `max_file_size` when writing in binary mode!"
            )
        self.output_filename = Template(output_filename)
        self.output_mg = self.output_folder.get_output_file_manager(
            mode=mode,  # compression=compression
        )
        # self.expand_metadata = expand_metadata

    def __enter__(self):
        return self

    def close(self):
        # logger.info("DiskWriter close")
        self.output_mg.close()

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def _get_output_filename(
        self, document: Document, rank: int | str = 0, **kwargs
    ) -> str:
        """
            Get the output path for a given document, based on any possible tag replacement.
            Example filename with `rank` tag: "${rank}.jsonl.gz"
            Tags replaced:
            - `rank`: rank of the current worker. Important as to avoid multiple workers writing to the same file
            - `id`: the document's id
            - metadata: any metadata field can be replaced directly
            - kwargs: any additional kwargs passed to this function
        Args:
            document: the document for which the output path should be determined
            rank: the rank of the current worker
            **kwargs: any additional tags to replace in the filename

        Returns: the final replaced path for this document

        """
        return self.output_filename.substitute(
            {
                "rank": str(rank).zfill(5),
                # "id": document.id,
                # **document.metadata,
                **kwargs,
            }
        )

    @abstractmethod
    def _write(self, document: dict, file_handler: IO, filename: str):
        """
        Main method that subclasses should implement. Receives an adapted (after applying self.adapter) dictionary with data to save to `file_handler`
        Args:
            document: dictionary with the data to save
            file_handler: file_handler where it should be saved
            filename: to use as a key for writer helpers and other data
        Returns:

        """
        raise NotImplementedError

    def _on_file_switch(self, _original_name, old_filename, _new_filename):
        """
            Called when we are switching file from "old_filename" to "new_filename" (original_name is the filename
            without 000_, 001_, etc)
        Args:
            _original_name: name without file counter
            old_filename: old full filename
            _new_filename: new full filename

        """
        # logger.info("DiskWriter file switch")
        self.output_mg.pop(old_filename).close()

    def _get_filename_with_file_id(self, filename):
        """
            Prepend a file id to the base filename for when we are splitting files at a given max size
        Args:
            filename: filename without file id

        Returns: formatted filename

        """
        return f"{os.path.dirname(filename)}/{self.file_id_counter[filename]:03d}_{os.path.basename(filename)}"

    def write(self, document: Document | dict, rank: int = 0, **kwargs):
        """
        Top level method to write a `Document` to disk. Will compute its output filename, adapt it to desired output format, write it and save stats.
        Args:
            document:
            rank:
            **kwargs: for the filename

        Returns:

        """
        original_name = output_filename = self._get_output_filename(
            document, rank, **kwargs
        )
        # we possibly have to change file
        if self.max_file_size > 0:
            # get size of current file
            output_filename = self._get_filename_with_file_id(original_name)
            # we have to switch file!
            if self.output_mg.get_file(output_filename).tell() >= self.max_file_size:
                self.file_id_counter[original_name] += 1
                new_output_filename = self._get_filename_with_file_id(original_name)
                self._on_file_switch(
                    original_name, output_filename, new_output_filename
                )
                output_filename = new_output_filename

        # actually write
        if isinstance(document, Document):
            # convert document to dict
            document = dataclasses.asdict(document)

        self._write(document, self.output_mg.get_file(output_filename), original_name)
        # self.stat_update(self._get_output_filename(document, "XXXXX", **kwargs))
        # self.stat_update(StatHints.total)
        # self.update_doc_stats(document)


class ParquetWriter(DiskWriter):
    default_output_filename: str = "${rank}.parquet"

    def __init__(
        self,
        output_folder: DataFolderLike,
        output_filename: str = None,
        parquet_compression: str | None = None,
        # adapter: Callable = None,
        batch_size: int = 1000,
        # expand_metadata: bool = False,
        max_file_size: int = 5 * 2**30,  # 5GB
        schema=None,
    ):
        super().__init__(
            output_folder,
            output_filename,
            # compression,
            # adapter,
            mode="wb",
            # expand_metadata=expand_metadata,
            max_file_size=max_file_size,
        )
        self._writers = {}
        self._batches = defaultdict(list)
        self._file_counter = Counter()
        self.batch_size = batch_size
        self.schema = schema
        self.parquet_compression = parquet_compression

    def _on_file_switch(self, original_name, old_filename, new_filename):
        """
            Called when we are switching file from "old_filename" to "new_filename" (original_name is the filename
            without 000_, 001_, etc)
        Args:
            original_name: name without file counter
            old_filename: old full filename
            new_filename: new full filename
        """
        # logger.info(
        #     "ParquetWriter _on_file_switch %s %s %s",
        #     original_name,
        #     old_filename,
        #     new_filename,
        # )
        self._writers.pop(original_name).close()
        super()._on_file_switch(original_name, old_filename, new_filename)

    def _write_batch(self, filename):
        if not self._batches[filename]:
            return
        import pyarrow as pa

        # prepare batch
        batch = pa.RecordBatch.from_pylist(
            self._batches.pop(filename), schema=self.schema
        )
        # write batch
        self._writers[filename].write_batch(batch)

    def _write(self, document: dict, file_handler: IO, filename: str):
        import pyarrow as pa
        import pyarrow.parquet as pq

        # if self.schema is None:
        #     # auto infer schema
        #     schema = pa.RecordBatch.from_pylist([document]).schema
        # else:
        #     schema = self.schema

        if filename not in self._writers:
            self._writers[filename] = pq.ParquetWriter(
                file_handler, schema=self.schema, compression=self.parquet_compression
            )
        self._batches[filename].append(document)
        if len(self._batches[filename]) == self.batch_size:
            self._write_batch(filename)

    def close(self):
        # logger.info("ParquetWriter close")
        for filename in list(self._batches.keys()):
            self._write_batch(filename)
        for writer in self._writers.values():
            writer.close()
        self._batches.clear()
        self._writers.clear()
        super().close()
