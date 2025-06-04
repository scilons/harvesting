

python -m postprocessors.scilons_pipeline \
    --input-dir /netscratch/lfoppiano/scilons/datasets/unpaywall_texts_pq_v4/eng_Latn/ \
    --slurm \
    --tasks 24 \    
    --workers 8 \
    --output-dir /netscratch/lfoppiano/scilons/datasets/unpaywall_texts_pq_v4_eng_Latn