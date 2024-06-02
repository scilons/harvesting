# Convert Grobid TEI to Parquet

```bash
$SRUN_CPU --time 3-00:00:00 python -m scilons_lm_datasets.grobid_to_parquet_with_processes \
    --input_dir=/netscratch/mostendorff/datasets/scilons/unpaywall \
    --output_dir=/netscratch/mostendorff/datasets/scilons/unpaywall_texts_pq \
    --workers=24 --max_input_files=100
```

## Upload to HF

```bash
$SRUN_CPU huggingface-cli upload malteos/testsci /netscratch/mostendorff/datasets/scilons/unpaywall_texts_pq data --include="*/001_part.parquet" --repo-type=dataset

```