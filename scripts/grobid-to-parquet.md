# Convert Grobid TEI to Parquet

Usage:

```bash
python -m scilons_lm_datasets.grobid_to_parquet_with \
    --input_dir=<path to grobid files in zip archives> \
    --output_dir=<base output directory> \
    --workers=24 \
    --max_input_files=100
```

Via Slurm:

```bash
$SRUN_CPU --time 3-00:00:00 python -m scilons_lm_datasets.grobid_to_parquet \
    --input_dir=/netscratch/mostendorff/datasets/scilons/unpaywall \
    --output_dir=/netscratch/mostendorff/datasets/scilons/unpaywall_texts_pq \
    --workers=24 --max_input_files=100
```

## Upload to HF

```bash
$SRUN_CPU huggingface-cli upload malteos/testsci /netscratch/mostendorff/datasets/scilons/unpaywall_texts_pq data --include="*/001_part.parquet" --repo-type=dataset

```

## Update dataset card based on Parquet files

See clean-colossal-oscar repo!