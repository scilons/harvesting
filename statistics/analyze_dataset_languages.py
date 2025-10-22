#!/usr/bin/env python3
"""
Analyze language distribution in the SciLonS Hugging Face dataset.

This script reads the Parquet dataset from Hugging Face and provides:
- Document count per language
- Language distribution statistics
- Optional sampling and filtering capabilities

Usage:
    python analyze_dataset_languages.py --dataset scilons/texts_pq_4
    python analyze_dataset_languages.py --dataset scilons/texts_pq_4 --sample 0.01
    python analyze_dataset_languages.py --local-path /path/to/local/parquet
"""

import argparse
import logging
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional

# Try different import approaches for Parquet support
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    print("Warning: pandas not available. Some features will be limited.")

try:
    import pyarrow.parquet as pq
    import pyarrow as pa
    PYARROW_AVAILABLE = True
except ImportError:
    PYARROW_AVAILABLE = False
    print("Warning: pyarrow not available. Please install with: pip install pyarrow")

try:
    from datasets import load_dataset
    DATASETS_AVAILABLE = True
except ImportError:
    DATASETS_AVAILABLE = False
    print("Warning: datasets library not available. Install with: pip install datasets")

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('dataset_analysis.log')
    ]
)
logger = logging.getLogger(__name__)


def analyze_huggingface_dataset(
    dataset_name: str,
    sample_fraction: Optional[float] = None,
    max_rows: Optional[int] = None,
    split: str = "train"
) -> Dict[str, int]:
    """
    Analyze language distribution from Hugging Face dataset.

    Args:
        dataset_name: Hugging Face dataset name (e.g., 'scilons/texts_pq_4')
        sample_fraction: Fraction of data to sample (0.0-1.0)
        max_rows: Maximum number of rows to process
        split: Dataset split to analyze

    Returns:
        Dictionary mapping languages to document counts
    """
    if not DATASETS_AVAILABLE:
        raise ImportError("datasets library is required. Install with: pip install datasets")

    logger.info(f"Loading dataset: {dataset_name}")

    try:
        # Load dataset with streaming for large files
        ds = load_dataset(dataset_name, split=split, streaming=True)

        language_counts = Counter()
        total_processed = 0

        logger.info("Processing dataset (streaming mode)...")

        for i, example in enumerate(ds):
            # Check limits
            if max_rows and i >= max_rows:
                logger.info(f"Reached max rows limit: {max_rows}")
                break

            # Apply sampling
            if sample_fraction and (i % int(1/sample_fraction)) != 0:
                continue

            # Extract language (try common field names)
            language = None
            for field in ['language', 'lang', 'language_code']:
                if field in example and example[field]:
                    language = example[field]
                    break

            if language:
                # Clean language code
                language = str(language).strip().lower()
                language_counts[language] += 1
            else:
                language_counts['unknown'] += 1

            total_processed += 1

            # Progress logging
            if total_processed % 10000 == 0:
                logger.info(f"Processed {total_processed:,} documents...")

        logger.info(f"Completed processing {total_processed:,} documents")
        return dict(language_counts)

    except Exception as e:
        logger.error(f"Error loading dataset {dataset_name}: {e}")
        raise


def analyze_local_parquet(
    parquet_path: str,
    sample_fraction: Optional[float] = None,
    max_rows: Optional[int] = None,
    use_pandas: bool = True
) -> Dict[str, int]:
    """
    Analyze language distribution from local Parquet file.

    Args:
        parquet_path: Path to local Parquet file or directory
        sample_fraction: Fraction of data to sample (0.0-1.0)
        max_rows: Maximum number of rows to process
        use_pandas: Whether to use pandas (True) or pyarrow (False)

    Returns:
        Dictionary mapping languages to document counts
    """
    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError(f"Parquet path does not exist: {parquet_path}")

    language_counts = Counter()

    if parquet_path.is_file():
        parquet_files = [parquet_path]
    else:
        # Find all parquet files in directory
        parquet_files = list(parquet_path.glob("*.parquet"))
        if not parquet_files:
            parquet_files = list(parquet_path.rglob("*.parquet"))

    logger.info(f"Found {len(parquet_files)} Parquet files")

    for parquet_file in parquet_files:
        logger.info(f"Processing: {parquet_file}")

        try:
            if use_pandas and PANDAS_AVAILABLE:
                # Use pandas approach
                logger.info("Using pandas to read Parquet...")
                df = pd.read_parquet(parquet_file)

                # Apply sampling
                if sample_fraction:
                    df = df.sample(frac=sample_fraction, random_state=42)

                # Apply max rows limit
                if max_rows:
                    df = df.head(max_rows)

                # Find language column
                language_col = None
                for col in ['language', 'lang', 'language_code']:
                    if col in df.columns:
                        language_col = col
                        break

                if language_col:
                    # Count languages
                    languages = df[language_col].fillna('unknown').astype(str).str.lower().str.strip()
                    language_counts.update(languages.value_counts().to_dict())
                else:
                    logger.warning(f"No language column found in {parquet_file}")
                    language_counts['unknown'] += len(df)

                logger.info(f"Processed {len(df)} rows from {parquet_file.name}")

            elif PYARROW_AVAILABLE:
                # Use pyarrow approach (more memory efficient)
                logger.info("Using pyarrow to read Parquet...")
                parquet_file_pq = pq.ParquetFile(parquet_file)

                # Process in batches to manage memory
                batch_size = 10000
                total_rows = 0

                for batch in parquet_file_pq.iter_batches(batch_size=batch_size):
                    # Convert batch to pandas for easier processing
                    batch_df = batch.to_pandas()

                    # Apply sampling
                    if sample_fraction:
                        batch_df = batch_df.sample(frac=sample_fraction, random_state=42)

                    # Apply max rows limit
                    if max_rows and total_rows + len(batch_df) > max_rows:
                        batch_df = batch_df.head(max_rows - total_rows)

                    # Find language column
                    language_col = None
                    for col in ['language', 'lang', 'language_code']:
                        if col in batch_df.columns:
                            language_col = col
                            break

                    if language_col:
                        # Count languages
                        languages = batch_df[language_col].fillna('unknown').astype(str).str.lower().str.strip()
                        language_counts.update(languages.value_counts().to_dict())
                    else:
                        logger.warning(f"No language column found in {parquet_file}")
                        language_counts['unknown'] += len(batch_df)

                    total_rows += len(batch_df)
                    logger.info(f"Processed {total_rows:,} rows from {parquet_file.name}")

                    # Check if we reached max rows
                    if max_rows and total_rows >= max_rows:
                        break

            else:
                raise ImportError("Neither pandas nor pyarrow is available. Please install one of them.")

        except Exception as e:
            logger.error(f"Error processing {parquet_file}: {e}")
            continue

    return dict(language_counts)


def print_language_summary(language_counts: Dict[str, int], total_docs: Optional[int] = None):
    """Print a formatted summary of language distribution."""
    if not total_docs:
        total_docs = sum(language_counts.values())

    print("\n" + "="*80)
    print("LANGUAGE DISTRIBUTION SUMMARY")
    print("="*80)
    print(f"Total documents: {total_docs:,}")
    print(f"Languages detected: {len(language_counts)}")
    print(f"Total languages: {len([k for k, v in language_counts.items() if v > 0])}")

    # Sort by count (descending)
    sorted_languages = sorted(language_counts.items(), key=lambda x: x[1], reverse=True)

    print(f"\nTOP 20 LANGUAGES:")
    print("-" * 50)
    print(f"{'Language':<15} {'Documents':<12} {'Percentage':<12}")
    print("-" * 50)

    for lang, count in sorted_languages[:20]:
        percentage = (count / total_docs) * 100 if total_docs > 0 else 0
        print(f"{lang:<15} {count:<12,} {percentage:>10.2f}%")

    if len(sorted_languages) > 20:
        print(f"\n... and {len(sorted_languages) - 20} more languages")

    # Show unknown/missing languages
    unknown_count = language_counts.get('unknown', 0)
    if unknown_count > 0:
        unknown_percentage = (unknown_count / total_docs) * 100 if total_docs > 0 else 0
        print(f"\nLanguages not identified: {unknown_count:,} ({unknown_percentage:.2f}%)")


def save_results(language_counts: Dict[str, int], output_path: str):
    """Save language distribution results to CSV."""
    import csv

    # Sort by count (descending)
    sorted_languages = sorted(language_counts.items(), key=lambda x: x[1], reverse=True)
    total_docs = sum(language_counts.values())

    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['language', 'document_count', 'percentage'])

        for lang, count in sorted_languages:
            percentage = (count / total_docs) * 100 if total_docs > 0 else 0
            writer.writerow([lang, count, f"{percentage:.4f}"])

    logger.info(f"Results saved to {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Analyze language distribution in SciLonS dataset",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Analyze Hugging Face dataset (full)
    python analyze_dataset_languages.py --dataset scilons/texts_pq_4

    # Analyze with 1% sampling for faster testing
    python analyze_dataset_languages.py --dataset scilons/texts_pq_4 --sample 0.01

    # Analyze local Parquet file
    python analyze_dataset_languages.py --local-path /path/to/data.parquet

    # Analyze with limits
    python analyze_dataset_languages.py --dataset scilons/texts_pq_4 --max-rows 100000
        """
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        '--dataset',
        type=str,
        help='Hugging Face dataset name (e.g., scilons/texts_pq_4)'
    )
    group.add_argument(
        '--local-path',
        type=str,
        help='Path to local Parquet file or directory'
    )

    parser.add_argument(
        '--sample',
        type=float,
        help='Sample fraction (0.0-1.0) for faster processing'
    )

    parser.add_argument(
        '--max-rows',
        type=int,
        help='Maximum number of rows to process'
    )

    parser.add_argument(
        '--output',
        type=str,
        help='Output CSV file path'
    )

    parser.add_argument(
        '--split',
        type=str,
        default='train',
        help='Dataset split to analyze (default: train)'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Verbose logging enabled")

    try:
        if args.dataset:
            # Analyze Hugging Face dataset
            language_counts = analyze_huggingface_dataset(
                dataset_name=args.dataset,
                sample_fraction=args.sample,
                max_rows=args.max_rows,
                split=args.split
            )
        else:
            # Analyze local Parquet
            language_counts = analyze_local_parquet(
                parquet_path=args.local_path,
                sample_fraction=args.sample,
                max_rows=args.max_rows,
                use_pandas=PANDAS_AVAILABLE
            )

        # Print summary
        print_language_summary(language_counts)

        # Save results if requested
        if args.output:
            save_results(language_counts, args.output)

        logger.info("Analysis completed successfully!")

    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()