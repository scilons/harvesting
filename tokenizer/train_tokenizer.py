import glob
import os
from datasets import load_dataset
from tokenizers import Tokenizer
from tokenizers.models import BPE
from tokenizers.trainers import BpeTrainer
from tokenizers.pre_tokenizers import Whitespace
from transformers import PreTrainedTokenizerFast

# -------- CONFIG --------
SPECIAL_TOKENS = ["<s>", "<pad>", "</s>", "<unk>", "<mask>"]
# ------------------------

def train(data_dir, output_dir, vocab_size, parquet_column):
    # Load Parquet files
    parquet_files = sorted(glob.glob(os.path.join(data_dir, "*.parquet")))
    assert parquet_files, "No .parquet files found in data/"
    dataset = load_dataset(
        "parquet",
        data_files=parquet_files,
        split="train",
        streaming=True,
        verbose=True
    )

    # Text generator
    def text_iterator():
        for example in dataset:
            text = example.get(parquet_column)
            if text:
                yield text.replace("\n", " ").strip()

    # Initialize tokenizer
    tokenizer = Tokenizer(BPE())
    tokenizer.pre_tokenizer = Whitespace()
    trainer = BpeTrainer(
        vocab_size=vocab_size,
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
    hf_tokenizer.save_pretrained(output_dir)
    print(f"✅ Tokenizer saved to: {output_dir}")

    return hf_tokenizer

if __name__ == "__main__":
    # Add command-line parameters to the tokenizer

    import argparse
    parser = argparse.ArgumentParser(description="Train a tokenizer on a dataset of text files.")
    parser.add_argument("--data_dir", type=str, default="data", help="Directory containing the dataset files.")
    parser.add_argument("--text_column", type=str, default="text", help="Column name containing the text data.")
    parser.add_argument("--vocab_size", type=int, default=32000, help="Size of the vocabulary.")
    parser.add_argument("--output-dir", type=str, default="sciroberta-tokenizer", help="Directory to save the tokenizer.")
    args = parser.parse_args()

    hf_tokenizer = train(args.data_dir, args.output_dir, args.vocab_size, args.text_column)


    print("Training complete! Tokenizer is ready for use.")
    print(f"Tokenizer files saved in: {args.output_dir}")
    print(f"Special tokens: {hf_tokenizer.special_tokens_map}")
    print(f"Vocabulary size: {hf_tokenizer.vocab_size}")
