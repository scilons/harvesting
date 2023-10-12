# Extract plain text from corpus to LM training

```bash
# /netscratch/mostendorff/datasets/scilons/unpaywall/1630

python parsers/TEI2text.py --input-corpus /netscratch/mostendorff/datasets/scilons/unpaywall/1630 \
    --output /netscratch/mostendorff/datasets/scilons/texts/ \
    --config /netscratch/mostendorff/experiments/scilons-harvesting/config.yml

```

## Slurm script

```bash
export BASE_DIR="/netscratch/mostendorff/experiments/scilons-harvesting"
export ENROOT_IMAGE_DIR=/netscratch/mostendorff/enroot/
export IMAGE=$ENROOT_IMAGE_DIR/malteos_eulm_podman.sqsh  
export PYTHONPATH="/netscratch/mostendorff/experiments/lm-datasets/src"

# single thread => 10,000 docs = 20min
# rm  /netscratch/mostendorff/experiments/scilons-harvesting/data/scilons/texts/scilons_unpaywall.part-0001.parquet
srun -K \
    --container-mounts=/netscratch:/netscratch,$HOME:$HOME --container-workdir=${BASE_DIR} --container-image=$IMAGE \
    --ntasks=1 --nodes=1 --cpus-per-task=9 --mem-per-cpu=10GB -p batch --export ALL python -m lm_datasets.extract_plaintext scilons_unpaywall \
    /netscratch/mostendorff/experiments/scilons-harvesting/data/scilons/texts/ \
    --workers=24 \
    --output_format=parquet --output_compression zstd \
    --log_file=/netscratch/mostendorff/experiments/scilons-harvesting/data/logs/extract_scilons_unpaywall.log \
    --extra_dataset_registries=scilons_lm_datasets.dataset_registry \
    --configs /netscratch/mostendorff/experiments/eulm/lm_datasets_configs/pegasus.yml 
```