# postprocessors

Data cleaning and preparation pipelines built on the [datatrove](https://github.com/huggingface/datatrove) framework.

## Setup

Create a `.env` file (required for HuggingFace access and macOS fork safety):

```bash
HUGGINGFACEHUB_API_TOKEN={YOUR_TOKEN}
OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
```

## Pipelines

### scilons_pipeline.py

Main postprocessing pipeline that applies quality filtering, deduplication, and PII removal to the Parquet dataset produced by `grobid_to_parquet`.

**Stages:**
1. Gopher quality filtering (word length, diversity, stopword ratio)
2. Language score filtering (> 0.8 threshold)
3. MinHash deduplication (signature, clustering, filtering)
4. PII removal

**Usage:**

```bash
# Local execution
python -m postprocessors.scilons_pipeline \
    --input-dir /path/to/parquet/eng_Latn/ \
    --output-dir /path/to/output

# Slurm cluster execution
python -m postprocessors.scilons_pipeline \
    --input-dir /path/to/parquet/eng_Latn/ \
    --output-dir /path/to/output \
    --slurm --tasks 24 --workers 8
```

### scilons_statistics.py

Computes dataset statistics using datatrove stat processors: token counts, line/paragraph/sentence/word stats, and document-level metrics.

```bash
python -m postprocessors.scilons_statistics \
    --input-dir /path/to/parquet/ \
    --output-dir /path/to/stats/
```

### partition_dataset.py

Train/test split (80/20, seed=42) and push to HuggingFace Hub.

### generate_hf_dataset_card.py

Auto-generates HuggingFace dataset cards with metadata, statistics, and usage instructions from Parquet schema analysis.

## Additional documentation

See [datatrove.md](datatrove.md) for Slurm execution details.
