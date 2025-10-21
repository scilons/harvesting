#!/bin/bash
#SBATCH --job-name=citation_analysis
#SBATCH --partition=batch  # or your cluster's CPU partition name
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=24
#SBATCH --mem=100G  # Adjust memory based on your needs
#SBATCH --time=72:00:00
#SBATCH --output=logs/citation_analysis.log
#SBATCH --error=logs/citation_analysis.log

# Run the enhanced citation analysis
srun --container-image=/netscratch/$USER/enroot/harvesting-datatrove.sqsh \
    --container-mounts=/netscratch:/netscratch,$HOME:$HOME,/ds-slt:/ds-slt \
    --container-workdir=/netscratch/$USER/scilons/harvesting \
    --export=ALL \
    python scilons_harvesting/count_tei_citations.py \
    --input-dir /ds-slt/sci-LLM/scilons/unpaywall \
    --workers 24 \
    --output /netscratch/$USER/scilons/harvesting/citation_analysis_results.csv \
    --verbose

echo "Citation analysis completed successfully!"