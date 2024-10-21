"""Data classes for the datatrove package."""

from dataclasses import dataclass, field


@dataclass
class Document:
    """Main Document dataclass going through the processing pipeline

    Args:
        text: str
             the actual text content for each sample
        id: str
            a unique id (string) for this sample
        url: str
            url of the Web page
        domain: str
            extracted domain name of Web url
        tlsh: str
            local sensitive hash value
        text_len: int
            value of len(text), number of chars
        lang_identification_prob: float
            probability of language identifer
        harm_ful_pp: float
            perplexity of harmful content classifier
        warc_date: str
            date and time of warc file (crawling date)
        source_file_path: str
            relative path to ZIP file
        source_zip_content_path: str
            path within the ZIP file to the XML file
        metadata: dict
    """

    text: str
    # id: str
    # url: str
    language: str
    language_score: str
    # tlsh: str
    # text_len: int
    # lang_identification_prob: float
    # harmful_pp: float
    # warc_record_id: str
    # warc_date: str
    source_file_path: str | None = field(default=None)
    source_zip_content_path: str | None = field(default=None)
    # metadata: dict[str, str | int | float | bool] = field(default_factory=dict)

    # more metadata
    doi: str | None = field(default=None)
    authors: str | None = field(default=None)
    title: str | None = field(default=None)
    pdf_md5_hash: str | None = field(default=None)
    publisher: str | None = field(default=None)
    journal: str | None = field(default=None)
    journal_abbrev: str | None = field(default=None)
    publication_year: int = field(default=0)

    def __post_init__(self):
        if not isinstance(self.publication_year, int):
            self.publication_year = 0


def get_document_pa_schema():
    import pyarrow as pa

    return pa.schema(
        [
            ("text", pa.string()),
            ("language", pa.string()),
            ("language_score", pa.string()),
            # ("domain", pa.string()),
            # ("tlsh", pa.string()),
            # ("text_len", pa.uint32()),
            # ("lang_identification_prob", pa.float32()),
            # ("harmful_pp", pa.float32()),
            # ("warc_record_id", pa.string()),
            # ("warc_date", pa.string()),
            ("source_file_path", pa.string()),
            ("source_zip_content_path", pa.string()),
            ("doi", pa.string()),
            ("authors", pa.string()),
            ("title", pa.string()),
            ("pdf_md5_hash", pa.string()),
            ("publisher", pa.string()),
            ("journal", pa.string()),
            ("journal_abbrev", pa.string()),
            ("publication_year", pa.uint32()),
        ]
    )
