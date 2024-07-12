from llm_datasets.datasets.dataset_registry import get_class_by_import_string

ALL_DATASET_IMPORTS = [
    ".datasets.scilons_unpaywall.ScilonsUnpaywallDataset",
]


def get_registered_dataset_classes():
    return [
        get_class_by_import_string(
            clss, relative_base_package="scilons_harvesting.llm_datasets"
        )
        for clss in ALL_DATASET_IMPORTS
    ]
