Collection of scientific data harvester for the SciLonS project.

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

Then be sure to login to your Hugging Face account: 

```
huggingface-cli login
```

or using an environment variable:

```
huggingface-cli login --token $HUGGINGFACE_TOKEN
```

`HUGGINGFACE_TOKEN` is available on your HuggingFace account settings (Access Tokens).

## Usage 

### Upload an existing archive

Usage is very complicated:

```
usage: upload.py [-h] [--input INPUT]

Upload archive(s) on HuggingFace Dataset Hub

optional arguments:
  -h, --help     show this help message and exit
  --input INPUT  path to either one archive file or a directory of archive files (will be all
                 updloaded recursively)
```

Upload an archive file: 

```console
python3 -m harvesting.upload --input ~/huggingface/test_dataset/sandbox2.tar.gz
```

Upload the archive files recursively in a repository:

```console
python3 -m harvesting.upload --input ~/huggingface/test_dataset
```

All the files with extensions `.gz`, `.tar`, `.zip` and `.bz2` are considered as archives.


