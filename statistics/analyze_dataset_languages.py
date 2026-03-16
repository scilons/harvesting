#!/usr/bin/env python3
"""Analyze language distribution in the SciLonS Hugging Face dataset.

This script reads the Parquet dataset from Hugging Face and provides:
- Document count per language (from directory structure or columns)
- Memory-efficient processing for large datasets
- Multiple analysis modes (lightweight, memory-constrained, sampling)
- Language distribution statistics

Usage:
    # Lightweight analysis (metadata only, fastest)
    python analyze_dataset_languages.py --local-path /path/to/texts_pq_4 --lightweight

    # Memory-constrained analysis
    python analyze_dataset_languages.py --local-path /path/to/texts_pq_4 --memory-limit 4GB

    # Sample analysis
    python analyze_dataset_languages.py --local-path /path/to/texts_pq_4 --sample 0.01

    # Hugging Face dataset analysis
    python analyze_dataset_languages.py --dataset scilons/texts_pq_4
"""

import argparse
import logging
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Optional

# Try different import approaches for Parquet support
try:
    import pandas as pd

    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    print("Warning: pandas not available. Some features will be limited.")

try:
    import pyarrow as pa  # noqa: F401
    import pyarrow.parquet as pq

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
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("dataset_analysis.log"),
    ],
)
logger = logging.getLogger(__name__)


def get_memory_limit(memory_limit_str: Optional[str]) -> int:
    """Convert memory limit string to bytes."""
    if not memory_limit_str:
        return 2 * 1024 * 1024 * 1024  # Default 2GB

    memory_limit_str = memory_limit_str.upper().strip()

    if memory_limit_str.endswith("GB"):
        return int(float(memory_limit_str[:-2]) * 1024 * 1024 * 1024)
    elif memory_limit_str.endswith("MB"):
        return int(float(memory_limit_str[:-2]) * 1024 * 1024)
    elif memory_limit_str.endswith("KB"):
        return int(float(memory_limit_str[:-2]) * 1024)
    else:
        # Assume bytes
        return int(memory_limit_str)


def extract_language_from_path(file_path: Path, base_path: Path) -> str:
    """Extract language code from directory structure (first level)."""
    relative_path = file_path.relative_to(base_path)

    # Language should be the first level directory
    if len(relative_path.parts) >= 1:
        return relative_path.parts[0]

    return "unknown"


def count_rows_in_parquet(file_path: Path) -> int:
    """Count rows in a Parquet file without loading it."""
    try:
        parquet_file = pq.ParquetFile(file_path)
        return parquet_file.metadata.num_rows
    except Exception as e:
        logger.warning(f"Could not count rows in {file_path}: {e}")
        return 0


def analyze_huggingface_dataset(
    dataset_name: str,
    sample_fraction: Optional[float] = None,
    max_rows: Optional[int] = None,
    split: str = "train",
) -> Dict[str, int]:
    """Analyze language distribution from Hugging Face dataset.

    Args:
        dataset_name: Hugging Face dataset name (e.g., 'scilons/texts_pq_4')
        sample_fraction: Fraction of data to sample (0.0-1.0)
        max_rows: Maximum number of rows to process
        split: Dataset split to analyze

    Returns:
        Dictionary mapping languages to document counts
    """
    if not DATASETS_AVAILABLE:
        raise ImportError(
            "datasets library is required. Install with: pip install datasets"
        )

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
            if sample_fraction and (i % int(1 / sample_fraction)) != 0:
                continue

            # Extract language (try common field names)
            language = None
            for field in ["language", "lang", "language_code"]:
                if field in example and example[field]:
                    language = example[field]
                    break

            if language:
                # Clean language code
                language = str(language).strip().lower()
                language_counts[language] += 1
            else:
                language_counts["unknown"] += 1

            total_processed += 1

            # Progress logging
            if total_processed % 10000 == 0:
                logger.info(f"Processed {total_processed:,} documents...")

        logger.info(f"Completed processing {total_processed:,} documents")
        return dict(language_counts)

    except Exception as e:
        logger.error(f"Error loading dataset {dataset_name}: {e}")
        raise


def analyze_local_parquet_directory(
    base_path: str,
    memory_limit: int = 2 * 1024 * 1024 * 1024,  # 2GB default
    sample_fraction: Optional[float] = None,
    lightweight: bool = False,
    verbose: bool = False,
    max_rows: Optional[int] = None,
) -> Dict[str, int]:
    """Analyze local Parquet dataset with directory-based language structure.

    Args:
        base_path: Path to dataset root directory
        memory_limit: Memory limit in bytes
        sample_fraction: Fraction of rows to sample (0.0-1.0)
        lightweight: Use metadata-only analysis (fastest)
        verbose: Enable verbose logging
        max_rows: Maximum number of rows to process

    Returns:
        Dictionary mapping languages to document counts
    """
    base_path = Path(base_path)

    if not base_path.exists():
        raise FileNotFoundError(f"Dataset path does not exist: {base_path}")

    logger.info(f"Analyzing dataset at: {base_path}")
    logger.info(f"Memory limit: {memory_limit / (1024**3):.1f} GB")

    language_counts = Counter()
    total_files = 0
    total_documents = 0

    # Find all Parquet files
    parquet_files = list(base_path.rglob("*.parquet"))
    logger.info(f"Found {len(parquet_files)} Parquet files")

    if not parquet_files:
        logger.warning("No Parquet files found!")
        return {}

    if lightweight:
        # Ultra-lightweight analysis using only metadata
        logger.info("Lightweight analysis (metadata only)...")

        for parquet_file in parquet_files:
            try:
                # Extract language from path
                language = extract_language_from_path(parquet_file, base_path)

                # Count rows from metadata only
                row_count = count_rows_in_parquet(parquet_file)

                if row_count > 0:
                    language_counts[language] += row_count
                    total_documents += row_count
                    total_files += 1

            except Exception as e:
                logger.warning(f"Error processing {parquet_file}: {e}")
                continue

        logger.info(
            f"Processed {total_files} files, {total_documents:,} total documents (metadata only)"
        )
        return dict(language_counts)

    # Memory-constrained analysis
    logger.info("Memory-constrained analysis with batch processing...")

    # Group files by language directory
    files_by_language = defaultdict(list)
    for parquet_file in parquet_files:
        language = extract_language_from_path(parquet_file, base_path)
        files_by_language[language].append(parquet_file)

    logger.info(f"Found {len(files_by_language)} language directories")

    # Process each language
    for i, (language, files) in enumerate(files_by_language.items()):
        logger.info(
            f"Processing language {i+1}/{len(files_by_language)}: {language} ({len(files)} files)"
        )

        language_doc_count = 0

        for file_path in files:
            try:
                # Get file info
                file_size = file_path.stat().st_size
                file_rows = count_rows_in_parquet(file_path)

                if file_rows == 0:
                    continue

                if verbose:
                    logger.debug(
                        f"  File: {file_path.name} ({file_rows:,} rows, {file_size/1024/1024:.1f} MB)"
                    )

                # Process file in batches
                parquet_file = pq.ParquetFile(file_path)

                # Get total number of row groups
                num_row_groups = parquet_file.num_row_groups
                processed_rows = 0

                for rg_idx in range(num_row_groups):
                    # Read this row group
                    try:
                        table = parquet_file.read_row_group(rg_idx)
                    except Exception as e:
                        logger.debug(
                            f"    Skipping row group {rg_idx} due to error: {e}"
                        )
                        continue

                    # Apply sampling to this row group
                    if sample_fraction:
                        sample_size = int(table.num_rows * sample_fraction)
                        if sample_size < table.num_rows:
                            indices = random.sample(range(table.num_rows), sample_size)
                            table = table.take(indices)

                    # Apply max rows limit
                    if max_rows and total_documents + table.num_rows > max_rows:
                        remaining_rows = max_rows - total_documents
                        if remaining_rows > 0:
                            table = table.slice(0, remaining_rows)
                        else:
                            break

                    batch_count = table.num_rows
                    language_doc_count += batch_count
                    total_documents += batch_count
                    processed_rows += batch_count

                    if verbose:
                        logger.debug(
                            f"    Row group {rg_idx + 1}/{num_row_groups}: {batch_count:,} documents"
                        )

                    # Check if we should stop due to sample limit
                    if sample_fraction and processed_rows >= int(
                        file_rows * sample_fraction
                    ):
                        break

                total_files += 1

            except Exception as e:
                logger.error(f"Error processing {file_path}: {e}")
                continue

        language_counts[language] = language_doc_count
        logger.info(f"  {language}: {language_doc_count:,} documents")

    logger.info(f"Processed {total_files} files, {total_documents:,} total documents")
    return dict(language_counts)


def analyze_local_parquet_columns(
    parquet_path: str,
    sample_fraction: Optional[float] = None,
    max_rows: Optional[int] = None,
    use_pandas: bool = True,
    memory_limit: int = 2 * 1024 * 1024 * 1024,
) -> Dict[str, int]:
    """Analyze language distribution from local Parquet files using language columns.

    Args:
        parquet_path: Path to local Parquet file or directory
        sample_fraction: Fraction of data to sample (0.0-1.0)
        max_rows: Maximum number of rows to process
        use_pandas: Whether to use pandas (True) or pyarrow (False)
        memory_limit: Memory limit in bytes for batch processing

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
                for col in ["language", "lang", "language_code"]:
                    if col in df.columns:
                        language_col = col
                        break

                if language_col:
                    # Count languages
                    languages = (
                        df[language_col]
                        .fillna("unknown")
                        .astype(str)
                        .str.lower()
                        .str.strip()
                    )
                    language_counts.update(languages.value_counts().to_dict())
                else:
                    logger.warning(f"No language column found in {parquet_file}")
                    language_counts["unknown"] += len(df)

                logger.info(f"Processed {len(df)} rows from {parquet_file.name}")

            elif PYARROW_AVAILABLE:
                # Use pyarrow approach (more memory efficient)
                logger.info("Using pyarrow to read Parquet...")
                parquet_file_pq = pq.ParquetFile(parquet_file)

                total_processed = 0

                # Process by row groups for better memory control
                num_row_groups = parquet_file_pq.num_row_groups
                for rg_idx in range(num_row_groups):
                    # Check max rows limit
                    if max_rows and total_processed >= max_rows:
                        break

                    try:
                        # Read this row group
                        table = parquet_file_pq.read_row_group(rg_idx)

                        # Apply max rows limit
                        if max_rows and total_processed + table.num_rows > max_rows:
                            remaining_rows = max_rows - total_processed
                            if remaining_rows > 0:
                                table = table.slice(0, remaining_rows)
                            else:
                                break

                        # Convert to pandas for easier processing
                        batch_df = table.to_pandas()

                        # Apply sampling
                        if sample_fraction:
                            batch_df = batch_df.sample(
                                frac=sample_fraction, random_state=42
                            )

                        # Find language column
                        language_col = None
                        for col in ["language", "lang", "language_code"]:
                            if col in batch_df.columns:
                                language_col = col
                                break

                        if language_col:
                            # Count languages
                            languages = (
                                batch_df[language_col]
                                .fillna("unknown")
                                .astype(str)
                                .str.lower()
                                .str.strip()
                            )
                            language_counts.update(languages.value_counts().to_dict())
                        else:
                            logger.warning(
                                f"No language column found in {parquet_file}"
                            )
                            language_counts["unknown"] += len(batch_df)

                        total_processed += len(batch_df)

                        if total_processed % 50000 == 0:
                            logger.info(
                                f"Processed {total_processed:,} rows from {parquet_file.name}"
                            )

                    except Exception as e:
                        logger.debug(
                            f"    Skipping row group {rg_idx} due to error: {e}"
                        )
                        continue

                    # Check if we reached max rows
                    if max_rows and total_processed >= max_rows:
                        break

            else:
                raise ImportError(
                    "Neither pandas nor pyarrow is available. Please install one of them."
                )

        except Exception as e:
            logger.error(f"Error processing {parquet_file}: {e}")
            continue

    return dict(language_counts)


def print_language_summary(
    language_counts: Dict[str, int], title: str = "LANGUAGE DISTRIBUTION"
):
    """Print a formatted summary of language distribution."""
    total_docs = sum(language_counts.values())

    print("\n" + "=" * 80)
    print(f"{title}")
    print("=" * 80)
    print(f"Total documents: {total_docs:,}")
    print(f"Languages detected: {len(language_counts)}")

    # Sort by count (descending)
    sorted_languages = sorted(language_counts.items(), key=lambda x: x[1], reverse=True)

    print("\nTOP 20 LANGUAGES:")
    print("-" * 60)
    print(f"{'Language':<20} {'Documents':<15} {'Percentage':<12}")
    print("-" * 60)

    for lang, count in sorted_languages[:20]:
        percentage = (count / total_docs) * 100 if total_docs > 0 else 0
        print(f"{lang:<20} {count:<15,} {percentage:>10.2f}%")

    if len(sorted_languages) > 20:
        print(f"\n... and {len(sorted_languages) - 20} more languages")

    # Show summary statistics
    if len(sorted_languages) > 1:
        print("\nSUMMARY STATISTICS:")
        print(
            f"- Average documents per language: {total_docs/len(sorted_languages):,.0f}"
        )
        print(
            f"- Median documents per language: {sorted_languages[len(sorted_languages)//2][1]:,.0f}"
        )
        print(
            f"- Largest language: {sorted_languages[0][0]} ({sorted_languages[0][1]:,} docs)"
        )

    # Show unknown/missing languages
    unknown_count = language_counts.get("unknown", 0)
    if unknown_count > 0:
        unknown_percentage = (unknown_count / total_docs) * 100 if total_docs > 0 else 0
        print(
            f"\nLanguages not identified: {unknown_count:,} ({unknown_percentage:.2f}%)"
        )


def save_results(language_counts: Dict[str, int], output_path: str):
    """Save language distribution results to CSV."""
    import csv

    # Sort by count (descending)
    sorted_languages = sorted(language_counts.items(), key=lambda x: x[1], reverse=True)
    total_docs = sum(language_counts.values())

    with open(output_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["language", "document_count", "percentage"])

        for lang, count in sorted_languages:
            percentage = (count / total_docs) * 100 if total_docs > 0 else 0
            writer.writerow([lang, count, f"{percentage:.6f}"])

    logger.info(f"Results saved to {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Analyze language distribution in SciLonS dataset",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Lightweight analysis (metadata only, fastest)
    python analyze_dataset_languages.py --local-path /path/to/texts_pq_4 --lightweight

    # Memory-constrained analysis
    python analyze_dataset_languages.py --local-path /path/to/texts_pq_4 --memory-limit 4GB

    # Sample analysis
    python analyze_dataset_languages.py --local-path /path/to/texts_pq_4 --sample 0.01

    # Hugging Face dataset analysis
    python analyze_dataset_languages.py --dataset scilons/texts_pq_4

    # Local Parquet with language columns
    python analyze_dataset_languages.py --local-path /path/to/data.parquet --column-based
        """,
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--dataset",
        type=str,
        help="Hugging Face dataset name (e.g., scilons/texts_pq_4)",
    )
    group.add_argument(
        "--local-path",
        type=str,
        help="Path to local dataset directory (SciLonS format with language subdirs)",
    )

    parser.add_argument(
        "--lightweight",
        action="store_true",
        help="Use lightweight metadata-only analysis (fastest, for directory-based datasets)",
    )

    parser.add_argument(
        "--memory-limit",
        type=str,
        default="2GB",
        help="Memory limit (e.g., 1GB, 512MB, 2GB). Default: 2GB",
    )

    parser.add_argument(
        "--column-based",
        action="store_true",
        help="Process Parquet files using language columns instead of directory structure",
    )

    parser.add_argument(
        "--sample", type=float, help="Sample fraction (0.0-1.0) for faster processing"
    )

    parser.add_argument(
        "--max-rows", type=int, help="Maximum number of rows to process"
    )

    parser.add_argument("--output", type=str, help="Output CSV file path")

    parser.add_argument(
        "--split",
        type=str,
        default="train",
        help="Dataset split to analyze (default: train)",
    )

    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")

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
                split=args.split,
            )
            print_language_summary(
                language_counts, f"HUGGING FACE DATASET: {args.dataset}"
            )
        elif args.local_path:
            if args.column_based:
                # Analyze local Parquet with language columns
                memory_limit = get_memory_limit(args.memory_limit)
                language_counts = analyze_local_parquet_columns(
                    parquet_path=args.local_path,
                    sample_fraction=args.sample,
                    max_rows=args.max_rows,
                    use_pandas=PANDAS_AVAILABLE,
                    memory_limit=memory_limit,
                )
                print_language_summary(
                    language_counts, "LOCAL PARQUET ANALYSIS (COLUMN-BASED)"
                )
            else:
                # Analyze local dataset with directory structure
                memory_limit = get_memory_limit(args.memory_limit)
                language_counts = analyze_local_parquet_directory(
                    base_path=args.local_path,
                    memory_limit=memory_limit,
                    sample_fraction=args.sample,
                    lightweight=args.lightweight,
                    verbose=args.verbose,
                )
                analysis_type = (
                    "LIGHTWEIGHT" if args.lightweight else "MEMORY-EFFICIENT"
                )
                print_language_summary(
                    language_counts, f"LOCAL DATASET ANALYSIS ({analysis_type})"
                )

        # Save results if requested
        if args.output:
            save_results(language_counts, args.output)

        logger.info("Analysis completed successfully!")

    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
