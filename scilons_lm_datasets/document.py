"""Data classes for the datatrove package."""

from dataclasses import dataclass
import datetime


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

    """

    text: str
    # id: str
    # url: str
    language: str
    # tlsh: str
    # text_len: int
    # lang_identification_prob: float
    # harmful_pp: float
    # warc_record_id: str
    # warc_date: str


def get_document_pa_schema():
    import pyarrow as pa

    return pa.schema(
        [
            ("text", pa.string()),
            ("language", pa.string()),
            # ("domain", pa.string()),
            # ("tlsh", pa.string()),
            # ("text_len", pa.uint32()),
            # ("lang_identification_prob", pa.float32()),
            # ("harmful_pp", pa.float32()),
            # ("warc_record_id", pa.string()),
            # ("warc_date", pa.string()),
        ]
    )
