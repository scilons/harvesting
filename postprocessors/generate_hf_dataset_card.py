"""
Generate HF dataset card to enable integration into HF dataset framework
"""

import argparse
from collections import defaultdict
import logging
from pathlib import Path
import re
from typing import Literal, Tuple

import pandas as pd
from string import Template

import pyarrow.parquet as pq
import pyarrow as pa

from huggingface_hub.repocard import RepoCard

logger = logging.getLogger(__name__)

DEFAULT_CARD_TEXT_TEMPLATE = """# Some data name

Just testing... this dataset is temporary and will be removed soon.

## Usage

```python
from datasets import load_dataset

# init dataset in streaming mode
ds = load_dataset(repo_id, name="$config", split="$split", streaming=True)

# print the first item of the dataset
print(next(iter(ds)))
```


## License

Internal testing only
"""  # variables: $config, $split


def oscar_get_config_name_split_path_from_file_path(
    input_file_path: Path,
) -> Tuple[str, str, str]:
    config_name = input_file_path.parent.name
    dump = input_file_path.parent.parent.name

    split_path = f"data/{dump}/{config_name}/*.parquet"
    split_name = dump.replace(
        "-", "_"
    )  # some symbols like dashes '-' are not allowed in split names

    return config_name, split_name, split_path


def llm_datasets_get_config_name_split_path_from_file_path(
    input_file_path: Path,
) -> Tuple[str, str, str]:
    match = re.search(r"^(.*?)\.part-", input_file_path.name)

    if match:
        dataset_id = match.group(1)
        split_path = f"data/{dataset_id}.part-*-of-*.shuffled.parquet"
        split_name = "train"  # no extra splits
        config_name = dataset_id

        return config_name, split_name, split_path
    else:
        raise ValueError(
            f"Cannot extract dataset ID from input path: {input_file_path.name}"
        )


def scilons_get_config_name_split_path_from_file_path(
    input_file_path: Path,
) -> Tuple[str, str, str]:
    config_name = input_file_path.parent.name
    dump = input_file_path.parent.parent.name

    split_path = f"data/*.parquet"
    split_name = dump.replace(
        "-", "_"
    )  # some symbols like dashes '-' are not allowed in split names

    return config_name, split_name, split_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input_dir",
        required=True,
        help="Input is read from this directory (*.parquet files based on glob pattern arg)",
    )
    parser.add_argument("--repo_id", required=True, help="Huggingface repo id")
    parser.add_argument(
        "--input_glob_pattern",
        default="*/*/part-*.parquet",
        help="Finds files in input dir",
    )
    parser.add_argument(
        "--mode",
        default="oscar",
        type=str,
        help="Mode for generating dataset card (oscar, llm-datasets, scilons)",
    )
    parser.add_argument(
        "--override",
        action="store_true",
        help="Override existing dataset infos, otherwise existing configs are kept",
    )
    parser.add_argument("--debug", action="store_true", help="Verbose logging")
    args = parser.parse_args()

    logging.basicConfig(
        format="%(asctime)s - %(levelname)s - %(name)s -   %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        level=logging.DEBUG if args.debug else logging.INFO,
        handlers=[logging.StreamHandler()],
    )

    input_dir = args.input_dir
    input_dir_path = Path(input_dir)
    input_glob_pattern = args.input_glob_pattern  # <dump>/<language>/part-1.parquet
    repo_id = args.repo_id
    override = args.override
    mode = args.mode

    logger.info("starting ..")

    logger.info(f"{repo_id=}")
    logger.info(f"{mode=}")

    if mode == "oscar":
        get_config_name_split_path_from_file_path = (
            oscar_get_config_name_split_path_from_file_path
        )
    elif mode == "llm-datasets":
        get_config_name_split_path_from_file_path = (
            llm_datasets_get_config_name_split_path_from_file_path
        )
    elif mode == "scilons":
        get_config_name_split_path_from_file_path = (
            scilons_get_config_name_split_path_from_file_path
        )
    else:
        raise ValueError(f"{mode=}")

    try:
        # load existing card
        card = RepoCard.load(repo_id, repo_type="dataset")
    except IOError:
        # init new card
        card = RepoCard(content="")

    input_file_paths = list(input_dir_path.glob(input_glob_pattern))

    if not input_file_paths:
        raise FileNotFoundError("No input files found")

    # get schema from a single input file
    input_file_path = input_file_paths[0]
    logger.info(f"Getting schema from {input_file_path}")

    parquet_metadata = pq.read_metadata(input_file_path)
    # print(parquet_metadata)
    pa_schema = parquet_metadata.schema.to_arrow_schema()

    # convert to HF schema
    hf_features = []
    for field_name in pa_schema.names:
        field_idx = pa_schema.get_field_index(field_name)
        field_type = pa_schema[field_idx].type

        # if field_name == "text":
        #     hf_dtype = "large_string"
        # else:

        # if field_type == pa.string():
        #     hf_dtype = "string"
        # elif field_type == pa.large_string():
        #     hf_dtype = "large_string"  # Polars does not support the small string, so it coerces to large string.
        if field_type == pa.string() or field_type == pa.large_string():
            hf_dtype = "string"  # hard-coded to string (not large_string)
        elif field_type == pa.float32():
            hf_dtype = "float32"
        elif field_type == pa.uint32():
            hf_dtype = "uint32"
        elif field_type == pa.null():
            hf_dtype = "null"
        elif field_type == pa.int32():
            hf_dtype = "int32"
        elif field_type == pa.int16():
            hf_dtype = "int16"
        else:
            raise ValueError(f"Unsupported field type: {field_type}")

        hf_features.append(
            {
                "name": field_name,
                "dtype": hf_dtype,
            }
        )

    logger.info(hf_features)

    # get bytes and num examples from all files
    config_to_download_size = defaultdict(int)
    config_to_splits = {}
    for input_file_path in input_file_paths:
        config_name, split_name, split_path = get_config_name_split_path_from_file_path(
            input_file_path
        )

        file_bytes = input_file_path.stat().st_size
        file_rows = pq.read_metadata(input_file_path).num_rows

        config_to_download_size[config_name] += file_bytes

        if config_name not in config_to_splits:
            config_to_splits[config_name] = {}

        if split_name not in config_to_splits[config_name]:
            config_to_splits[config_name][split_name] = {
                "name": split_name,
                "num_bytes": file_bytes,
                "num_examples": file_rows,
                "path": split_path,
            }
        else:
            # increase
            config_to_splits[config_name][split_name]["num_bytes"] += file_bytes
            config_to_splits[config_name][split_name]["num_examples"] += file_rows

    if override:
        dataset_infos = []
        data_configs = []
    else:
        # extending existing dataset info
        logger.info(f"Extending dataset info: ")

        dataset_infos = card.data["dataset_info"] if "dataset_info" in card.data else []
        data_configs = card.data["configs"] if "configs" in card.data else []

    for config, splits in config_to_splits.items():
        dataset_info_splits = []
        for split in splits.values():
            dataset_info_splits.append(
                {
                    "name": split["name"],
                    "num_bytes": split["num_bytes"],
                    "num_examples": split["num_examples"],
                }
            )
        dataset_info_config = {
            "config_name": config,
            "features": hf_features,
            "splits": dataset_info_splits,
            "download_size": config_to_download_size[config],
            "dataset_size": config_to_download_size[config]
            * 4,  # estimated parquet compression factor
        }
        dataset_infos.append(dataset_info_config)

        config_data_files = []
        for split in splits.values():
            config_data_files.append(
                {
                    "split": split["name"],
                    "path": split["path"],
                }
            )

        data_config = {"config_name": config, "data_files": config_data_files}
        data_configs.append(data_config)

    # Update
    card.data["dataset_info"] = dataset_infos
    card.data["configs"] = data_configs

    if not card.text:
        random_config = list(config_to_splits.keys())[0]  # first config
        random_split = list(config_to_splits[random_config].keys())[0]  # first split
        card_tpl = Template(DEFAULT_CARD_TEXT_TEMPLATE)

        card.text = card_tpl.safe_substitute(config=random_config, split=random_split)

        # append stats by config
        stats_fields = ["num_bytes", "num_examples"]
        config_to_stats = {
            config: {
                f: sum([split_info[f] for split_name, split_info in splits.items()])
                for f in stats_fields
            }
            for config, splits in config_to_splits.items()
        }
        df = pd.DataFrame.from_dict(
            config_to_stats,
            orient="index",
        )

        card.text += "\n\n## Statistics\n\n" + df.to_markdown(floatfmt=".0f")

    card.push_to_hub(
        repo_id=repo_id,
        repo_type="dataset",
        commit_message="Syncing configs and data files",
    )

    logger.info(dataset_infos)
    logger.info(data_configs)

    # # verify
    # from datasets import load_dataset

    # ds = load_dataset(repo_id, name="de", split="2023_23", streaming=True)
    # logger.info(next(iter(ds)))

    logger.info("done")
