import argparse
import multiprocessing
import os

import dotenv
import nltk
from datasets import load_dataset
from datatrove.executor import LocalPipelineExecutor, SlurmPipelineExecutor
from datatrove.pipeline.dedup import MinhashDedupCluster, MinhashDedupFilter, MinhashDedupSignature
from datatrove.pipeline.dedup.minhash import MinhashConfig, MinhashDedupBuckets
from datatrove.pipeline.filters import (
    FineWebQualityFilter,
    GopherQualityFilter,
    GopherRepetitionFilter, C4QualityFilter, LambdaFilter)
from datatrove.pipeline.formatters import PIIFormatter
from datatrove.pipeline.readers import ParquetReader, HuggingFaceDatasetReader
from datatrove.pipeline.stats import TokenStats, DocStats, LineStats, ParagraphStats, SentenceStats, WordStats
from datatrove.pipeline.tokens import TokensCounter, LengthCounter
from datatrove.pipeline.writers import ParquetWriter
from datatrove.utils.hashing import HashConfig
from nltk.corpus import stopwords

# datatrove fails to start slurm jobs from an interactive slurm job,
# so hack to pretend we aren't inside an interactive slurm job by removing SLURM env vars
for var in list(os.environ):
    if var.startswith('SLURM_'):
        del os.environ[var]

dotenv.load_dotenv(override=True)


def run_pipeline(
        hf_dataset=None,
        input_dir=None,
        output_dir=None,
        hf_token=None,
        local=True,
        tasks=1,
        workers=0
):
    if hf_dataset is None and input_dir is None:
        raise ValueError("Please provide a dataset or an input directory.")

    if hf_dataset:
        if hf_token is None:
            raise ValueError(
                "Please provide a Hugging Face API token either via --hf-token param or via env variable (HUGGINGFACEHUB_API_TOKEN) or .env file.")

    OUTPUT_PATH = output_dir
    LOGS_FOLDER = f"logs"

    # ENGLISH
    LANG = "eng_Latn"

    pipeline = []
    if input_dir:
        pipeline += [ParquetReader(
            data_folder=f"{input_dir}",
            glob_pattern="**/*.parquet",
        )]
    else:
        pipeline += HuggingFaceDatasetReader(
            dataset=hf_dataset,
            dataset_options={"token": hf_token, "name": LANG}
        )

    pipeline += [
        TokenStats(
            groups_to_compute=["summary", "histogram"],
            output_folder=f"{OUTPUT_PATH}/token_stats"
        ),
        LineStats(
            groups_to_compute=["summary", "histogram"],
            output_folder=f"{OUTPUT_PATH}/line_stats"
        ),
        ParagraphStats(
            groups_to_compute=["summary", "histogram"],
            output_folder=f"{OUTPUT_PATH}/paragraph_stats"
        ),
        SentenceStats(
            groups_to_compute=["summary", "histogram"],
            output_folder=f"{OUTPUT_PATH}/sentence_stats"
        ),
        WordStats(
            groups_to_compute=["summary", "histogram"],
            output_folder=f"{OUTPUT_PATH}/word_stats"
        ),
        DocStats(
            groups_to_compute=["summary", "histogram"],
            output_folder=f"{OUTPUT_PATH}/docstats"
        )
    ]

    workers = multiprocessing.cpu_count() if workers == 0 else workers
    if local:
        executor = LocalPipelineExecutor
        params = {
            "tasks": tasks,
            "workers": multiprocessing.cpu_count() if workers == 0 else workers,
        }

    else:
        executor = SlurmPipelineExecutor
        params = {
            "tasks": tasks,
            "time": "72:00:00",
            "job_name": f"scilons_statistics",
            "partition": "batch",  # "RTXA6000"
            "workers": workers,
            "randomize_start_duration": 180,
            "mem_per_cpu_gb": 10
        }

    main_processing_executor = executor(
        pipeline=pipeline,
        **params,
        logging_dir=f"{LOGS_FOLDER}/statistics",
    )

    main_processing_executor.run()


def main():
    parser = argparse.ArgumentParser()

    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--hf-dataset",
        type=str,
        help="Hugging Face repository dataset"
    )

    input_group.add_argument(
        "--input-dir",
        type=str,
        help="Input directory"
    )

    parser.add_argument(
        "--slurm",
        help="Run on a slurm cluster",
        action="store_true",
        default=False
    )

    parser.add_argument(
        "--tasks",
        type=int,
        help="number of tasks (should be < than the number of files)",
        default=1
    )

    parser.add_argument(
        "--workers",
        type=int,
        help="Number of workers (relative to the number available CPUs)",
        default=0
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        help="Output directory",
        required=True
    )

    parser.add_argument(
        "--token",
        type=str,
        help="Hugging Face API token, this can be supplied, alternatively via an environment variable via .env file.",
        required=False
    )

    args = parser.parse_args()

    hf_token = args.token
    if hf_token is None:
        if os.environ.get("HUGGINGFACEHUB_API_TOKEN") is None:
            raise ValueError(
                "Please provide a Hugging Face API token either with the parameter --token or via env variable HUGGINGFACEHUB_API_TOKEN.")
        else:
            hf_token = os.environ.get("HUGGINGFACEHUB_API_TOKEN")

    run_pipeline(
        hf_dataset=args.hf_dataset,
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        hf_token=hf_token,
        local=not args.slurm,
        tasks=args.tasks,
        workers=args.workers
    )


# Classify 'unknown'?
if __name__ == '__main__':
    main()
