# scilons_harvesting

Core Python package for converting scientific papers from GROBID TEI XML into LLM training datasets.

## Overview

This package provides:

1. **TEI XML parsing** (`parsers/`) -- SAX-based streaming parser that converts GROBID, Pub2TEI, and LaTeXML TEI XML into plain text with configurable serialization options.

2. **Parquet conversion** (`grobid_to_parquet.py`) -- Reads ZIP archives of TEI files, applies language detection via fasttext, and writes language-partitioned Parquet files using PyArrow. Supports parallel processing via the `multiprocess` library.

3. **LLM dataset utilities** (`llm_datasets/`) -- Document dataclass, Parquet writers with batching and file splitting, configuration management, and parallel flatmap.

4. **Utility modules** (`utils/`) -- Language detection, HuggingFace Hub uploads, and archive management.

## Subpackages

| Directory | Description |
|-----------|-------------|
| `parsers/` | TEI XML to plain text conversion (SAX parser) |
| `llm_datasets/` | Document schema, writers, config, and parallel processing |
| `utils/` | Language detection, HF uploads, archive creation |

## Key entry point

```bash
python -m scilons_harvesting.grobid_to_parquet \
    --input_dir=<path to TEI ZIP files> \
    --output_dir=<output directory> \
    --workers=24
```

See the root [README.md](../README.md) for full installation and usage instructions.
