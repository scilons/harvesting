import os
import shutil
import argparse
import sys

# the following type of archives will be copied, e.g. we exclude pdf for example
archives_types = ["jats.zip", "map.jsonl.gz", "metadata.zip", "software.zip", "tei.zip"]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Create archives of full text resources by file types"
    )
    parser.add_argument(
        "--source",
        type=str,
        help="path to the root repository of archives, containing n partitions",
    )
    parser.add_argument(
        "--destination", type=str, help="path where to write the backup archives"
    )

    args = parser.parse_args()
    source = args.source
    destination = args.destination

    # check output path
    if source == None:
        print("source path not specified")
        sys.exit(1)
    if not os.path.exists(source):
        print("invalid source path:", source)
        sys.exit(1)
    if not os.path.isdir(source):
        print("source path is not a path to a directory:", source)
        sys.exit(1)

    if destination == None:
        print("destination path not specified")
        sys.exit(1)
    if not os.path.exists(destination):
        print("invalid destination path:", destination)
        sys.exit(1)
    if not os.path.isdir(destination):
        print("destination path is not a pth to a directory:", destination)
        sys.exit(1)

    n = 0
    d = 0
    for directory in os.listdir(source):
        if os.path.isdir(os.path.join(source, directory)):
            # create directory in destination
            if not os.path.exists(os.path.join(destination, directory)):
                try:
                    os.mkdir(os.path.join(destination, directory))
                    d += 1
                except OSError as error:
                    print(error)
                    continue

            for file in os.listdir(os.path.join(source, directory)):
                if file in archives_types:
                    # copy TEI archive
                    shutil.copyfile(
                        os.path.join(source, directory, file),
                        os.path.join(destination, directory, file),
                    )
                    n += 1

    print("backup done:", str(d), "directory copied", str(n), "files copied")
