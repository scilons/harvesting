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
from datatrove.pipeline.tokens import TokensCounter
from datatrove.pipeline.writers import ParquetWriter
from datatrove.utils.hashing import HashConfig
from nltk.corpus import stopwords

# datatrove fails to start slurm jobs from an interactive slurm job,
# so hack to pretend we aren't inside an interactive slurm job by removing SLURM env vars
for var in list(os.environ):
    if var.startswith('SLURM_'):
        del os.environ[var]

dotenv.load_dotenv(override=True)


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


# def get_filtered_stopwords(lang_list: list) -> dict:
#     """
#     Takes list of available langs (i.e. configs) and returns a dict with lang codes as keys and lists of stopwords as values.
#     If no stopword list is found the list will be empty.
#     """
#
#     nltk.download('stopwords')
#
#     stopwords_list = {lang: [] for lang in lang_list}
#
#     for lang in available_langs:
#         try:
#             stopwords_list[lang] = get_stopwords(lang)
#         except:
#             if lang == 'zh-tw' or lang == 'zh-cn':
#                 stopwords_list[lang] = get_stopwords('zh')
#             elif lang == 'en-us':
#                 stopwords_list[lang] = get_stopwords('en')
#             # If available get from NTLK
#             elif lang == 'bn':
#                 stopwords_list[lang] = list(set(stopwords.words('bengali')))
#             elif lang == 'et':
#                 stopwords_list[lang] = list(set(stopwords.words('greek')))
#             elif lang == 'he':
#                 stopwords_list[lang] = list(set(stopwords.words('hebrew')))
#             elif lang == 'ne':
#                 stopwords_list[lang] = list(set(stopwords.words('nepali')))
#             else:
#                 pass
#
#     return stopwords_list

def get_stopwords(lang):
    return stopwords.words(lang)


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

    # Get all configs/langs in the tmp4b datasets
    # available_langs = get_dataset_langs("malteos/tmp4b", hf_token)
    # available_langs = ['en']
    # stopwords_list = get_filtered_stopwords(available_langs)
    # Need to think about what happens when lang = unknown in terms of LanguageFilter and GopherQualityFilter.

    # iterate over all configs in tmp4b and apply filters
    # for lang in available_langs:
    #
    #     if lang == 'en':

    OUTPUT_PATH = output_dir
    LOGS_FOLDER = f"logs"

    # ENGLISH
    LANG = "eng_Latn"

    # Read all the files .parquet recursively and store them in a list
    # (to be used in ParquetDatasetReader)
    # out = []
    # for root, dirs, files in tqdm(os.walk('output')):
    #     for file in files:
    #         if file.endswith('.parquet'):
    #             out.append(os.path.join(root, file))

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
        # LanguageFilter(
        #     # Language is default to english
        #     exclusion_writer=JsonlWriter(
        #         f"{OUTPUT_PATH}/2_non_english/",
        #         output_filename=f"${lang}/" + "/${rank}.jsonl.gz",
        #     )
        #     # folder structure: language/dump/file
        # ),
        # GopherRepetitionFilter(
        #     dup_line_frac=0.5,
        #     exclusion_writer=ParquetWriter(
        #         f"{OUTPUT_PATH}/removed/3_gopher_rep/{LANG}"
        #     )
        # ),
        LambdaFilter(lambda sample: float(sample.metadata["language_score"]) > 0.8, exclusion_writer=ParquetWriter(
            f"{OUTPUT_PATH}/removed/langscore/{LANG}"
        )),
        GopherQualityFilter(
            # Just because this time we are hacking
            # stop_words=get_stopwords("english"),
            exclusion_writer=ParquetWriter(
                f"{OUTPUT_PATH}/removed/4_gopher_qual/{LANG}"
            )
        ),
        # C4QualityFilter(
        #     filter_no_terminal_punct=False,
        #     remove_citations=False,
        #     filter_javascript=False,
        #     filter_curly_bracket=False,
        #     filter_policy=False,
        #     exclusion_writer=ParquetWriter(f"{OUTPUT_PATH}/removed/5_c4/{LANG}"),
        # ),
        # FineWebQualityFilter(
        #     new_line_ratio=0.5,
        #     line_punct_thr=1.0,
        #     exclusion_writer=ParquetWriter(
        #         f"{OUTPUT_PATH}/removed/6_fineweb_qual/{LANG}"
        #     )
        # ),
        ParquetWriter(output_folder=f"{OUTPUT_PATH}/main_processing_output"),
    ]

    workers = multiprocessing.cpu_count() if workers == 0 else workers
    if local:
        executor = LocalPipelineExecutor
        params = {
            "tasks": tasks,
            "workers": multiprocessing.cpu_count() if workers == 0 else workers,
        }

        minhash_config = MinhashConfig(
            # use_64bit_hashes=True, # Datatrove 0.2.0
            hash_config=HashConfig(precision=64),  # better precision -> fewer false positives (collisions)
            num_buckets=workers,
            hashes_per_bucket=8,
            n_grams=5,
        )

    else:
        executor = SlurmPipelineExecutor
        params = {
            "tasks": tasks,
            "time": "72:00:00",
            "job_name": f"scilons_pipeline_{LANG}",
            "partition": "batch",  # "RTXA6000"
            "workers": workers,
            "randomize_start_duration": 180,
            "mem_per_cpu_gb": 10
        }

        minhash_config = MinhashConfig(
            # use_64bit_hashes=True, # Datatrove 0.2.0
            hash_config=HashConfig(precision=64),  # better precision -> fewer false positives (collisions)
            num_buckets=workers,
            hashes_per_bucket=8,
            n_grams=5,
        )

    main_processing_executor = executor(
        pipeline=pipeline,
        **params,
        logging_dir=f"{LOGS_FOLDER}/main_processing_executor",
    )

    main_processing_executor.run()

    # Minhash dedup process
    # you can also change ngrams or the number of buckets and their size here

    MINHASH_BASE_PATH = f"{OUTPUT_PATH}/minhash"

    TOTAL_TASKS = tasks

    if not local:
        minhash_slurm_params = {
            "time": "72:00:00",
            "job_name": f"scilons_pipeline_{LANG}",
            "partition": "batch"  # "RTXA6000"
        }
    else:
        minhash_slurm_params = {
        }

    # this is the original data that we want to deduplicate
    INPUT_READER = ParquetReader(f"{OUTPUT_PATH}/main_processing_output")  # this is the output from the first part

    # stage 1 computes minhash signatures for each task (each task gets a set of files)
    stage1 = executor(
        pipeline=[
            INPUT_READER,
            MinhashDedupSignature(
                output_folder=f"{MINHASH_BASE_PATH}/{LANG}/signatures", config=minhash_config
            ), ],
        tasks=TOTAL_TASKS,
        **minhash_slurm_params,
        workers=workers,
        logging_dir=f"{LOGS_FOLDER}/minhash/signatures",
        depends=main_processing_executor,  # only start after the first one completes
    )

    stage2 = executor(
        pipeline=[
            MinhashDedupBuckets(
                input_folder=f"{MINHASH_BASE_PATH}/{LANG}/signatures",
                output_folder=f"{MINHASH_BASE_PATH}/{LANG}/buckets",
                config=MinhashConfig(
                    hash_config=HashConfig(precision=64),
                    num_buckets=workers,
                    hashes_per_bucket=8
                ),
            ), ],
        # tasks=minhash_config.num_buckets * 50,  # the code supports parallelizing each bucket. here we run 50
        tasks=TOTAL_TASKS,
        **minhash_slurm_params,
        workers=workers,
        # workers per bucket
        logging_dir=f"{LOGS_FOLDER}/minhash/buckets",
        depends=stage1,
    )

    stage3 = executor(
        pipeline=[
            MinhashDedupCluster(
                input_folder=f"{MINHASH_BASE_PATH}/{LANG}/buckets",
                output_folder=f"{MINHASH_BASE_PATH}/{LANG}/remove_ids",
                config=minhash_config,
            ), ],
        tasks=1,  # this step runs on a single task
        **minhash_slurm_params,
        logging_dir=f"{LOGS_FOLDER}/minhash/clustering",
        workers=1,
        depends=stage2,
    )

    stage4 = executor(
        pipeline=[
            INPUT_READER,
            # TokensCounter(),  # you can remove this one, it's just a nice way to know how many tokens we have
            # before and after dedup
            MinhashDedupFilter(input_folder=f"{MINHASH_BASE_PATH}/{LANG}/remove_ids"),
            # run the PII removal
            PIIFormatter(),
            ParquetWriter(
                f"{MINHASH_BASE_PATH}/{LANG}/deduped_output"

            ),
        ],
        tasks=TOTAL_TASKS,
        **minhash_slurm_params,
        logging_dir=f"{LOGS_FOLDER}/minhash/filtering",
        workers=workers,
        depends=stage3,
    )
    # launch dedup pipelines
    stage4.run()


# Classify 'unknown'?
if __name__ == '__main__':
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

    nltk.download('punkt_tab')
    nltk.download('stopwords')

    run_pipeline(
        hf_dataset=args.hf_dataset,
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        hf_token=hf_token,
        local=not args.slurm,
        tasks=args.tasks,
        workers=args.workers
    )
