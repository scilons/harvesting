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
# workers = cpus
$SRUN_CPU python -m lm_datasets.commands.lm_datasets_cli extract_text \
    scilons_unpaywall \
    $BASE_DIR/data/scilons/texts/ \
    --workers=24 \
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
    --configs $BASE_DIR/configs/lm_datasets_configs/pegasus.yml $BASE_DIR/configs/lm_datasets_configs/scilons_bert_dataset.yml 

# copied existing datasets
DS_IDS="math_amps colossal_oscar_2023-23_en wiki_en"
for DS_ID in $DS_IDS
do
    echo "Copying shuffled files for $DS_ID  ..."
    cp /netscratch/mostendorff/datasets/lm-datasets_data/euro_dataset_v1_shuffled/${DS_ID}* $SHUFFLED_OUTPUT_DIR
done

# compose dataset
$SRUN_CPU python -m lm_datasets.commands.lm_datasets_cli compose \
    --split=train \
    --shuffled_output_dir=$SHUFFLED_OUTPUT_DIR \
    --composed_dataset_dir=$COMPOSED_DATASET_DIR \
    --extra_dataset_registries=scilons_lm_datasets.dataset_registry \
    --configs $BASE_DIR/configs/lm_datasets_configs/pegasus.yml $BASE_DIR/configs/lm_datasets_configs/scilons_bert_dataset.yml \
    --save_dataset_ids --output_batch_size 10000 --input_batch_size 100

$SRUN_CPU python -m lm_datasets.commands.lm_datasets_cli compose \
    --split=validation \
    --shuffled_output_dir=$SHUFFLED_OUTPUT_DIR \
    --composed_dataset_dir=$COMPOSED_DATASET_DIR \
    --extra_dataset_registries=scilons_lm_datasets.dataset_registry \
    --configs $BASE_DIR/configs/lm_datasets_configs/pegasus.yml $BASE_DIR/configs/lm_datasets_configs/scilons_bert_dataset.yml \
    --save_dataset_ids --output_batch_size 10000 --input_batch_size 100
```

## Tokenize via NEMO Megatron -------> does not work now

(Original) Example script to preprocess the loose JSON file for BERT model

```bash
# python scripts/nlp_language_modeling/preprocess_data_for_megatron.py \
#     --input=PATH_TO_THE_RETRIEVAL_DB_LOOSE_JSON_FILE \
#     --json-keys=text \
#     --vocab-file=PATH_TO_VOCAB_FILE \
#     --dataset-impl=mmap \
#     --output-prefix=YOUR_DATA_PREFIX \
#     --tokenizer-library=megatron \
#     --tokenizer-type=BertWordPieceCase \
#     --split-sentences \
#     --workers=48
```

(lm-datasets)

```bash
# DO NOT USE Mistral tokenizer for BERT model -> NO MASK TOKEN
# "Mistral-7B-v0.1" -> "scibert-scivocab-uncased"
# srun -K \
#   --container-mounts=/netscratch:/netscratch,$HOME:$HOME --container-workdir=${BASE_DIR} --container-image=$IMAGE \
#   --ntasks=1 --nodes=1 -p ${ANY_PARTITION} --mem=${SLURM_MEM} --cpus-per-task=48 --export ALL \
#   /netscratch/mostendorff/experiments/venv/lm-datasets/bin/python -m lm_datasets.megatron_tokenize_parquet_dataset \
#     --input=${SHUFFLED_OUTPUT_DIR}/scilons_unpaywall.part-0001-of-0092.shuffled.parquet \
#     --json-keys=text \
#     --parquet_text_column=text \
#     --tokenizer-library=huggingface \
#     --tokenizer-type=/netscratch/mostendorff/datasets/huggingface_transformers/pytorch/scibert-scivocab-uncased \
#     --dataset-impl=mmap \
#     --output-prefix=${TOKENIZED_DATASET_DIR}/huggingface__scibert-scivocab-uncased/scilons_unpaywall.part-0001-of-0092 \
#     --workers=32

```

## Tokenize via lm-datasets.hf_tokenize_parquet_dataset

```bash
# training set
# --cpus-per-task=32 --num_proc=32: 50% CPU util
# --cpus-per-task=32 --num_proc=42: 40% CPU util
# --cpus-per-task=32 --num_proc=24: 50% CPU util

SPLIT="train" && srun -K \
    --container-mounts=/netscratch:/netscratch,$HOME:$HOME --container-workdir=${BASE_DIR} --container-image=$IMAGE \
    --ntasks=1 --nodes=1 --partition ${ANY_PARTITION} --mem=150GB --cpus-per-task=32 --export ALL --time=3-00:00:00 \
    /netscratch/mostendorff/experiments/venv/lm-datasets/bin/python -m lm_datasets.hf_tokenize_parquet_dataset \
        --tokenizer_name_or_path=/netscratch/mostendorff/datasets/huggingface_transformers/pytorch/scibert-scivocab-uncased/  \
        --dataset_dir=${COMPOSED_DATASET_DIR} \
        --dataset_glob="${SPLIT}.part-*.parquet"  \
        --output_path_prefix=${TOKENIZED_DATASET_DIR}/huggingface__scibert-scivocab-uncased/${SPLIT}  \
        --text_column_name=text  \
        --do_group  \
        --verbose \
        --return_token_type_ids \
        --output_format=arrow \
        --max_seq_length=512  \
        --batch_size=1000  \
        --num_proc=32  \
        --override

# validation set

SPLIT="validation" && srun -K \
    --container-mounts=/netscratch:/netscratch,$HOME:$HOME --container-workdir=${BASE_DIR} --container-image=$IMAGE \
    --ntasks=1 --nodes=1 --partition ${ANY_PARTITION} --mem=100GB --cpus-per-task=24 --export ALL \
    /netscratch/mostendorff/experiments/venv/lm-datasets/bin/python -m lm_datasets.hf_tokenize_parquet_dataset \
        --tokenizer_name_or_path=/netscratch/mostendorff/datasets/huggingface_transformers/pytorch/scibert-scivocab-uncased/  \
        --dataset_dir=${COMPOSED_DATASET_DIR} \
        --dataset_glob="${SPLIT}.part-*.parquet"  \
        --output_path_prefix=${TOKENIZED_DATASET_DIR}/huggingface__scibert-scivocab-uncased/${SPLIT}  \
        --text_column_name=text  \
        --do_group  \
        --verbose \
        --return_token_type_ids \
        --output_format=arrow \
        --max_seq_length=512  \
        --batch_size=1000  \
        --num_proc=24  \
        --override
    
```