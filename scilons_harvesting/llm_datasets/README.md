# llm_datasets

Data structures, writers, and configuration for the LLM dataset pipeline.

## Modules

### document.py

Defines the `Document` dataclass -- the core data structure flowing through the pipeline:

- `text` -- serialized plain text from TEI XML
- `language`, `language_score` -- fasttext language detection results
- `source_file_path`, `source_zip_content_path` -- provenance tracking
- `doi`, `authors`, `title`, `pdf_md5_hash` -- bibliographic metadata

Also provides `get_document_pa_schema()` for PyArrow/Parquet serialization.

### grobid_config.py

`GrobidConfig` dataclass controlling TEI serialization behavior:

- `formula` -- `"tex"` (raw LaTeX) or `"semantics"` (rendered symbols)
- `reference_markers` -- `"original"` or `"author_title"`
- `bibliographical_section` -- include/exclude bibliography
- `table` -- `"text"` or `"markdown"`
- `fasttext_model_path` -- path to language ID model

### writers.py

- `DiskWriter` -- base writer with file size limits and output path templating
- `ParquetWriter` -- batched Parquet output with zstd compression and automatic file splitting

### flatmap.py

`flatmap()` -- parallel processing utility using `multiprocess.Pool` with unordered result streaming. Used by `grobid_to_parquet.py` for parallel document generation.

### dataset_registry.py

Registry entry for the `ScilonsUnpaywallDataset` (lm-datasets framework integration).
