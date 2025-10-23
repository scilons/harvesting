#!/bin/bash
#SBATCH --job-name=keywords_analysis
#SBATCH --partition=batch,RTX3090,RTXA6000,V100-32GB
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=24
#SBATCH --mem=100G
#SBATCH --time=72:00:00
#SBATCH --output=logs/keywords_analysis.log
#SBATCH --error=logs/keywords_analysis.log

# Run the enhanced citation analysis
srun --container-image=/netscratch/$USER/enroot/harvesting-datatrove.sqsh \
    --container-mounts=/netscratch:/netscratch,$HOME:$HOME,/ds-slt:/ds-slt \
    --container-workdir=/netscratch/$USER/scilons/harvesting \
    --export=ALL \
    python statistics/extract_tei_keywords.py \
    --input-dir /ds-slt/sci-LLM/scilons/unpaywall \
    --workers 24 \
    --output /netscratch/$USER/scilons/harvesting/keywords_analysis_results.csv \

echo "Citation analysis completed successfully!"