'''
Modest script to upload archives on HuggingFace dataset without git LFS
'''
import os
import time
import argparse
from huggingface_hub import HfApi

def upload_dir(dir_path):
    nb_archives = 0
    for root, directories, filenames in os.walk(dir_path):
        for filename in filenames: 
            if filename.endswith(".gz") or filename.endswith(".tar") or filename.endswith(".zip") or filename.endswith(".bz2"):
                nb_archives += 1
                the_file = os.path.join(root,filename)
                try:
                    upload_file(the_file)
                except Exception as e:
                    print("Failed to load file", the_file, str(e))
                    print("Continue uploading...")
    return nb_archives


def upload_file(file_path):
    # note POSIX only below
    file_name = os.path.basename(file_path)
    api = HfApi()
    api.upload_file(
        path_or_fileobj=file_path,
        path_in_repo=file_name,
        repo_id="scilons/test_dataset",
        repo_type="dataset",
    )

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Upload archive(s) on HuggingFace Dataset Hub")
    parser.add_argument("--input", type=str, help="path to either one archive file or a directory of archive files (will be all updloaded recursively)")
    
    args = parser.parse_args()
    input_raw = args.input

    start_time = time.time()
    nb_file_uploaded = 0

    if input_raw == None:
        print("usage: python3 -m harvesting.upload [path to archive file or to directory of archive files]")
    elif not os.path.exists(input_raw):
        print("invalid path:", input_raw)
    elif os.path.isfile(input_raw):
        try:
            upload_file(input_raw)
            nb_file_uploaded = 1
        except Exception as e:
            print("Failed to load file", input_raw, str(e))
            sys.exit(0)
    else:
        nb_file_uploaded = upload_dir(input_raw)

    runtime = round(time.time() - start_time, 3)
    print("%s file uploaded in %s seconds " % (nb_file_uploaded, runtime))
