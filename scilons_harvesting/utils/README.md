# utils

Utility modules shared across the pipeline.

## Modules

### lang_detector.py

Fasttext-based language detection for documents.

- `LangDetector` -- wrapper around the fasttext `lid201-model.ftz` model
- `compute_weighted_scores()` -- line-by-line detection with weighted confidence aggregation
- `get_best_lang()` -- returns the most likely language code and confidence score

The language model is expected at `resources/models/lid201-model.ftz`.

### upload_hf.py

HuggingFace Hub upload utilities with retry logic and exponential backoff.

- `upload_dir()` -- upload a directory of files
- `upload_file()` -- upload a single file

Supports uploading archives without git LFS.

### create_archives.py

Creates type-specific TAR.GZ archives from large resource hierarchies organized by UUID. Supports PDF, TEI XML, JATS XML, LaTeX sources, images, metadata, and thumbnails.

### backup_archives.py

Utility for copying specific archive types from resource hierarchies. Used for large-scale data backup operations.
