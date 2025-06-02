import os
from datasets import load_dataset
from tokenizers import Tokenizer
from tokenizers.models import BPE
from tokenizers.trainers import BpeTrainer
from tokenizers.pre_tokenizers import Whitespace
from transformers import PreTrainedTokenizerFast

# -------- CONFIG --------
DATA_DIR = "data"
TEXT_COLUMN = "text"  # or 'abstract'
VOCAB_SIZE = 52000
TOKENIZER_OUT_DIR = "sciroberta-tokenizer"
SPECIAL_TOKENS = ["<s>", "<pad>", "</s>", "<unk>", "<mask>"]
# ------------------------

# Load Parquet files
parquet_files = [os.path.join(DATA_DIR, f"000_000{str(i).zfill(2)}.parquet") for i in range(24)]
dataset = load_dataset("parquet", data_files=parquet_files, split="train", streaming=True)

# Text generator
def text_iterator():
    for example in dataset:
        text = example.get(TEXT_COLUMN)
        if text:
            yield text.replace("\n", " ").strip()

# Initialize tokenizer
tokenizer = Tokenizer(BPE())
tokenizer.pre_tokenizer = Whitespace()

trainer = BpeTrainer(
    vocab_size=VOCAB_SIZE,
    special_tokens=SPECIAL_TOKENS
)

print("🔁 Training tokenizer from iterator...")
tokenizer.train_from_iterator(text_iterator(), trainer=trainer)

# Save JSON tokenizer
tokenizer.save("sciroberta-tokenizer.json")

# Wrap for Transformers
hf_tokenizer = PreTrainedTokenizerFast(tokenizer_file="sciroberta-tokenizer.json")
hf_tokenizer.add_special_tokens({
    "bos_token": "<s>",
    "eos_token": "</s>",
    "unk_token": "<unk>",
    "pad_token": "<pad>",
    "mask_token": "<mask>",
})
hf_tokenizer.save_pretrained(TOKENIZER_OUT_DIR)

print(f"✅ Tokenizer saved to: {TOKENIZER_OUT_DIR}")
