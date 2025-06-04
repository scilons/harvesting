#!/bin/bash

# load config via: $ . scripts/extract-lm-dataset/config_lfoppiano.sh

set -x

export BASE_DIR="/netscratch/lfoppiano/scilons/harvesting"
export ENROOT_IMAGE_DIR=/netscratch/lfoppiano/enroot/
export IMAGE=$ENROOT_IMAGE_DIR/harvesting.sqsh

#export PYTHONPATH="/netscratch/lfoppiano/experiments/lm-datasets/src:/netscratch/mostendorff/experiments/NeMo:${BASE_DIR}"

#export TOKENIZER_PATH="/netscratch/mostendorff/datasets/huggingface_transformers/pytorch/scibert-scivocab-uncased"

export ANY_PARTITION="batch,V100-16GB,V100-32GB,RTX3090"

export SLURM_MEM_PER_CPU="10GB"
export SLURM_MEM="150GB"

export SRUN_CPU="srun -K \
    --container-mounts=/netscratch:/netscratch,$HOME:$HOME,/ds-slt:/ds-slt --container-workdir=${BASE_DIR} --container-image=$IMAGE \
      --ntasks=1 --nodes=1 --cpus-per-task=24 --mem-per-cpu=${SLURM_MEM_PER_CPU} --partition=${ANY_PARTITION}  --time=3-00:00:00 --export ALL"

export SRUN_12xCPUS="srun -K \
    --container-mounts=/netscratch:/netscratch,$HOME:$HOME,/ds-slt:/ds-slt --container-workdir=${BASE_DIR} --container-image=$IMAGE \
    --ntasks=1 --nodes=1 --cpus-per-task=12 --mem-per-cpu=${SLURM_MEM_PER_CPU} --partition=${ANY_PARTITION}  --time=3-00:00:00 --export ALL"

export OUTPUT_DIR=${BASE_DIR}/data/scilons/texts
export SHUFFLED_OUTPUT_DIR=${BASE_DIR}/data/scilons/texts_shuffled
export COMPOSED_DATASET_DIR=${BASE_DIR}/data/scilons/composed
export TOKENIZED_DATASET_DIR=${BASE_DIR}/data/scilons/tokenized

set +x