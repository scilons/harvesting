# statistics

CLI tools for analyzing TEI XML datasets and computing metrics.

## Tools

### count-tei-citations

Count documents and citation edges/nodes from ZIP archives of TEI XML files. Uses parallel SAX parsing for memory efficiency.

```bash
count-tei-citations --input-dir /path/to/zip/files --workers 12 --output results.csv
```

See [README_count_citations.md](README_count_citations.md) for detailed documentation.

### extract_tei_keywords.py

Extract and aggregate keywords from TEI XML headers across ZIP archives. Generates keyword frequency distributions with CSV export.

```bash
python -m statistics.extract_tei_keywords --input-dir /path/to/zip/files --workers 12 --output keywords.csv
```

### analyze-dataset-languages

Analyze language distribution in Parquet datasets. Supports metadata-only (fast), memory-constrained, and sampling analysis modes.

```bash
analyze-dataset-languages --input-dir /path/to/parquet/ --verbose
```

Requires additional dependencies listed in `requirements_dataset_analysis.txt`.

### count_tokens.py

Compute token statistics from JSON summaries produced by the datatrove statistics pipeline.

```bash
python -m statistics.count_tokens
```

Reads from `resources/token_stats/summary/token_count/`.

### visualize_token_stats.py

Generate matplotlib visualizations of token distribution from statistics JSON files.

```bash
python -m statistics.visualize_token_stats
```

## CLI entry points

Two tools are registered as CLI commands in `pyproject.toml`:

- `count-tei-citations` -> `statistics.count_tei_citations:main`
- `analyze-dataset-languages` -> `statistics.analyze_dataset_languages:main`
