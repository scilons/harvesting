# Extract plain text from corpus to LM training

```bash
# /netscratch/mostendorff/datasets/scilons/unpaywall/1630

python parsers/TEI2text.py --input-corpus /netscratch/mostendorff/datasets/scilons/unpaywall/1630 \
    --output /netscratch/mostendorff/datasets/scilons/texts/ \
    --config /netscratch/mostendorff/experiments/scilons-harvesting/config.yml

```

## Slurm script

```bash
# manually set evnrionment vars
export BASE_DIR="/netscratch/mostendorff/experiments/scilons-harvesting"
export ENROOT_IMAGE_DIR=/netscratch/mostendorff/enroot/
export IMAGE=$ENROOT_IMAGE_DIR/malteos_eulm_podman.sqsh  
export PYTHONPATH="/netscratch/mostendorff/experiments/lm-datasets/src"

# or source them from the config
. config.sh

# single thread => 10,000 docs = 20min
# rm  /netscratch/mostendorff/experiments/scilons-harvesting/data/scilons/texts/scilons_unpaywall.part-0001.parquet
$SRUN_CPU python -m lm_datasets.commands.lm_datasets_cli extract_text \
    scilons_unpaywall \
    $BASE_DIR/data/scilons/texts/ \
    --workers=12 \
    --output_format=parquet --output_compression zstd \
    --log_file=$BASE_DIR/data/logs/extract_scilons_unpaywall.log \
    --extra_dataset_registries=scilons_lm_datasets.dataset_registry \
    --configs $BASE_DIR/configs/lm_datasets_configs/pegasus.yml $BASE_DIR/configs/lm_datasets_configs/scilons_bert_dataset.yml 

# killed after 9,080,000 rows ... (due to time limit)
# see https://github.com/scilons/harvesting/issues/5

# backup corupted file
mv scilons_unpaywall.part-0040.parquet scilons_unpaywall.part-0040.__bak__parquet

# rename "part"
for file in `find -name "scilons_unpaywall*.parquet"`; 
do
    mv "$file" "${file/.parquet/-of-0039.parquet}"
done

# shuffle
DS="scilons_unpaywall"  && $SRUN_CPU python -u -m lm_datasets.commands.lm_datasets_cli shuffle $DS \
    --output_dir ${OUTPUT_DIR} \
    --shuffled_output_dir ${SHUFFLED_OUTPUT_DIR} \
    --output_format parquet \
    --skip_large_datasets --seed 0 --min_file_size_for_buffered_shuffling 0 \
    --output_compression zstd --log_file ${BASE_DIR}/data/logs/shuffle_specific_no_size_limit_$DS.log \
    --extra_dataset_registries=scilons_lm_datasets.dataset_registry \
    --configs $BASE_DIR/configs/lm_datasets_configs/pegasus.yml $BASE_DIR/configs/lm_datasets_configs/scilons_dataset.yml 

# copied existing datasets
DS_IDS="math_amps colossal_oscar_2023-23_en wiki_en"
for DS_ID in $DS_IDS
do
    echo "Copying shuffled files for $DS_ID  ..."
    cp /netscratch/mostendorff/datasets/lm-datasets_data/euro_dataset_v1_shuffled/${DS_ID}* $SHUFFLED_OUTPUT_DIR
done

# compose dataset
$SRUN_CPU python -m lm_datasets.compose_dataset \
    --split=train \
    --shuffled_output_dir=$SHUFFLED_OUTPUT_DIR \
    --composed_dataset_dir=$COMPOSED_DATASET_DIR \
    --extra_dataset_registries=scilons_lm_datasets.dataset_registry \
    --configs $BASE_DIR/configs/lm_datasets_configs/pegasus.yml $BASE_DIR/configs/lm_datasets_configs/scilons_dataset.yml \
    --save_dataset_ids --output_batch_size 10000 --input_batch_size 100

$SRUN_CPU python -m lm_datasets.compose_dataset \
    --split=validation \
    --shuffled_output_dir=$SHUFFLED_OUTPUT_DIR \
    --composed_dataset_dir=$COMPOSED_DATASET_DIR \
    --extra_dataset_registries=scilons_lm_datasets.dataset_registry \
    --configs $BASE_DIR/configs/lm_datasets_configs/pegasus.yml $BASE_DIR/configs/lm_datasets_configs/scilons_dataset.yml \
    --save_dataset_ids --output_batch_size 10000 --input_batch_size 100
```