# Conversion scripts

## TEI2text

_Convert the rich, unambiguous, standard, generic, extendable TEI XML format of GROBID and Pub2TEI into
plain text._

**This script supports reading from Zip files without decompressing either the zip files are specified with `--tei-file` or if they are loacted under `--tei-corpus` specified directory path**

Notes: 
1. references callout are kept in text
2. sentences if present, are concatenated in paragraphs (one space is added between sentences, when not present)
3. The `--output` is mandatory when processing zip files


```bash
usage: TEI2text.py [-h] [--tei-file TEI_FILE] [--tei-corpus TEI_CORPUS] [--output OUTPUT]

Convert a TEI XML file into plain text format. Supports input as compressed Zip file.

options:
  -h, --help            show this help message and exit
  --tei-file TEI_FILE   path to a TEI XML file to convert (as XML or zip file)
  --tei-corpus TEI_CORPUS
                        path to a directory containing XML or ZIP files.
  --output OUTPUT       path to an output directory where to write the converted TEI XML file, default is the same directory as the input file
```

## TEI2LossyJSON

_Convert the rich, unambiguous, standard, generic, extendable TEI XML format of GROBID and Pub2TEI into
something similar to CORD-19 degraded JSON format (let's call it a working format)_

```bash
usage: TEI2LossyJSON.py [-h] [--tei-file TEI_FILE] [--tei-corpus TEI_CORPUS]
                        [--output OUTPUT]

Convert a TEI XML file into CORD-19-style JSON format

optional arguments:
  -h, --help            show this help message and exit
  --tei-file TEI_FILE   path to a TEI XML file to convert
  --tei-corpus TEI_CORPUS
                        path to a directory of TEI XML files to convert
  --output OUTPUT       path to an output directory where to write the
                        converted TEI XML file, default is the same directory
                        as the input file

```

Example: 
> python converters/TEI2LossyJSON.py --tei-file /Users/lfoppiano/Downloads/gashteovski2019opiec.pdf.tei.xml 


## Lossy JSON format description

While an XML encoding offers a comprehensive document model covering all type of usages, extensions and a data validation schema, remaining readable by a human, XML is complex and challenging to use by a majority of today developers. For this reason, a simple JSON format, limited to the particular scope of interest is now often introduced for more easily engaging users.

[CORD-19](https://www.semanticscholar.org/cord19) (COVID-19 Open Research Dataset) is a recent dataset of academic article full texts about the COVID-19 disease and related coronavirus research. It was produced and is maintained by the [Allen Institute for AI](https://allenai.org), in partnership with various institutions, the [NIH](https://www.nlm.nih.gov), [CZI](https://chanzuckerberg.com/ ), [IBM](https://www.ibm.com), the [University of Georgetown](https://www.georgetown.edu), the [University of Washington](https://www.washington.edu) and [Microsoft](https://www.microsoft.com). Its main objective is to support text mining and NLP research on COVID-19 publications. A large [Kaggle](https://www.kaggle.com/allen-institute-for-ai/CORD-19-research-challenge) competition based on the CORD-19 dataset took place earlier in 2020.

The CORD-19 JSON format is a simple full text format providing a simplified view of a document structure, in particular without any inline mark-up and metadata. Annotations are only locally specified with character offsets. Using this format is a way to ensure that the dataset will be easy to reuse in the next years by a broad public of developers, researchers and students.

## Full text structure

The JSON full text format retains only basic structures:

- list of paragraphs (including figure and table captions, and formula/equations)

- immediate `section` title for the paragraph (element without `section` attribute is a section title)

- distinction between text from the "abstract" and from the "text body" (i.e. same as the "description" for a patent)

- reference markers

For example:

```json
{
    "abstract": [
        {
            "text": "The emergence of profit-based online platforms related to the Sharing Economy, such as BlaBlaCar and Airbnb, provides new means for end users to create an income from their possessions...",
        }
    ],
    "body_text": [
        {
            "text": "Introduction",
        },
        {
            "section": "Introduction",
            "text": "The Internet has dramatically changed the production and distribution of consumer goods and services. Users have seized these new opportunities to bypass well-established businesses for production and trade. ...",
        },
        {
            "section": "Introduction",
            "text": "Due to its rapid growth, this sector has been largely scrutinized in the media and in the academic literature. Codagnone et al. (2016) provide an extensive literature review showing how the potential of these platforms is widely assumed to be correlated with regulatory matters. ...",
        }
    ]
}
```

Reference markers to bibliographical references (`"type": "bibr"`), figures (`"type": "figure"`), tables (`"type": "table"`) and formula/equation (`"type": "formula"`) are encoded with character offset values for each paragraph in a separated JSON element called `ref_spans`:

```json
{
    "body_text": [
        {
            "section": "Introduction",
            "text": "Due to its rapid growth, this sector has been largely scrutinized in the media and in the academic literature. Codagnone et al. (2016) provide an extensive literature review showing how the potential of these platforms is widely assumed to be correlated with regulatory matters. In the same line, Frenken (2017) sketches three potential futures of sharing based on different institutional decisions by the markets, governments and the public.",
            "ref_spans": [
                {
                    "type": "bibr",
                    "start": 111,
                    "text": "Codagnone et al. (2016)",
                    "end": 134
                },
                {
                    "type": "bibr",
                    "start": 297,
                    "text": "Frenken (2017)",
                    "end": 311
                }
            ]
        }
    ]
}
```

The CORD-19 format also includes bibliographical references with a simplified list of metadata. However, it is not relevant for our use-case, so we ignore this section. The segmentation of bibliographical references follow rules specific to this type of data, which are covered by other tools.

## Sentence boundaries

Following the general approach of the CORD-19 JSON format, the sentence boundaries are expressed with character offset values for each paragraph in a  separated JSON element called `sentence_spans`. Here is an example of three sentence boundaries for a paragraph part of the abstract of an article:

```json
"abstract": [
    {
      "text": "MicroRNAs (miRNAs) are a family of small, non-coding RNA species functioning as negative regulators of multiple target genes including tumour suppressor genes and oncogenes. Many miRNA gene loci are located within cancer-associated genomic regions. To identify potential new amplified oncogenic and/or deleted tumour suppressing miRNAs in lung cancer, we inferred miRNA gene dosage from high dimensional arrayCGH data.",
      "sentence_spans": [
        {
          "start": 0,
          "end": 173
        },
        {
          "start": 174,
          "end": 248
        },
        {
          "start": 249,
          "end": 418
        }
        ]
    }
]
```

The motivation for keeping some basic document structure information together with the sentence boundaries is to be able to benchmark sentence splitting tools both in the context of "raw" text (without any structure information) and with structure information coming from some document-level encoding. In principle, technical and scientific publications come as document-level encoding (via PDF or in publisher's XML schema) with structures and as rich text. Working with raw text supposes that some upstream process has extracted only the text content, thus destroyed some existing structure information, which might happen in some data pipelines. Processing raw text also offers some flexibility of usage, and thus should be also evaluated.

### Character offset ranges convention

Character offset ranges with start and end position exclusive, used most commonly by Java, Scala, Javascript, Python/Golang slices or Rust for instance

## Metadata

We keep bibliographical metadata minimum as they are mostly not relevant for the task.

### Document identifier

At document level, we identify the document with one single identifier, one or several of `DOI` (for NPL), `PMCID` (for the subset of NPL coming from PubMed Central - a DOI is not always available), an `XP` number for standards or the patent publication number in `EPODOC` format.

```json
{
    "identifier": {
        "DOI": "10.1186/1471-2407-14-365",
        "PMCID": "PMC4057561"
    },
    "abstract": [
    ],
    "body_text": [
    ]
}
```

For a patent document:

```json
{
    "identifier": {
        "EPODOC": "EP1059354A2"
    },
    "abstract": [
    ],
    "body_text": [
    ]
}
```
