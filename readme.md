## Collection of parsers for scientific data for the SciLonS project

### Standard harvesters for full texts

The following tools have been developed for harvesting/managing/storing full texts at scale. They are reused for the SciLonS project.

* [biblio_glutton_harvester](https://github.com/kermitt2/biblio_glutton_harvester): a large scale Harvester for the full Unpaywall collection, supporting S3 and Swift cloud storage, robust and full of tricks. It is the main harvester used for full texts. 

* [arxiv_harvester](https://github.com/kermitt2/arxiv_harvester): for creating a mirror of all arXiv resources in a cloud storage, with consistent naming to access any individual files. This mirror can then be used by [biblio_glutton_harvester](https://github.com/kermitt2/biblio_glutton_harvester) to secure harvesting of arXiv data.

The following tools are used to "ingest" the harvested content, transforming PDF, JATS, and LaTeX files into the same customized TEI XML adapted to further processing. The transformation into TEI are realized with no or minimal information loss, keeping a lot of options for serializing documents into text for training LLM. 

* [grobid](https://github.com/kermitt2/grobid): service for transforming PDF into TEI XML

* [grobid_client_python](https://github.com/kermitt2/grobid_client_python): GROBID client for processing directory of PDF in parallel

* [Pub2TEI](https://github.com/kermitt2/Pub2TEI): utility for transforming a variety of publisher XML format, including NLM JATS, into the same TEI XML format as GROBID, without loss of encoding information.

* [LaTeXML custom fork](https://github.com/kermitt2/LaTeXML): utility for transforming a LaTeX files into the same TEI XML format as GROBID (including formulas).

We assume than the harvesting and the ingestion have been realized, and we have as strating point for these parsers a collection of documents formatted into the uniform TEI XML schema. 


### Install

This has been tested with Python <strike>3.8-3.9.</strike> 3.10

```console
> git clone https://github.com/scilons/harvesting.git
> cd harvesting/
```

It is advised to set up first a virtual environment to avoid falling into one of these gloomy python dependency marshlands:

```console
> virtualenv --system-site-packages -p python3 env
> source env/bin/activate
```


Install the package with dependencies, use:

```console
> make install
```

Or only install the dependencies, use:

```console
> python3 -m pip install -r requirements.txt
```

Finally install the project in editable state

```console
> python3 -m pip install -e .
```

### TEI2text for parsing structured full text

This is the parser for the TEI XML documents, to be used and extended as needed. 

_Convert the rich, unambiguous, standard, generic, extendable TEI XML format of GROBID, Pub2TEI and LaTeXML into plain text._

This script supports reading from the Zip files produced by the full text harvester, without decompressing either the zip files are specified with `--input-file` or if they are located under `--input-corpus` specified directory path. 

We can configure the serialization with the `config.yml` file (see also PR [#4](https://github.com/scilons/harvesting/pull/4)): 

```yaml
# configuration for the transformation of full text TEI XML into txt

# formula serialization, one of "tex" (original latex formula) or "semantics" (series of symbols rendered in the 
# right encoding, e.g. n−∑j=β)  
formula: "semantics"

# bibliographical reference section, if true it will be serialized too, otherwise entirely skipped
bibliographical_section: true

# serialization of reference markers, one of "original" for original callout or "author_title" for replacing reference
# markers by these two metadata (like Galactic)
reference_markers: "author_title"

# table formatting, one of "text" or "markdown" (not implemented yet)
table: "text"
```

Other usage information: 
1. sentences if present, are concatenated in paragraphs (one space is added between sentences, when not present)
2. If no `--output` is provided, the default directory is the same directory as the input file

```bash
usage: TEI2text.py [-h] [--input-file INPUT_FILE] [--input-corpus INPUT_CORPUS] [--output OUTPUT]

Convert TEI XML files into plain text format. Supports input as compressed Zip file.

optional arguments:
  -h, --help            show this help message and exit
  --input-file INPUT_FILE
                        path to a TEI XML file or a Zip file containing TEI XML files to convert
  --input-corpus INPUT_CORPUS
                        path to a directory containing XML or ZIP files.
  --output OUTPUT       path to an output directory where to write a zip file containing the converted
                        text file, default is the same directory as the input file
```

Example:

> python3 parsers/TEI2text.py --input-corpus test/ --output test/tmp/

The TEI files in a zip file present under the path specified by `--input-corpus` (for example `test.zip`) will be converted in a ZIP archive containing the text files in a ZIP with `_txt.zip` extension (for example `test_txt.zip`) in the specified output. TEI files present under the path specified by `--input-corpus` (not in an archive) will also be converted. `.tei.xml` extension is replaced in the text converted files by a `*.txt` extension if main language of the article is unknown or `*.lang.txt` if the main language of the article is known (ISO 2 char language code, e.g. `*.en.txt`).

Path of files within a zip archive: The path to a TEI file present in a zip archive is replicated in the produced zip archives with the converted text files.

### Postprocessing

The postprocessing script is used to clean the text files produced by the TEI2text parser. It removes the metadata and the references sections, and it normalizes the text, remove duplicates, etc.. 
It's a pipeline based on the datatrove library and can be extended with new processors. 

Before starting, if you are running the pipeline locally on a mac or if you plan to read/write through Huggingface, create a `.env` file with the following content:
```bash
HUGGINGFACEHUB_API_TOKEN={YOUR_HUGGINGFACEHUB_API_TOKEN}
OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
```

To run the pipeline, use the following command:
```bash
python -m postprocessors.scilons_pipeline_local 
```

The version `[scilons_pipeline.py](postprocessors/scilons_pipeline.py)` is supposed to be run on a cluster with slurm. 

### Other unused stuff

You can reasonably stop reading at this point. 

#### Create archives 

For reference only, because this is already done by [biblio_glutton_harvester](https://github.com/kermitt2/biblio_glutton_harvester).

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

#### Upload existing archives

For reference only, a script to load files on HuggingFace dataset. Given the size of our corpus, we do not use HuggingFace dataset but cloud object storage and HPC volume.

**Authenticate**

Three options: login to your HuggingFace account with command line or add your secret token in the config file or add the secret token as environment variable. 

`HUGGINGFACE_TOKEN` is available on your HuggingFace account settings (Access Tokens).

Enter your HuggingFace repo token in the config file `config.yml`:

```yaml
token: ~
```

Or add it as environment variable:

```console
export HUGGINGFACE_TOKEN="HERE_THE_SECRET_TOKEN_FROM_HF"
echo $HUGGINGFACE_TOKEN
```

**Login with command line**

Assuming `huggingface-cli` is installed, login to your HuggingFace account

```console
huggingface-cli login
```

**Usage**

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
python3 -m harvesting.upload --input ~/huggingface/test_dataset --config myconfig.yml
```

All the files with extensions `.tar.gz`, `.zip` and `.bz2` are considered as archives.

## Preparing data for language model training

This repository also contains the scripts for preparing the pretraining data of language models.
We use the [lm-datasets framework](https://github.com/malteos/lm-datasets) for this. 
The corresponding scripts and configs are organized as follows:

- `scilons_lm_datasets`: A Python package that extends the lm-datasets framework and uses TEI2text parser.
- `configs/lm_datasets_configs`: Configuration files are stored in this directory.
- `scripts`: Bash/slurm scripts that execute the data preparation are stored and documented in this directory.


## Development & Testing

### Unit tests

```bash
make test
```

### Linting

```bash
make lint
```

## License

Apache 2.0