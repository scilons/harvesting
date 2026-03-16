#!/usr/bin/env python3
"""Enhanced citation analysis from a directory of zip files containing TEI XML files.

This script processes thousands of zip files in parallel, analyzing:
- Number of documents (TEI XML files)
- Citation edges (in-text references <ref type="bibr">[#]</ref>)
- Citation nodes (bibliographic entries in <listBibl>)
- Keywords extraction with histogram

Usage:
    python count_tei_citations.py --input-dir /path/to/zip/files --workers 8
"""

import argparse
import logging
import re
import sys
import xml.sax
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from multiprocessing import Pool, cpu_count
from pathlib import Path
from typing import List, Tuple
from xml.sax import make_parser

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("citation_counting.log"),
    ],
)
logger = logging.getLogger(__name__)


@dataclass
class CountResult:
    """Results from processing a single zip file."""

    zip_path: str
    document_count: int
    citation_edges: int  # in-text references
    citation_nodes: int  # bibliographic entries
    keywords: Counter = field(default_factory=Counter)
    errors: List[str] = field(default_factory=list)


class TEICitationCounter(xml.sax.ContentHandler):
    """Enhanced SAX handler to analyze citations and keywords in TEI XML files."""

    def __init__(self):
        super().__init__()
        self.citation_edges = 0  # in-text references
        self.citation_nodes = 0  # bibliographic entries
        self.keywords = Counter()

        # State tracking
        self.in_text = False
        self.in_keywords = False
        self.in_listBibl = False
        self.in_biblStruct = False
        self.accumulated = []
        self.current_content = []

    def startElement(self, name, attrs):
        # Reset content accumulator
        self.current_content = []

        if name == "text":
            self.in_text = True
        elif name == "keywords":
            self.in_keywords = True
        elif name == "listBibl":
            self.in_listBibl = True
        elif name == "biblStruct" and self.in_listBibl:
            self.citation_nodes += 1
            self.in_biblStruct = True
        elif name == "ref" and self.in_text and not self.in_listBibl:
            # Citation edge - in-text reference
            if attrs.get("type") == "bibr":
                self.citation_edges += 1
                logger.debug(f"Found citation edge #{self.citation_edges}")

    def endElement(self, name):
        content = "".join(self.current_content).strip()

        if name == "text":
            self.in_text = False
        elif name == "keywords":
            self.in_keywords = False
            # Extract keywords from accumulated content
            self._extract_keywords(content)
        elif name == "listBibl":
            self.in_listBibl = False
        elif name == "biblStruct":
            self.in_biblStruct = False

    def characters(self, content):
        self.current_content.append(content)

    def _extract_keywords(self, text):
        """Extract keywords from text and update counter."""
        if not text:
            return

        # Clean and split text
        # Remove common punctuation and convert to lowercase
        cleaned = re.sub(r"[^\w\s]", " ", text.lower())
        words = cleaned.split()

        # Filter out common stop words and short words
        stop_words = {
            "the",
            "and",
            "or",
            "but",
            "in",
            "on",
            "at",
            "to",
            "for",
            "of",
            "with",
            "by",
            "from",
            "as",
            "is",
            "was",
            "are",
            "were",
            "been",
            "be",
            "have",
            "has",
            "had",
            "do",
            "does",
            "did",
            "will",
            "would",
            "could",
            "should",
            "may",
            "might",
            "must",
            "can",
            "this",
            "that",
            "these",
            "those",
            "i",
            "you",
            "he",
            "she",
            "it",
            "we",
            "they",
            "me",
            "him",
            "her",
            "us",
            "them",
            "my",
            "your",
            "his",
            "her",
            "its",
            "our",
            "their",
            "mine",
            "yours",
            "hers",
            "ours",
            "theirs",
            "what",
            "which",
            "who",
            "when",
            "where",
            "why",
            "how",
            "all",
            "any",
            "both",
            "each",
            "few",
            "many",
            "most",
            "other",
            "some",
            "such",
            "no",
            "nor",
            "not",
            "only",
            "own",
            "same",
            "so",
            "than",
            "too",
            "very",
            "just",
            "now",
            "also",
            "here",
            "there",
            "paper",
            "article",
            "study",
            "research",
            "analysis",
            "method",
            "approach",
            "result",
            "conclusion",
            "introduction",
            "abstract",
            "data",
            "figure",
            "table",
            "section",
            "chapter",
            "university",
            "department",
            "journal",
            "conference",
            "proceedings",
            "international",
            "national",
            "american",
            "european",
            "asian",
            "african",
            "australian",
        }

        # Filter and count meaningful keywords
        for word in words:
            if len(word) >= 3 and word not in stop_words and word.isalpha():
                self.keywords[word] += 1


def process_tei_file(tei_content: bytes) -> Tuple[int, int, int, Counter]:
    """Process a single TEI XML file and return detailed citation analysis.

    Args:
        tei_content: Raw bytes content of TEI XML file

    Returns:
        Tuple of (document_count, citation_edges, citation_nodes, keywords_counter)
    """
    try:
        # Parse the TEI XML to analyze citations and keywords
        parser = make_parser()
        handler = TEICitationCounter()
        parser.setContentHandler(handler)

        # Parse the content
        import io

        parser.parse(io.BytesIO(tei_content))

        return (1, handler.citation_edges, handler.citation_nodes, handler.keywords)

    except Exception as e:
        logger.warning(f"Error parsing TEI file: {e}")
        return (0, 0, 0, Counter())


def process_zip_file(zip_path: Path) -> CountResult:
    """Process a single zip file containing TEI XML files.

    Args:
        zip_path: Path to the zip file

    Returns:
        CountResult with detailed citation analysis
    """
    logger.info(f"Processing zip file: {zip_path}")

    total_documents = 0
    total_citation_edges = 0
    total_citation_nodes = 0
    all_keywords = Counter()
    errors = []

    try:
        with zipfile.ZipFile(zip_path, "r") as archive:
            tei_files = [
                info
                for info in archive.infolist()
                if info.filename.endswith(".tei.xml")
                and not info.filename.startswith("__")
            ]

            logger.debug(f"Found {len(tei_files)} TEI files in {zip_path.name}")

            for file_info in tei_files:
                try:
                    with archive.open(file_info, "r") as tei_file:
                        content = tei_file.read()
                        doc_count, citation_edges, citation_nodes, keywords = (
                            process_tei_file(content)
                        )
                        total_documents += doc_count
                        total_citation_edges += citation_edges
                        total_citation_nodes += citation_nodes
                        all_keywords.update(keywords)

                except Exception as e:
                    error_msg = (
                        f"Error processing {file_info.filename} in {zip_path.name}: {e}"
                    )
                    logger.warning(error_msg)
                    errors.append(error_msg)

    except Exception as e:
        error_msg = f"Error reading zip file {zip_path}: {e}"
        logger.error(error_msg)
        errors.append(error_msg)

    logger.info(
        f"Completed {zip_path.name}: {total_documents} docs, {total_citation_edges} edges, {total_citation_nodes} nodes, {len(all_keywords)} keywords"
    )
    return CountResult(
        zip_path=str(zip_path),
        document_count=total_documents,
        citation_edges=total_citation_edges,
        citation_nodes=total_citation_nodes,
        keywords=all_keywords,
        errors=errors,
    )


def find_zip_files(input_dir: Path) -> List[Path]:
    """Find all zip files in the input directory recursively."""
    zip_files = list(input_dir.rglob("tei.zip"))
    logger.info(f"Found {len(zip_files)} zip files in {input_dir}")
    return zip_files


def process_chunk(chunk):
    """Process a chunk of zip files - needs to be top-level for multiprocessing."""
    chunk_results = []
    for zip_path in chunk:
        result = process_zip_file(zip_path)
        chunk_results.append(result)
    return chunk_results


def process_files_parallel(
    zip_files: List[Path], num_workers: int
) -> List[CountResult]:
    """Process zip files in parallel using multiprocessing."""
    logger.info(f"Processing {len(zip_files)} files with {num_workers} workers")

    # Create chunks of files for each worker
    chunk_size = max(1, len(zip_files) // num_workers)
    file_chunks = [
        zip_files[i : i + chunk_size] for i in range(0, len(zip_files), chunk_size)
    ]

    logger.info(f"Created {len(file_chunks)} chunks for processing")

    all_results = []

    # Process chunks in parallel
    with Pool(processes=num_workers) as pool:
        chunk_results = pool.map(process_chunk, file_chunks)

    # Flatten results
    for results in chunk_results:
        all_results.extend(results)

    return all_results


def print_summary(results: List[CountResult]):
    """Print a summary of the enhanced citation analysis results."""
    total_documents = sum(r.document_count for r in results)
    total_citation_edges = sum(r.citation_edges for r in results)
    total_citation_nodes = sum(r.citation_nodes for r in results)
    total_errors = sum(len(r.errors) for r in results)

    # Aggregate all keywords across all files
    all_keywords = Counter()
    for result in results:
        all_keywords.update(result.keywords)

    print("\n" + "=" * 80)
    print("ENHANCED CITATION ANALYSIS SUMMARY")
    print("=" * 80)
    print(f"Total zip files processed: {len(results)}")
    print(f"Total documents: {total_documents:,}")
    print(f"Total citation edges (in-text refs): {total_citation_edges:,}")
    print(f"Total citation nodes (bibliographic entries): {total_citation_nodes:,}")
    print(f"Total unique keywords: {len(all_keywords):,}")
    print(f"Total errors: {total_errors}")

    if total_documents > 0:
        print("\nCITATION STATISTICS:")
        print(
            f"  Average citation edges per document: {total_citation_edges/total_documents:.2f}"
        )
        print(
            f"  Average citation nodes per document: {total_citation_nodes/total_documents:.2f}"
        )
        if total_citation_edges > 0:
            print(
                f"  Citation edge-to-node ratio: {total_citation_edges/total_citation_nodes:.2f}"
            )

    # Show top keywords
    if all_keywords:
        print("\nTOP 20 KEYWORDS:")
        print("-" * 50)
        for word, count in all_keywords.most_common(20):
            print(f"  {word:<20} {count:>6}")

    # Show per-file details
    print("\nPER-FILE RESULTS:")
    print("-" * 90)
    print(f"{'Zip File':<50} {'Docs':<8} {'Edges':<8} {'Nodes':<8} {'Keywords':<10}")
    print("-" * 90)

    for result in sorted(results, key=lambda x: Path(x.zip_path).name):
        zip_name = (
            Path(result.zip_path).name[:47] + "..."
            if len(Path(result.zip_path).name) > 50
            else Path(result.zip_path).name
        )
        print(
            f"{zip_name:<50} {result.document_count:<8} {result.citation_edges:<8} {result.citation_nodes:<8} {len(result.keywords):<10}"
        )

    # Show errors if any
    if total_errors > 0:
        print(f"\nERRORS ({total_errors} total):")
        print("-" * 40)
        for result in results:
            if result.errors:
                print(f"\n{Path(result.zip_path).name}:")
                for error in result.errors[:3]:  # Show max 3 errors per file
                    print(f"  - {error}")
                if len(result.errors) > 3:
                    print(f"  ... and {len(result.errors) - 3} more errors")


def main():
    parser = argparse.ArgumentParser(
        description="Enhanced citation analysis from TEI XML files in zip archives",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Enhanced analysis includes:
- Citation edges: in-text references (<ref type="bibr">[#]</ref>)
- Citation nodes: bibliographic entries in reference list (<listBibl>)
- Keywords extraction with frequency histogram
- Citation statistics and edge-to-node ratios

Examples:
    python count_tei_citations.py --input-dir /path/to/zip/files
    python count_tei_citations.py --input-dir /path/to/zip/files --workers 12
    python count_tei_citations.py --input-dir /path/to/zip/files --output results.csv
    python count_tei_citations.py --input-dir /path/to/zip/files --limit 100 --verbose
        """,
    )

    parser.add_argument(
        "--input-dir",
        type=Path,
        required=True,
        help="Directory containing zip files with TEI XML content",
    )

    parser.add_argument(
        "--workers",
        type=int,
        default=min(8, cpu_count()),
        help="Number of parallel workers (default: min(8, CPU count))",
    )

    parser.add_argument(
        "--output", type=Path, help="Optional output file to save results"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Limit number of zip files to process (for testing, default: all)",
    )

    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Verbose logging enabled")

    # Validate input directory
    if not args.input_dir.exists():
        logger.error(f"Input directory does not exist: {args.input_dir}")
        sys.exit(1)

    if not args.input_dir.is_dir():
        logger.error(f"Input path is not a directory: {args.input_dir}")
        sys.exit(1)

    # Find zip files
    zip_files = find_zip_files(args.input_dir)

    if not zip_files:
        logger.error(f"No zip files found in {args.input_dir}")
        sys.exit(1)

    # Apply limit if specified
    if args.limit > 0:
        zip_files = zip_files[: args.limit]
        logger.info(f"Limited to first {args.limit} zip files")

    logger.info(f"Starting processing with {args.workers} workers")

    # Process files
    try:
        results = process_files_parallel(zip_files, args.workers)

        # Print summary
        print_summary(results)

        # Save results to file if requested
        if args.output:
            save_results(results, args.output)
            logger.info(f"Results saved to {args.output}")

    except KeyboardInterrupt:
        logger.info("Processing interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error during processing: {e}")
        sys.exit(1)


def save_results(results: List[CountResult], output_path: Path):
    """Save enhanced results to a CSV file."""
    with open(output_path, "w", encoding="utf-8") as f:
        # Write header
        f.write(
            "Zip File,Documents,Citation Edges,Citation Nodes,Unique Keywords,Errors\n"
        )

        # Write per-file data
        for result in results:
            zip_name = Path(result.zip_path).name
            errors_count = len(result.errors)
            f.write(
                f"{zip_name},{result.document_count},{result.citation_edges},{result.citation_nodes},{len(result.keywords)},{errors_count}\n"
            )

        # Add summary at the end
        total_documents = sum(r.document_count for r in results)
        total_citation_edges = sum(r.citation_edges for r in results)
        total_citation_nodes = sum(r.citation_nodes for r in results)
        total_errors = sum(len(r.errors) for r in results)

        # Aggregate keywords
        all_keywords = Counter()
        for result in results:
            all_keywords.update(result.keywords)

        f.write("\nSUMMARY\n")
        f.write(f"Total zip files processed: {len(results)}\n")
        f.write(f"Total documents: {total_documents}\n")
        f.write(f"Total citation edges: {total_citation_edges}\n")
        f.write(f"Total citation nodes: {total_citation_nodes}\n")
        f.write(f"Total unique keywords: {len(all_keywords)}\n")
        f.write(f"Total errors: {total_errors}\n")

        if total_documents > 0:
            f.write(
                f"Average citation edges per document: {total_citation_edges/total_documents:.2f}\n"
            )
            f.write(
                f"Average citation nodes per document: {total_citation_nodes/total_documents:.2f}\n"
            )
            if total_citation_edges > 0:
                f.write(
                    f"Citation edge-to-node ratio: {total_citation_edges/total_citation_nodes:.2f}\n"
                )

        # Write top keywords
        if all_keywords:
            f.write("\nTOP 500 KEYWORDS\n")
            f.write("Keyword,Count\n")
            for word, count in all_keywords.most_common(500):
                f.write(f"{word},{count}\n")


if __name__ == "__main__":
    main()
