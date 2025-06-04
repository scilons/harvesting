
Install Mamba and create a virtual environment

Run the pipeline:

```shell
python -m postprocessors.scilons_pipeline \
    --input-dir /netscratch/$USER/scilons/datasets/unpaywall_texts_pq_v4/eng_Latn/ \
    --slurm \
    --tasks 24 \    
    --workers 8 \
    --output-dir /netscratch/$USER/scilons/datasets/unpaywall_texts_pq_v4_eng_Latn
```

Check the status of the jobs:

```shell
squeue -u $USER
```

Logs are stored under `logs/` directory. 