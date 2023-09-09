'''
Modest script to upload archives on HuggingFace dataset without git LFS
'''
import os
import sys
import time
import argparse
import yaml
from pathlib import Path
from huggingface_hub import HfApi

MAX_ATTEMPTS = 20
SLEEP_TIME_SECONDS = 30

def upload_dir(dir_path, repo_id=None, config=None):
    nb_archives = 0
    for root, directories, filenames in os.walk(dir_path):
        for filename in filenames: 
            if filename.endswith(".tar.gz") or filename.endswith(".zip") or filename.endswith(".bz2"):
                nb_archives += 1
                the_file = os.path.join(root,filename)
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
                            print(str(MAX_ATTEMPTS), "failed attempts, move to the next archive...")
    return nb_archives

def upload_file(file_path, repo_id=None, config=None):
    # note POSIX only below
    file_name = os.path.basename(file_path)
    token = _get_token(config)
    
    if config != None and repo_id == None:
        if "repo_id" in config:
            if config["repo_id"] != None and len(config["repo_id"]) > 1:
                repo_id = config["repo_id"]

    if repo_id == None:
        repo_id = "scilons/test_dataset"

    api = HfApi()
    if token == None:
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
            token=token
        )

def _load_config(config_path):
    yaml_settings = dict()
    yaml_config_file = os.path.abspath(config_path)
    with open(yaml_config_file) as f:
        yaml_settings.update(yaml.load(f, Loader=yaml.FullLoader))

def _get_token(config=None):
    the_token = None 

    # check config
    if config != None:
        if "hf_token" in config:
            if config["hf_token"] != None and len(config["hf_token"]) > 1:
                the_token = config["hf_token"]

    # check environment variable
    if the_token == None:
        the_token = os.getenv('HUGGINGFACE_TOKEN')

    return the_token

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Upload archive(s) on HuggingFace Dataset Hub")
    parser.add_argument("--input", type=str, help="path to either one archive file or a directory of archive files (will be all updloaded recursively)")
    parser.add_argument("--repo-id", type=str, help="path to either one archive file or a directory of archive files (will be all updloaded recursively)")
    parser.add_argument("--config", type=Path, required=False, help="configuration file to be used", default='./config.yml')

    args = parser.parse_args()
    input_raw = args.input
    config_path = args.config
    repo_id = None
    repo_id = args.repo_id
    if repo_id != None and len(repo_id) < 2:
        repo_id = None

    the_config = None
    if config_path and os.path.exists(config_path) and os.path.isfile(config_path):
        the_config = _load_config(config_path)

    start_time = time.time()
    nb_file_uploaded = 0

    if input_raw == None:
        print("usage: python3 -m harvesting.upload --input [path to archive file or to directory of archive files] --repo-id [HuggingFace repo identifier]")
    elif not os.path.exists(input_raw):
        print("invalid path:", input_raw)
    elif os.path.isfile(input_raw):
        try:
            upload_file(input_raw, repo_id=repo_id, config=the_config)
            nb_file_uploaded = 1
        except Exception as e:
            print("Failed to load file", input_raw,":", str(e))
            sys.exit(1)
    else:
        nb_file_uploaded = upload_dir(input_raw, repo_id, config=the_config)

    runtime = round(time.time() - start_time, 3)
    print("%s file uploaded in %s seconds " % (nb_file_uploaded, runtime))
