#!/bin/bash
#SBATCH --job-name=lang_analysis
#SBATCH --partition=batch,RTX3090,RTXA6000,V100-32GB
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=24
#SBATCH --mem=100G
#SBATCH --time=72:00:00
#SBATCH --output=logs/lang_analysis.log
#SBATCH --error=logs/lang_analysis.log

export PYTHONPATH="."

srun --container-image=/netscratch/$USER/enroot/harvesting-datatrove.sqsh \
    --container-mounts=/netscratch:/netscratch,$HOME:$HOME,/ds-slt:/ds-slt \
    --container-workdir=/netscratch/$USER/scilons/harvesting \
    --export=ALL \
    ./.venv/bin/python statistics/analyze_dataset_languages.py \
    --local-path /netscratch/$USER/scilons/datasets/unpaywall_texts_pq_v4/eng_Latn \
    --sample 0.01 \
    --output /netscratch/$USER/scilons/harvesting/language_distribution_sample.csv \
    --verbose
