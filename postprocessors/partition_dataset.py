from datasets import load_dataset

# 1. Load the existing dataset
dataset = load_dataset(
    "scilons/texts_pq_4-deduped-Eng_Latn",
    data_files="/netscratch/lfoppiano/scilons/datasets/texts_pq_4-deduped-Eng_Latn/*.parquet",
)

# 2. Split the dataset using built-in method
split_dataset = dataset["train"].train_test_split(
    test_size=0.2,  # 20% test set
    seed=42,  # for reproducibility
)

# 4. Optional: Push to Hub
split_dataset.push_to_hub("scilons/texts_pq_4-deduped-Eng_Latn")
