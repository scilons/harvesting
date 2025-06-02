srun  \
    --container-mounts=/netscratch:/netscratch,$HOME:$HOME \
    --container-workdir=/netscratch/lfoppiano/scilons/harvesting \
    --container-image=/netscratch/lfoppiano/enroot/python-3.10.17-bookworm-huggingface.sqsh \
    --mem=100G \
    -p batch,V100-16GB \
    --nodes=1 \
    --time=3-00:00 \
    --cpus-per-task=8 \
    python -m tokenizer.train_tokenizer \
    --data-dir /netscratch/lfoppiano/scilons/datasets/texts_pq_3-deduped-Eng_Latn/data \
    --vocab-size 32000 \
    --output-dir /netscratch/lfoppiano/scilons/tokenizers/sciroberta-tokenizer-32k