#!/bin/bash

# load config via: $ . scripts/extract-lm-dataset/config.sh

set -x

export BASE_DIR="/netscratch/mostendorff/experiments/scilons-harvesting"
export ENROOT_IMAGE_DIR=/netscratch/mostendorff/enroot/
export IMAGE=$ENROOT_IMAGE_DIR/malteos_eulm_podman.sqsh

export PYTHONPATH="/netscratch/mostendorff/experiments/lm-datasets/src:${BASE_DIR}"

export TOKENIZER_PATH="/netscratch/mostendorff/datasets/huggingface_transformers/pytorch/scibert-scivocab-uncased"

export SRUN_CPU="srun -K \
    --container-mounts=/netscratch:/netscratch,$HOME:$HOME --container-workdir=${BASE_DIR} --container-image=$IMAGE \
    --ntasks=1 --nodes=1 --cpus-per-task=12 --mem-per-cpu=10GB -p batch,V100-16GB,V100-32GB,RTX6000,RTX3090 --time=3-00:00:00 --export ALL"

export OUTPUT_DIR=${BASE_DIR}/data/scilons/texts/
export SHUFFLED_OUTPUT_DIR=${BASE_DIR}/data/scilons/texts_shuffled/
export COMPOSED_DATASET_DIR=${BASE_DIR}/data/scilons/composed/

set +x