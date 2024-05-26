# Convert Grobid TEI to Parquet

```bash
$SRUN_CPU --time 3-00:00:00 python -m scilons_lm_datasets.grobid_to_parquet \
    --input_dir=/netscratch/mostendorff/datasets/scilons/unpaywall \
    --output_dir=/netscratch/mostendorff/datasets/scilons/unpaywall_texts_pq \
    --workers=12 --max_input_files=100
```