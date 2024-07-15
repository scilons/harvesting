"""Modest script to upload archives on HuggingFace dataset without git LFS"""

import argparse
import os
import sys
import time
from pathlib import Path

import yaml
from huggingface_hub import HfApi

MAX_ATTEMPTS = 20
SLEEP_TIME_SECONDS = 30


def upload_dir(dir_path, repo_id=None, config=None):
    nb_archives = 0
    for root, directories, filenames in os.walk(dir_path):
        for filename in filenames:
            nb_archives += 1
            the_file = os.path.join(root, filename)
            attempt = 0
            while attempt < MAX_ATTEMPTS:
                try:
                    upload_file(the_file, repo_id=repo_id, config=config)
                    attempt = MAX_ATTEMPTS
                except Exception as e:
                    attempt += 1
                    print("Failed to load file", the_file, str(e))
                    if attempt < MAX_ATTEMPTS:
                        print("New attempt...")
                        time.sleep(SLEEP_TIME_SECONDS)
                    else:
                        print(
                            str(MAX_ATTEMPTS),
                            "failed attempts, move to the next archive...",
                        )
    return nb_archives


def upload_file(file_path, repo_id="scilons/test_dataset", config=None):
    # note POSIX only below
    file_name = os.path.basename(file_path)
    token = _get_token(config)

    api = HfApi()
    if token is None:
        api.upload_file(
            path_or_fileobj=file_path,
            path_in_repo=file_name,
            repo_id=repo_id,
            repo_type="dataset",
        )
    else:
        api.upload_file(
            path_or_fileobj=file_path,
            path_in_repo=file_name,
            repo_id=repo_id,
            repo_type="dataset",
            token=token,
        )


def _load_config(config_path):
    yaml_settings = dict()
    yaml_config_file = os.path.abspath(config_path)
    with open(yaml_config_file) as f:
        yaml_settings.update(yaml.load(f, Loader=yaml.FullLoader))

    return yaml_settings


def _get_token(config=None):
    the_token = None

    # check config
    if config is not None:
        if "hf_token" in config:
            if config["hf_token"] is not None and len(config["hf_token"]) > 1:
                the_token = config["hf_token"]

    # check environment variable
    if the_token is None:
        the_token = os.getenv("HUGGINGFACE_TOKEN")

    if the_token is None:
        print("Missing Token")
    else:
        print("Token found.")

    return the_token


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Upload archive(s) on HuggingFace Dataset Hub"
    )
    parser.add_argument(
        "--input",
        type=str,
        help="path to either one archive file or a directory of archive files (will be all updloaded recursively)",
    )
    parser.add_argument(
        "--repo-id",
        type=str,
        help="Huggingface repository ID, e.g. bao/miao",
        required=False,
        default=None,
    )
    parser.add_argument(
        "--config",
        type=Path,
        required=False,
        help="Configuration file to be used",
        default="./config.yml",
    )

    args = parser.parse_args()
    input_raw = args.input
    config_path = args.config
    repo_id = args.repo_id
    if repo_id is not None and len(repo_id) < 2:
        repo_id = None

    the_config = None
    if config_path and os.path.exists(config_path) and os.path.isfile(config_path):
        the_config = _load_config(config_path)

    start_time = time.time()
    nb_file_uploaded = 0

    if input_raw is None:
        parser.print_help()
    elif not os.path.exists(input_raw):
        print("invalid path:", input_raw)
    elif os.path.isfile(input_raw):
        try:
            upload_file(input_raw, repo_id=repo_id, config=the_config)
            nb_file_uploaded = 1
        except Exception as e:
            print("Failed to load file", input_raw, ":", str(e))
            sys.exit(1)
    else:
        nb_file_uploaded = upload_dir(input_raw, repo_id, config=the_config)

    runtime = round(time.time() - start_time, 3)
    print("%s file uploaded in %s seconds " % (nb_file_uploaded, runtime))
