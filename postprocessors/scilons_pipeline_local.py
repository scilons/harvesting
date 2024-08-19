import sys
import os

import dotenv
from datatrove.io import DataFolderLike
from tqdm import tqdm

dotenv.load_dotenv(override=True)

import nltk
from nltk.corpus import stopwords

# Print current working directory
print("Current working directory:", os.getcwd())

# Append the src directory to sys.path
src_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src'))
print("src_path:", src_path)
sys.path[0] = src_path
print("sys.path:", sys.path)

from datatrove.executor import LocalPipelineExecutor
from datatrove.pipeline.dedup import MinhashDedupCluster, MinhashDedupFilter, MinhashDedupSignature
from datatrove.pipeline.dedup.minhash import MinhashConfig, MinhashDedupBuckets
from datatrove.pipeline.filters import (
    C4QualityFilter,
    FineWebQualityFilter,
    GopherQualityFilter,
    GopherRepetitionFilter,
    LanguageFilter,
    URLFilter,
)
from datatrove.pipeline.formatters import PIIFormatter
from datatrove.pipeline.readers import JsonlReader, HuggingFaceDatasetReader, ParquetReader
from datatrove.pipeline.tokens import TokensCounter
from datatrove.pipeline.writers.jsonl import JsonlWriter

import argparse

import nltk
from datasets import load_dataset
from nltk.corpus import stopwords


def get_dataset_langs(dataset_name: str, hf_token: str) -> list:
    """
    Function that gets a list of all available configs (i.e. langs) in the tmp4b dataset in order to
    then download its own stopwords for the Gopher Quality Filtering.
    """
    try:
        # Attempt to load the dataset without a config to get the available configs
        load_dataset(dataset_name, streaming=True, token=hf_token)
    except ValueError as e:
        # Parse the available configs from the error message
        error_message = str(e)
        if "Please pick one among the available configs:" in error_message:
            configs_start = error_message.find("[") + 1
            configs_end = error_message.find("]")
            configs = error_message[configs_start:configs_end].split(", ")
            configs = [config.strip("'") for config in configs]
            return configs
        else:
            raise e


def get_stopwords(lang):
    nltk.download('stopwords')
    return stopwords.words(lang)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--token",
        type=str,
        help="Hugging Face API token")
    args = parser.parse_args()

    hf_token = args.token
    if hf_token is None:
        if os.environ.get("HUGGINGFACEHUB_API_TOKEN") is None:
            raise ValueError(
                "Please provide a Hugging Face API token either with the parameter --token or via env variable HUGGINGFACEHUB_API_TOKEN.")
        else:
            hf_token = os.environ.get("HUGGINGFACEHUB_API_TOKEN")

    # Get all configs/langs in the tmp4b datasets
    # available_langs = get_dataset_langs("malteos/tmp4b", hf_token)
    # available_langs = ['en']
    # stopwords_list = get_filtered_stopwords(available_langs)
    # Need to think about what happens when lang = unknown in terms of LanguageFilter and GopherQualityFilter.

    # iterate over all configs in tmp4b and apply filters
    # for lang in available_langs:
    #
    #     if lang == 'en':


    OUTPUT_PATH = "output"

    # Read all the files .parquet recursively and store them in a list
    # (to be used in ParquetDatasetReader)
    # out = []
    # for root, dirs, files in tqdm(os.walk('output')):
    #     for file in files:
    #         if file.endswith('.parquet'):
    #             out.append(os.path.join(root, file))

    # ENGLISH
    lang = "en"
    main_processing_executor = LocalPipelineExecutor(
        pipeline=[
            ParquetReader(
                data_folder=f"input/{lang}/",
                glob_pattern="**/*.parquet",
            ),
            # HuggingFaceDatasetReader(
            #     dataset="malteos/tmp4b",
            #     dataset_options={"token": hf_token, "name": lang}
            # ),
            # LanguageFilter(
            #     # Language is default to english
            #     exclusion_writer=JsonlWriter(
            #         f"{OUTPUT_PATH}/2_non_english/",
            #         output_filename=f"${lang}/" + "/${rank}.jsonl.gz",
            #     )
            #     # folder structure: language/dump/file
            # ),
            GopherRepetitionFilter(
                exclusion_writer=JsonlWriter(f"{OUTPUT_PATH}/removed/3_gopher_rep/{lang}")
            ),
            GopherQualityFilter(
                #Just because this time we are hacking
                stop_words=get_stopwords("english"),
                exclusion_writer=JsonlWriter(f"{OUTPUT_PATH}/removed/4_gopher_qual/{lang}")
            ),
            C4QualityFilter(
                filter_no_terminal_punct=False,
                exclusion_writer=JsonlWriter(f"{OUTPUT_PATH}/removed/5_c4/{lang}"),
            ),
            FineWebQualityFilter(
                exclusion_writer=JsonlWriter(f"{OUTPUT_PATH}/removed/6_fineweb_qual/{lang}")
            ),
            JsonlWriter(output_folder=f"{OUTPUT_PATH}/output"),
        ],
        tasks=1,
        logging_dir=f"{OUTPUT_PATH}/logs",
        workers=1
    )

    main_processing_executor.run()

    # Minhash dedup process
    # you can also change ngrams or the number of buckets and their size here
    minhash_config = MinhashConfig(
        use_64bit_hashes=True,  # better precision -> fewer false positives (collisions)
        num_buckets=1,
        hashes_per_bucket=1,
        n_grams=5,
    )

    S3_MINHASH_BASE_PATH = f"{OUTPUT_PATH}/minhash"
    S3_LOGS_FOLDER = f"{OUTPUT_PATH}/logs/minhash"

    TOTAL_TASKS = 2

    # this is the original data that we want to deduplicate
    INPUT_READER = JsonlReader(f"{OUTPUT_PATH}/output")  # this is the output from the first part

    # stage 1 computes minhash signatures for each task (each task gets a set of files)
    stage1 = LocalPipelineExecutor(
        pipeline=[
            INPUT_READER,
            MinhashDedupSignature(
                output_folder=f"{S3_MINHASH_BASE_PATH}/{lang}/signatures", config=minhash_config
            ), ],
        tasks=TOTAL_TASKS,
        workers=1,
        logging_dir=f"{S3_LOGS_FOLDER}/signatures",
        depends=main_processing_executor,  # only start after the first one completes
    )

    stage2 = LocalPipelineExecutor(
        pipeline=[
            MinhashDedupBuckets(
                input_folder=f"{S3_MINHASH_BASE_PATH}/{lang}/signatures",
                output_folder=f"{S3_MINHASH_BASE_PATH}/{lang}/buckets",
                config=MinhashConfig(use_64bit_hashes=True, num_buckets=1, hashes_per_bucket=1),
            ), ],
        # tasks=minhash_config.num_buckets * 50,  # the code supports parallelizing each bucket. here we run 50
        tasks=TOTAL_TASKS,
        workers=1,
        # workers per bucket
        logging_dir=f"{S3_LOGS_FOLDER}/buckets",
        depends=stage1,
    )

    stage3 = LocalPipelineExecutor(
        pipeline=[
            MinhashDedupCluster(
                input_folder=f"{S3_MINHASH_BASE_PATH}/{lang}/buckets",
                output_folder=f"{S3_MINHASH_BASE_PATH}/{lang}/remove_ids",
                config=minhash_config,
            ), ],
        tasks=1,  # this step runs on a single task
        logging_dir=f"{S3_LOGS_FOLDER}/clustering",
        workers=1,
        depends=stage2, )

    stage4 = LocalPipelineExecutor(
        pipeline=[
            INPUT_READER,
            TokensCounter(),  # you can remove this one, it's just a nice way to know how many tokens we have
            # before and after dedup
            MinhashDedupFilter(input_folder=f"{S3_MINHASH_BASE_PATH}/{lang}/remove_ids"),
            # run the PII removal
            PIIFormatter(),
            JsonlWriter(f"{S3_MINHASH_BASE_PATH}/{lang}/deduped_output"),
        ],
        tasks=TOTAL_TASKS,
        logging_dir=f"{S3_LOGS_FOLDER}/filtering",
        workers=1,
        depends=stage3,
    )
    # launch dedup pipelines
    stage4.run()


# Classify 'unknown'?
if __name__ == '__main__':
    main()
