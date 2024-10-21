# Convert Grobid TEI to Parquet

Usage:

```bash
python -m scilons_harvesting.grobid_to_parquet \
    --input_dir=<path to grobid files in zip archives> \
    --output_dir=<base output directory> \
    --workers=24 \
    --max_input_files=100

# debugging
python -m scilons_harvesting.grobid_to_parquet --input_dir=/netscratch/mostendorff/datasets/scilons/unpaywall \
            --output_dir=./data/scilon_unpaywall_pq_test_with_procs/ \
            --max_input_files=10 \
            --max_docs_per_input_file=1_000 \
            --shuffle_input_files --workers=5 --override
```

Via Slurm:

```bash
$SRUN_CPU --time 3-00:00:00 python -m scilons_harvesting.grobid_to_parquet \
    --input_dir=/netscratch/mostendorff/datasets/scilons/unpaywall \
    --output_dir=/netscratch/mostendorff/datasets/scilons/unpaywall_texts_pq_v2 \
    --workers=24 --max_input_files=100 --shuffle_input_files 

$SRUN_12xCPUS --time 3-00:00:00 python -m scilons_harvesting.grobid_to_parquet \
    --input_dir=/netscratch/mostendorff/datasets/scilons/unpaywall \
    --output_dir=/netscratch/mostendorff/datasets/scilons/unpaywall_texts_pq_v2 \
    --workers=12 --max_input_files=100 --shuffle_input_files 
```

## Upload to HF

```bash
$SRUN_CPU huggingface-cli upload malteos/testsci /netscratch/mostendorff/datasets/scilons/unpaywall_texts_pq data --include="*/001_part.parquet" --repo-type=dataset

$SRUN_12xCPUS huggingface-cli upload malteos/tmp4c-2 /netscratch/mostendorff/datasets/scilons/unpaywall_texts_pq_v2 data --include="*/*.parquet" --repo-type=dataset

```

## Update dataset card based on Parquet files

See clean-colossal-oscar repo!