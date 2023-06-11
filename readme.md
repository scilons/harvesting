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

### Upload an existing archive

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

All the files with extensions `.gz`, `.tar`, `.zip` and `.bz2` are considered as archives.

