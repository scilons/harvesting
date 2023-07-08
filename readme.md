Collection of scientific data harvester for the SciLonS project.

## Standard harvesters 

* [biblio_glutton_harvester](https://github.com/kermitt2/biblio_glutton_harvester): a large scale Harvester for the full Unpaywall collection, supporting S3 and Swift cloud storage, robust and full of tricks. It is the main harvester used for full texts. 

* [arxiv_harvester](https://github.com/kermitt2/arxiv_harvester): for creating a mirror of all arXiv resources in a cloud storage, with consistent naming to access any individual files.

The following are extra scripts developed for managing/storing full texts in the SciLonS project.

## Requirements

This has been tested with Python 3.8-3.9. 

## Install

```console
> git clone https://github.com/scilons/harvesting.git
> cd harvesting/
```

It is advised to setup first a virtual environment to avoid falling into one of these gloomy python dependency marshlands:

```console
> virtualenv --system-site-packages -p python3 env
> source env/bin/activate
```

Install the dependencies, use:

```console
> python3 -m pip install -r requirements.txt
```

Finally install the project in editable state

```console
> python3 -m pip install -e .
```

## Authenticate

Three options: login to your HuggingFace account with command line or add your secret token in the config file or add the secret token as environment variable. 

`HUGGINGFACE_TOKEN` is available on your HuggingFace account settings (Access Tokens).

### Login with command line

Assuming `huggingface-cli` is installed, login to your HuggingFace account

```console
huggingface-cli login
```

### Config file

Enter your HuggingFace repo token in the config file `config.yaml`:

```yaml
token: ~
```

### Environment variable

```console
export HUGGINGFACE_TOKEN="HERE_THE_SECRET_TOKEN_FROM_HF"
echo $HUGGINGFACE_TOKEN
```

## Usage 

### Create archives 

The following script creates archives corresponding to different types of full text resource files, from a large hierarchy of full text resources
following the description in <https://github.com/scilons/documentation/blob/main/references/resource_file_organisation.md>. Resources files are distributed by their UUID, with a catalogue to describe every UUID, to manage typically hundred millions of files. 

The types of resource such as PDF, TEI XML, JATS XML, JSON metadata, images assets, thumbnails, etc. will be associated to different archive, with same common UUID prefix path in the different archives as documented. 

```
usage: create_archives.py [-h] [--input INPUT] [--output OUTPUT] [--config CONFIG]

Create archives of full text resources by file types

optional arguments:
  -h, --help       show this help message and exit
  --input INPUT    path to the repository of full text resources using UUID distribution and
                   directory structure
  --output OUTPUT  path where to write the archives
  --config CONFIG  configuration file to be used, optional
```

Create archives from a full text resource data path: 

```
python3 -m harvesting.create_archives --input ~/article_dataset_builder/data --output ~/tmp/test_tar
...
ls ~/tmp/test_tar
jats.tar.gz  metadata.tar.gz  pdf.tar.gz  tei.tar.gz
```

Note: Archive files are overwritten ! Be sure to write the archives in a proper location and move/upload them before reusing the output path. Be sure  process are not writing archives concurrently.

### Upload existing archives

```
usage: upload.py [-h] [--input INPUT] [--repo-id REPO_ID] [--config CONFIG]

Upload archive(s) on HuggingFace Dataset Hub

optional arguments:
  -h, --help         show this help message and exit
  --input INPUT      path to either one archive file or a directory of archive files (will be
                     all updloaded recursively)
  --repo-id REPO_ID  path to either one archive file or a directory of archive files (will be
                     all updloaded recursively)
  --config CONFIG    configuration file to be used
```

Upload an archive file: 

```console
python3 -m harvesting.upload --input ~/huggingface/test_dataset/sandbox2.tar.gz
```

Upload the archive files recursively in a repository and specify a config file containing the HuggingFace access token:

```console
python3 -m harvesting.upload --input ~/huggingface/test_dataset --config myconfig.yaml
```

All the files with extensions `.tar.gz`, `.zip` and `.bz2` are considered as archives.

