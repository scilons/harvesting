# scripts

Slurm batch job scripts and usage documentation for running pipelines on HPC clusters.

## Scripts

### grobid-to-parquet.md

Usage examples for the TEI-to-Parquet conversion pipeline, including Slurm job submission and HuggingFace Hub upload commands.

### analyze_languages.sh

Slurm batch script for language distribution analysis. Runs `analyze-dataset-languages` with sampling on 24 CPU cores, 100GB memory, 72-hour timeout.

### citation-analysis.sh

Slurm batch script for citation counting. Runs `count-tei-citations` with 24 parallel workers and CSV output.

### keywords-analysis.sh

Slurm batch script for keyword extraction. Runs `extract_tei_keywords` with 24 parallel workers and CSV output.
