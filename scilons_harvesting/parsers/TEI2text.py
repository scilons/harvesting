"""Convert the rich, unambiguous, standard, generic, extendable TEI XML format
of GROBID, Pub2TEI and LaTeXML into simple serialized text.

The textual format can be used and adapted to training/fine tuning of LLM.

Derived from the TEI to JSON transformation originally here:
https://github.com/howisonlab/softcite-dataset/blob/master/code/corpus/TEI2LossyJSON.py
"""

import argparse
import dataclasses
import logging
import ntpath
import os
import re
import xml
import zipfile
from pathlib import Path
from typing import IO, Dict, Tuple, Union
from xml.sax import make_parser

import dateparser
import yaml

from scilons_harvesting.llm_datasets.grobid_config import GrobidConfig
from scilons_harvesting.utils.lang_detector import LangDetector

try:
    import StringIO
except ImportError:
    from io import StringIO

logger = logging.getLogger(__name__)


# TODO: move to separate files
class TEIContentHandler(xml.sax.ContentHandler):
    """TEI XML SAX handler for reading sections/paragraph with mixed content
    within xml text tags.

    As the XML content is read, we write the serialized text
    """

    LATEXML_FAILURE_MSG = (
        "An error in the conversion from LaTeX to XML has occurred here."
    )

    inline_elements = ["ref", "hi", "label", "rs"]

    # working variables

    # stringIO for current text read in the XML before the parsing event
    accumulated = None

    # true if we are in the abstract section
    in_abstract = False

    # true if we are in a foot note
    is_footnote = False

    # true if we have a raw text version (not parsed) for the current element, we might
    # prefered to use such raw text when serializing because it is identical with the original text
    is_raw = False

    # true if we are in a section header
    in_head_section = False

    # true if we are in the source description part of a document header
    in_sourceDesc = False

    # true if we are in the header part
    in_header = False

    # titles
    in_main_title = False
    in_title_journal = False
    in_title_journal_abbrev = False

    # true if in the publication statements
    in_publication_stmt = False

    # true if we are in the bibliographical reference section
    in_references = False

    # true if the current section has sentence segmentation
    has_s_element = False

    # true if the current formula is inline
    is_inline_formula = False

    # true if we are in a formula
    in_formula = False

    # flag to print list of keywords
    is_first_term = True

    # keep track of the type of the current parsed idno (DOI, PMID, etc.)
    idno_type = None

    # true if the bibliographical reference is expressed as a bibl element (inline reference
    # with mark-up), in contrast to fully structured bibliographical element (<listBibl>)
    in_bibl = False

    # true if we are within a table
    in_table = False

    # for itemized list, we keep track if a bullet/number label has been serialized or not inside a given item
    in_item = False
    in_list = False
    label_out = False

    # if needed a bibliographical reference map associating reference index with reference structure
    reference_map = None

    # if no raw reference string is available, we create one from the parsed reference, this is
    # very short string so no need to use StringIO
    reference_string = None
    ref_marker_produced = False

    # formula is a bit tricky with different notations, so we pre-build it
    formula_string = None

    # stringIO corresponding to the converted text document
    document = None
    metadata = {
        "doi": None,
        "authors": None,
        "title": None,
        "pdf_md5_hash": None,
        "publisher": None,
        "journal": None,
        "publication_year": None,
        "language": None,
    }
    current_author_str = None

    config = None

    # ISO language code of the main language of the article
    language = None

    def __init__(self, config=None, langid_model=None):
        xml.sax.ContentHandler.__init__(self)
        self.config = config
        self.langid_model = langid_model

    def startElement(self, name, attrs):
        if (
            _is_not_empty_stream(self.accumulated)
            and name in self.inline_elements
            and not self.in_header
        ):
            self.document.write(self.accumulated.getvalue())

        # formula can be inline or not
        if name == "formula":
            self.is_inline_formula = False
            self.formula_string = ""
            if attrs.getLength() != 0:
                if "rend" in attrs and attrs.getValue("rend") == "inline":
                    # this is inline formula
                    self.document.write(self.accumulated.getvalue())
                    self.is_inline_formula = True

        # we serialize latex equation here based on @alttext
        if name == "m:math":
            if "alttext" in attrs and self.config["formula"] == "tex":
                self.formula_string = "$" + attrs.getValue("alttext") + "$"

        if (
            name == "m:mi"
            or name == "m:mo"
            or name == "m:mn"
            or name == "m:ms"
            or name == "m:mtext"
            or name == "m:mspace"
        ):
            if self.config["formula"] == "semantics":
                self.formula_string = ""

        # reset read text in XML
        self.clear()

        if name == "TEI" or name == "tei":
            # beginning of a document, so reinit everything
            if self.document is not None:
                self.document.close()
            self.document = StringIO()
            self.metadata = {
                "doi": StringIO(),
                "authors": [],
                "title": StringIO(),
                "pdf_md5_hash": StringIO(),
                "publisher": StringIO(),
                "journal": StringIO(),
                "journal_abbrev": StringIO(),
                "publication_year": StringIO(),
                "language": StringIO(),
                "language_score": StringIO(),
            }
            self.accumulated = StringIO()

            self.in_main_title = False
            self.in_title_journal = False
            self.in_title_journal_abbrev = False
            self.in_main_title = False
            self.in_abstract = False
            self.in_publication_stmt = False
            self.is_footnote = False
            self.in_head_section = False
            self.in_sourceDesc = False
            self.in_header = False
            self.has_s_element = False
            self.in_references = False
            self.is_inline_formula = False
            self.in_formula = False
            self.is_first_term = True
            self.idno_type = None
            self.in_bibl = False
            self.in_item = False
            self.in_list = False
            self.label_out = False

            self.current_author_str = StringIO()

        elif name == "teiHeader":
            self.in_header = True

        elif name == "abstract":
            self.in_abstract = True
            self.document.write(os.linesep)

        elif name == "sourceDesc":
            self.in_sourceDesc = True

        elif name == "head":
            self.in_head_section = True

        elif name == "s":
            self.has_s_element = True

        elif name == "note":
            # footnotes will be considered as paragraphs, other notes are not relevant (in header or recurring head notes)
            self.is_footnote = False
            if attrs.getLength() != 0:
                if "place" in attrs and attrs.getValue("place") == "foot":
                    # this is a footnote that can usually be serialized
                    self.is_footnote = True
                if "type" in attrs and (
                    attrs.getValue("type") == "raw_affiliation"
                    or attrs.getValue("type") == "raw_reference"
                ):
                    # this is note element for the raw text content of affiliation or references
                    self.is_raw = True

        elif name == "keywords":
            self.document.write("Keywords: ")
            self.is_first_term = True

        elif name == "listBibl":
            self.in_references = True
            if self.config["bibliographical_section"]:
                self.document.write("References")
                self.document.write(os.linesep)
                self.document.write(os.linesep)

        elif name == "biblStruct" and self.in_references:
            self.reference_string = ""

        elif name == "publicationStmt":
            self.in_publication_stmt = True

        elif name == "title" and self.in_header:
            if attrs.getLength() != 0:
                if "level" in attrs and attrs.getValue("level") == "j":
                    if "type" in attrs and attrs.getValue("type") == "abbrev":
                        self.metadata["journal_abbrev"] = StringIO()
                        self.in_title_journal_abbrev = True
                    else:
                        self.metadata["journal"] = StringIO()
                        self.in_title_journal = True
                elif "level" in attrs and attrs.getValue("level") == "a":
                    if "type" in attrs and attrs.getValue("type") == "main":
                        self.in_main_title = True

        elif (
            (name == "date" or name == "year")
            and "type" in attrs
            and attrs["type"] == "published"
            and self.in_header
        ):
            if "when" in attrs:
                # split = attrs['when'].split('-')
                if len(self.metadata["publication_year"].getvalue().strip()) == 0:
                    self.metadata["publication_year"].write(attrs["when"])

        elif name == "idno" and self.in_sourceDesc:
            if "type" in attrs:
                if attrs.getValue("type") in ["DOI", "MD5"]:
                    self.idno_type = attrs.getValue("type")

        elif name == "idno" and self.in_references:
            if attrs.getLength() != 0:
                if "type" in attrs:
                    self.idno_type = attrs.getValue("type")

        elif name == "author" and self.in_sourceDesc:
            self.current_author_str = StringIO()

        elif name == "bibl" and self.in_references:
            self.in_bibl = True

        elif name == "item" and not self.in_references and not self.in_header:
            self.in_item = True

        elif name == "list" and not self.in_references and not self.in_header:
            self.in_list = True

        elif name == "table":
            self.in_table = True

        elif name == "text":
            if attrs.getLength() != 0:
                if "xml:lang" in attrs:
                    self.language = attrs.getValue("xml:lang")

        elif name == "language":
            if attrs.getLength() != 0:
                if "ident" in attrs:
                    # "zxx" is unknown value via Pub2TEI, it was removed in latest Pub2TEI version, but still
                    # present on the Jetstream 2 document for example
                    if attrs.getValue("ident") != "zxx":
                        self.language = attrs.getValue("ident")

        elif name == "ref" and not self.in_header:
            self.ref_marker_produced = False
            if self.config["reference_markers"] != "original":
                # we need the target of the reference to build an alternative reference marker
                if attrs.getLength() != 0:
                    is_biblio_ref = False
                    current_ref = None
                    if "type" in attrs and attrs.getValue("type") == "bibr":
                        # this is a ref of type bibr, so bibliographical reference
                        is_biblio_ref = True
                    else:
                        # no @type in <ref> with latex source, but we can get the type by the prefix of @target
                        if "target" in attrs:
                            current_ref = attrs.getValue("target")
                            # remove starting "#" for the @target
                            if current_ref.startswith("#"):
                                current_ref = current_ref[1:]
                            if current_ref.startswith("bib."):
                                is_biblio_ref = True

                    if is_biblio_ref:
                        if "target" in attrs:
                            if current_ref is None:
                                current_ref = attrs.getValue("target")
                                # remove starting "#" for the @target
                                if current_ref.startswith("#"):
                                    current_ref = current_ref[1:]

                            if current_ref in self.reference_map:
                                reference_struct = self.reference_map[current_ref]
                                # serialize the reference as indicated in the config
                                if self.config["reference_markers"] == "author_title":
                                    ref_string = _serialize_author_title(
                                        reference_struct
                                    )
                                    if ref_string is not None:
                                        self.document.write(
                                            "[START_REF]" + ref_string + "[END_REF]"
                                        )
                                        self.ref_marker_produced = True

    def endElement(self, name):
        if name == "head":
            local_header = self.accumulated.getvalue()
            # avoid double reference section header via Pub2TEI
            if local_header.lower() != "references":
                if self.in_table:
                    self.document.write("\nTable: " + local_header)
                else:
                    self.document.write(local_header)
                self.document.write(os.linesep)
                self.document.write(os.linesep)
            self.in_head_section = False

        elif name == "div":
            self.document.write(os.linesep)

        elif name == "title" and self.in_sourceDesc:
            if self.in_main_title:
                self.document.write(self.accumulated.getvalue())
                self.document.write(os.linesep)
                self.document.write(os.linesep)
                self.metadata["title"].write(self.accumulated.getvalue())
                self.in_main_title = False

        elif name == "title" and self.in_header:
            if self.in_title_journal_abbrev:
                self.metadata["journal_abbrev"].write(self.accumulated.getvalue())
                self.in_title_journal_abbrev = False
            elif self.in_title_journal:
                self.metadata["journal"].write(self.accumulated.getvalue())
                self.in_title_journal = False

        elif name == "title" and self.in_references:
            local_string = self.accumulated.getvalue().strip()
            if self.reference_string is not None:
                self.reference_string += local_string
                if local_string.endswith("."):
                    self.reference_string += " "
                else:
                    self.reference_string += ". "
            elif self.in_bibl and self.config["bibliographical_section"]:
                self.document.write(self.accumulated.getvalue())
                self.document.write(". ")

        elif name == "author" and self.in_sourceDesc:
            self.metadata["authors"].append(self.current_author_str.getvalue().strip())
            self.current_author_str = StringIO()

        elif name == "author" and self.in_references:
            if self.reference_string is not None:
                self.reference_string += ", "
            elif self.in_bibl and self.config["bibliographical_section"]:
                self.document.write(self.accumulated.getvalue().strip())
                self.document.write(". ")

        elif name == "note":
            if self.is_footnote and not self.is_raw:
                self.document.write(self.accumulated.getvalue())
                self.document.write(os.linesep)
                self.reference_string = None

            self.is_footnote = False
            self.is_raw = False

        elif name == "publicationStmt":
            self.in_publication_stmt = False

        elif name == "publisher" and self.in_publication_stmt:
            self.metadata["publisher"].write(self.accumulated.getvalue())

        elif name == "hi":
            if not self.in_references:
                self.document.write(self.accumulated.getvalue())
            elif self.reference_string is not None:
                local_string = self.accumulated.getvalue().strip()
                if self.reference_string is not None:
                    self.reference_string += local_string
                    if local_string.endswith("."):
                        self.reference_string += " "
                    else:
                        self.reference_string += ". "
            elif self.in_bibl and self.config["bibliographical_section"]:
                self.document.write(self.accumulated.getvalue())

        elif name == "rs":
            self.document.write(self.accumulated.getvalue())

        elif name == "p" or name == "figDesc" or (name == "note" and self.is_footnote):
            # end of paragraph
            if not self.in_header or self.in_abstract:
                self.document.write(self.accumulated.getvalue().replace("\n", " "))
                self.document.write(os.linesep)
                if not self.has_s_element:
                    self.document.write(os.linesep)

            if name == "note" and self.is_footnote:
                self.is_footnote = False

        elif name == "s":
            self.document.write(self.accumulated.getvalue())
            # self.document.write(os.linesep)
            self.document.write(" ")

        elif name == "abstract":
            self.in_abstract = False

        elif name == "ref" and not self.in_header:
            if (
                self.config["reference_markers"] == "original"
                or not self.ref_marker_produced
            ):
                self.document.write(self.accumulated.getvalue())

        elif name == "item" and not self.in_header:
            if not self.label_out:
                self.document.write("- ")
            self.document.write(self.accumulated.getvalue())
            self.document.write(os.linesep)
            self.label_out = False
            self.in_item = False

        elif name == "list":
            self.in_list = False

        elif name == "label":
            if self.in_list:
                # the label is used to encode the "bullet" or number of an itemized list in certain TEI
                self.document.write(self.accumulated.getvalue())
                self.document.write(" ")
                self.label_out = True
            else:
                if not self.in_header:
                    # the general case, where the label can be defined inline in a formula, table or figure
                    self.document.write(" ")
                    self.document.write(self.accumulated.getvalue())
                    self.document.write(" ")

        elif name == "formula":
            if self.formula_string is not None:
                self.document.write(self.formula_string)
                self.formula_string = None
            else:
                self.document.write(self.accumulated.getvalue())
            if not self.is_inline_formula:
                self.document.write(os.linesep)

        elif name == "sourceDesc":
            self.in_sourceDesc = False

        elif name == "teiHeader":
            self.in_header = False

        elif name == "keywords":
            self.document.write(os.linesep)

        elif name == "term":
            if not self.is_first_term:
                self.document.write(", ")
            else:
                self.is_first_term = False
            self.document.write(self.accumulated.getvalue())

        elif name == "surname" or name == "forename" or name == "roleName":
            # if self.in_sourceDesc:
            #     self.document.write(self.accumulated.getvalue())
            #     self.document.write(" ")
            if self.in_references and self.reference_string is not None:
                self.reference_string += self.accumulated.getvalue() + " "
            elif self.in_sourceDesc:
                self.current_author_str.write(self.accumulated.getvalue())
                self.current_author_str.write(" ")

        elif (
            (name == "date" or name == "year")
            and self.in_references
            and self.reference_string is not None
        ):
            self.reference_string += self.accumulated.getvalue() + ". "

        # elif name == "email" and self.in_sourceDesc:
        #     self.document.write("email: ")
        #     self.document.write(self.accumulated.getvalue())
        #     self.document.write(os.linesep)

        # elif name == "persName" and self.in_sourceDesc:
        #     self.document.write(os.linesep)

        elif name == "listBibl":
            self.in_references = False

        elif (
            name == "biblStruct"
            and self.in_references
            and self.reference_string is not None
        ):
            self.reference_string = self.reference_string.replace(" , ", ", ")
            if self.config["bibliographical_section"]:
                self.document.write(self.reference_string)
                self.document.write(os.linesep)
            self.reference_string = None

        elif name == "bibl" and self.in_references:
            if self.config["bibliographical_section"]:
                self.document.write(self.accumulated.getvalue())
                self.document.write(os.linesep)
            self.reference_string = None
            self.in_bibl = False

        elif (
            name == "idno" and self.in_references and self.reference_string is not None
        ):
            if self.idno_type is not None:
                self.reference_string += " " + self.idno_type + ": "
            self.reference_string += self.accumulated.getvalue() + ". "
            self.idno_type = None

        elif name == "idno" and self.in_sourceDesc:
            if self.idno_type is not None:
                if self.idno_type == "MD5":
                    self.metadata["pdf_md5_hash"].write(self.accumulated.getvalue())
                elif self.idno_type == "DOI":
                    self.metadata["doi"].write(self.accumulated.getvalue())
            self.idno_type = None

        elif (
            name == "biblScope"
            and self.in_references
            and self.reference_string is not None
        ):
            self.reference_string += self.accumulated.getvalue() + ", "

        elif name == "table":
            if self.config["table"] == "text":
                self.document.write("\n")
                self.in_table = False

        elif name == "row":
            if self.config["table"] == "text":
                self.document.write("\n")

        elif name == "cell":
            if self.config["table"] == "text":
                self.document.write("\t" + self.accumulated.getvalue())

        if (
            name == "m:mi"
            or name == "m:mo"
            or name == "m:mn"
            or name == "m:ms"
            or name == "m:mtext"
        ):
            if self.config["formula"] == "semantics":
                if self.formula_string is None:
                    self.formula_string = self.accumulated.getvalue()
                else:
                    self.formula_string += self.accumulated.getvalue()

        if name == "m:mspace":
            if self.config["formula"] == "semantics":
                self.formula_string += " "

        self.clear()

    def characters(self, content):
        content = content.replace("\n", " ")
        # replace non-breakable space by normal space
        # content = content.replace("\xa0", " ")
        content = re.sub(r"\s", " ", content)

        content = content.replace(self.LATEXML_FAILURE_MSG, " ")
        content = re.sub("( )+", " ", content)
        self.accumulated.write(content)

    def getDocument(self):
        if self.document is None:
            return None
        return self.document.getvalue().strip()

    def identify_language(self, lines: list[str]) -> Dict[str, Union[str, float]]:
        # via fasttext model
        if self.langid_model is None:
            raise ValueError(
                "Cannot identify language because no langid model is loaded."
            )

        detector = LangDetector(self.langid_model)
        weighted_scores = detector.compute_weighted_scores(lines)
        lang, score = weighted_scores.get_best_lang()

        return {
            "lang": lang,
            "score": score,
        }

    def getMetadata(self):
        if self.metadata is None:
            return None
        lines = self.document.getvalue().strip().split("\n")
        language = self.identify_language(lines=lines)
        self.metadata["language"].write(language["lang"])
        self.metadata["language_score"].write(str(language["score"]))

        metadata_string_io = {
            key: self.metadata[key].getvalue().strip()
            for key in filter(
                lambda k: type(self.metadata[k]) is StringIO, self.metadata.keys()
            )
        }
        metadata_list = {
            key: ", ".join(filter(lambda v: v.strip(), self.metadata[key]))
            for key in filter(
                lambda k: type(self.metadata[k]) is list, self.metadata.keys()
            )
        }

        self.metadata = {**metadata_string_io, **metadata_list}

        if self.metadata["publication_year"]:
            try:
                year = dateparser.parse(self.metadata["publication_year"]).year
                self.metadata["publication_year"] = year
            except BaseException:
                pass

        return self.metadata

    def getMainLanguage(self):
        return self.language

    def clear(self):  # clear the accumulator for re-use
        if self.accumulated is not None:
            self.accumulated.close()
        self.accumulated = StringIO()


class TEIReferenceMapHandler(xml.sax.ContentHandler):
    """This simpler XML handler creates a map of bibliographical references for
    injecting alternative reference markers based on the cited reference.

    All other elements outside the bibliographical reference block are
    ignored.
    """

    # stringIO for current text read in the XML before the parsing event
    accumulated = None

    # map xml reference index to basic reference structure
    reference_map = {}

    # working variables
    in_references = False
    current_reference = {}
    current_author_str = None
    current_ref_index = None
    idno_type = None
    title_type = None
    in_bibl = False

    def __init__(self, config=None):
        xml.sax.ContentHandler.__init__(self)
        self.config = config

    def startElement(self, name, attrs):
        # reset read text in XML
        self.clear()

        if name == "TEI" or name == "tei":
            self.accumulated = StringIO()

        if name == "listBibl":
            self.in_references = True

        elif (name == "biblStruct" or name == "bibl") and self.in_references:
            self.current_reference = {}
            if attrs.getLength() != 0:
                if "xml:id" in attrs:
                    self.current_ref_index = attrs.getValue("xml:id")
            if name == "bibl":
                self.in_bibl = True

        elif name == "title" and self.in_references:
            if attrs.getLength() != 0:
                if "level" in attrs:
                    if attrs.getValue("level") == "j":
                        if "type" in attrs and attrs.getValue("type") == "abbrev":
                            self.title_type = "journal_abbrev"
                        else:
                            self.title_type = "journal"
                    elif attrs.getValue("level") == "a":
                        self.title_type = "article"
                    elif attrs.getValue("level") == "s":
                        self.title_type = "serials"
                    elif attrs.getValue("level") == "m":
                        self.title_type = "monograph"

        elif name == "idno" and self.in_references:
            if attrs.getLength() != 0:
                if "type" in attrs:
                    self.idno_type = attrs.getValue("type")

    def endElement(self, name):
        if (
            (name == "biblStruct" or name == "bibl")
            and self.in_references
            and self.current_ref_index is not None
        ):
            self.reference_map[self.current_ref_index] = self.current_reference

        elif name == "title" and self.in_references:
            if self.title_type == "article":
                self.current_reference["article_title"] = self.accumulated.getvalue()
            elif self.title_type == "journal":
                self.current_reference["journal_title"] = self.accumulated.getvalue()
            elif (
                self.title_type == "journal_abbrev"
                and "journal_title" not in self.current_reference
            ):
                self.current_reference["journal_title"] = self.accumulated.getvalue()
            elif self.title_type == "serials":
                self.current_reference["serials_title"] = self.accumulated.getvalue()
            elif self.title_type == "monograph":
                self.current_reference["monograph_title"] = self.accumulated.getvalue()

        elif name == "author" and self.in_references:
            if "authors" not in self.current_reference:
                self.current_reference["authors"] = []
            if self.in_bibl:
                self.current_reference["authors"].append(self.accumulated.getvalue())
            elif self.current_author_str is not None:
                self.current_reference["authors"].append(self.current_author_str)
                self.current_author_str = None

        elif name == "surname":
            self.current_author_str = self.accumulated.getvalue()
            # note: we skip name == "forename"

        elif (name == "date" or name == "year") and self.in_references:
            self.current_reference["date"] = self.accumulated.getvalue()

        elif name == "idno" and self.in_references:
            self.current_reference["idno_type"] = self.accumulated.getvalue()

        elif name == "bibl":
            self.in_bibl = False

    def characters(self, content):
        content = content.replace("\n", " ")
        # replace non-breakable space by normal space
        # content = content.replace("\xa0", " ")
        content = re.sub(r"\s", " ", content)

        # content = content.replace(self.LATEXML_FAILURE_MSG, " ")
        content = re.sub("( )+", " ", content)
        self.accumulated.write(content)

    def clear(self):  # clear the accumulator for re-use
        if self.accumulated is not None:
            self.accumulated.close()
        self.accumulated = StringIO()

    def getReferenceMap(self):
        return self.reference_map


def _is_not_empty_stream(string_stream):
    if string_stream is None:
        return False
    pos = string_stream.tell()
    string_stream.seek(0, os.SEEK_END)
    newpos = string_stream.tell()
    string_stream.seek(pos)
    if newpos != 0:
        return True
    else:
        return False


def _serialize_author_title(reference_struct):
    """Serialization of a reference marker based on the corresponding full bibliographical reference,
    similar to the Galactica paper - change as needed
    """
    first_author = None
    title = None
    if "authors" in reference_struct and len(reference_struct["authors"]) > 0:
        first_author = reference_struct["authors"][0]
    if "article_title" in reference_struct:
        title = reference_struct["article_title"]
    elif "monograph_title" in reference_struct:
        title = reference_struct["monograph_title"]

    if title is None:
        return None
    if first_author is None:
        return title
    else:
        return " " + first_author + " | " + title


def convert_tei_string(stringXml, config=None):
    # de we need to create a reference map to serialize the reference marker ?
    reference_map = None
    if config["reference_markers"] != "original":
        parser = make_parser()
        handler = TEIReferenceMapHandler(config=config)
        parser.setContentHandler(handler)
        try:
            parser.parse(stringXml)
            reference_map = handler.getReferenceMap()
        except Exception as e:
            print(e)

    # as we have XML mixed content, we need a real XML parser...
    parser = make_parser()
    handler = TEIContentHandler(config=config)
    handler.reference_map = reference_map
    parser.setContentHandler(handler)
    try:
        parser.parse(stringXml)
    except Exception as e:
        print(e)
        return None
    return handler.getDocument(), handler.getMainLanguage()


def create_reference_map(tei_file, config=None):
    # de we need to create a reference map to serialize the reference marker ?
    reference_map = None
    if config["reference_markers"] != "original":
        parser = make_parser()
        handler = TEIReferenceMapHandler(config=config)
        parser.setContentHandler(handler)
        try:
            parser.parse(tei_file)
            reference_map = handler.getReferenceMap()
        except Exception as e:
            print("failed reference map parsing")
            print(e)
    return reference_map


def convert_tei_file(
    tei_file: [IO, str],
    config: dict | GrobidConfig,
    reference_map={},
    langid_model=None,
) -> Tuple[str, dict]:
    """Extract plain text and metadata (title, doi, authors, ...) from TEI XML
    file object."""
    # Init handler with config
    if isinstance(config, GrobidConfig):
        config = dataclasses.asdict(config)

    handler = TEIContentHandler(config=config, langid_model=langid_model)
    handler.reference_map = reference_map

    # XML parser from file
    parser = make_parser()
    parser.setContentHandler(handler)
    parser.parse(tei_file)

    # XML parser from string
    # tei_content = tei_file.read()
    # parseString(tei_content, handler)

    # metadata = get_metadata_from_xml_string(tei_content)
    text = handler.getDocument()
    metadata = handler.getMetadata()

    return text, metadata


def get_output_filename(input_file, output_path, language: str = None):
    if output_path is None:
        if not language:
            output_file = input_file.replace(".tei.xml", ".txt")
        else:
            output_file = input_file.replace(".tei.xml", "." + language + ".txt")
    else:
        if language is None:
            output_file = os.path.join(
                output_path, ntpath.basename(input_file).replace(".tei.xml", ".txt")
            )
        else:
            output_file = os.path.join(
                output_path,
                ntpath.basename(input_file).replace(
                    ".tei.xml", "." + language + ".txt"
                ),
            )

    return output_file


def convert_batch_tei_files(path_to_tei_files, output_path=None, config=None, limit=0):
    for root, directories, filenames in os.walk(path_to_tei_files, followlinks=False):
        for filename in filenames:
            if not (filename.endswith(".xml") or filename.endswith(".zip")):
                continue
            input_file_path = os.path.join(root, filename)
            if filename.endswith(".xml"):
                map_reference = None
                if config["reference_markers"] != "original":
                    map_reference = create_reference_map(input_file_path, config=config)
                txt_content, meta = convert_tei_file(
                    input_file_path, config=config, reference_map=map_reference
                )
                if txt_content is None:
                    continue

                main_language = meta["language"]["lang"]
                if output_path is not None:
                    only_suffix_path = input_file_path.replace(
                        os.path.commonprefix([input_file_path, path_to_tei_files]), ""
                    )
                    output_path_file = os.path.join(
                        output_path, Path(only_suffix_path).parent
                    )
                    os.makedirs(output_path_file, exist_ok=True)
                else:
                    output_path_file = root
                # output_file = os.path.join(output_path_file, filename.replace(".tei.xml", ".txt"))
                output_file = get_output_filename(
                    filename, output_path_file, main_language
                )

                print("Output:", output_file)
                with open(output_file, "w") as outfile:
                    outfile.write(txt_content)
            elif filename.endswith(".zip"):
                output_zip_file_name = Path(input_file_path).name
                output_zip_file_name = output_zip_file_name.replace("tei", "txt")
                if output_zip_file_name == Path(input_file_path).name:
                    output_zip_file_name = output_zip_file_name.replace(
                        ".zip", "_txt.zip"
                    )
                input_file_dir = Path(input_file_path).parent
                if output_path is None:
                    output_path = input_file_dir
                output_zip_file = os.path.join(output_path, output_zip_file_name)

                with zipfile.ZipFile(input_file_path, "r") as archive:
                    with zipfile.ZipFile(
                        output_zip_file, "w", zipfile.ZIP_DEFLATED
                    ) as zip_output:
                        for i, info in enumerate(archive.infolist()):
                            tei_file_in_zip = info.filename
                            if not tei_file_in_zip.endswith(
                                ".tei.xml"
                            ) or tei_file_in_zip.startswith("__"):
                                continue
                            # note: we can't read multiple time a zip file from the archive, there is no seek(0)
                            # method for instance to reset the stream, so we have to open two times the zipped file
                            map_reference = None
                            with archive.open(
                                tei_file_in_zip, mode="r"
                            ) as tei_content_in_zip:
                                if the_config["reference_markers"] != "original":
                                    map_reference = create_reference_map(
                                        tei_content_in_zip, config=the_config
                                    )

                            with archive.open(
                                tei_file_in_zip, mode="r"
                            ) as tei_content_in_zip:
                                txt_content, meta = convert_tei_file(
                                    tei_content_in_zip,
                                    config=the_config,
                                    reference_map=map_reference,
                                )
                                if txt_content is None:
                                    continue

                                main_language = meta["language"]["lang"]
                                output_file = get_output_file_zip(
                                    tei_file_in_zip,
                                    input_file,
                                    output_path,
                                    main_language,
                                )
                                zip_output.writestr(output_file, txt_content)
                            if limit > 0 and i >= limit:
                                print("limit reached")
                                break


def get_output_file_zip(
    filename_in_zip, input_zip_file, output_path, main_language=None
):
    if output_path is None:
        output_path = Path(input_zip_file).parent
    # output_dir = os.path.join(output_path, Path(filename_in_zip).parent)
    output_dir = Path(filename_in_zip).parent
    # os.makedirs(output_dir, exist_ok=True)
    output_file_name = Path(filename_in_zip).name
    # output_file = os.path.join(output_dir, output_file_name.replace(".tei.xml", ".txt"))
    if main_language is None:
        output_file = get_output_filename(output_file_name, output_dir)
    else:
        output_file = get_output_filename(output_file_name, output_dir, main_language)

    return output_file


def _load_config(config_path):
    yaml_settings = dict()
    yaml_config_file = os.path.abspath(config_path)
    with open(yaml_config_file) as f:
        yaml_settings.update(yaml.load(f, Loader=yaml.FullLoader))
    return yaml_settings


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Convert TEI XML files into plain text format. Supports input as compressed Zip file."
    )
    parser.add_argument(
        "--input-file",
        type=str,
        help="path to a TEI XML file or a Zip file containing TEI XML files to convert",
    )
    parser.add_argument(
        "--input-corpus",
        type=str,
        help="path to a directory containing XML or ZIP files.",
    )
    parser.add_argument(
        "--output",
        type=str,
        help="path to an output directory where to write a zip file containing the converted text file, "
        "default is the same directory as the input file. "
        "If the output directory does not exists will be created. ",
    )
    parser.add_argument(
        "--config",
        type=Path,
        required=False,
        help="configuration file to be used",
        default="./config.yml",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        required=False,
        help="limit the number of files to be parsed",
    )

    args = parser.parse_args()
    input_file = args.input_file
    input_corpus_path = args.input_corpus
    output_path = args.output
    config_path = args.config
    limit = args.limit

    print(f"limit: {limit}")
    print("used configuration:", config_path)

    the_config = None
    if (
        config_path is not None
        and os.path.exists(config_path)
        and os.path.isfile(config_path)
    ):
        the_config = _load_config(config_path)
        print(the_config)

    # check path and call methods
    if input_file is not None:
        if not os.path.isfile(input_file):
            print("the path to the TEI XML or Zip file is not valid: ", input_file)
            exit(-1)
        else:
            if output_path is not None and not os.path.exists(output_path):
                os.makedirs(output_path, exist_ok=True)
            if input_file.endswith(".xml"):
                map_reference = None
                if the_config["reference_markers"] != "original":
                    map_reference = create_reference_map(input_file, config=the_config)
                txt_content, metadata = convert_tei_file(
                    input_file, config=the_config, reference_map=map_reference
                )
                if txt_content is not None:
                    output_file = get_output_filename(
                        input_file, output_path, metadata["languagae"]["lang"]
                    )
                    with open(output_file, "w") as outfile:
                        outfile.write(txt_content)
            elif input_file.endswith(".zip") or zipfile.is_zipfile(input_file):
                output_zip_file_name = Path(input_file).name
                output_zip_file_name = output_zip_file_name.replace("tei", "txt")
                if output_zip_file_name == Path(input_file).name:
                    output_zip_file_name = output_zip_file_name.replace(
                        ".zip", "_txt.zip"
                    )
                input_file_dir = Path(input_file).parent
                if output_path is None:
                    output_path = input_file_dir

                output_zip_file = os.path.join(output_path, output_zip_file_name)
                with zipfile.ZipFile(input_file, "r") as archive:
                    with zipfile.ZipFile(
                        output_zip_file, "w", zipfile.ZIP_DEFLATED
                    ) as zip_output:
                        for i, info in enumerate(archive.infolist()):
                            tei_file_in_zip = info.filename
                            if not tei_file_in_zip.endswith(
                                ".tei.xml"
                            ) or tei_file_in_zip.startswith("__"):
                                continue
                            # note: we can't read multiple time a zip file from the archive, there is no seek(0)
                            # method for instance to reset the stream, so we have to open two times the zipped file
                            map_reference = None
                            with archive.open(
                                tei_file_in_zip, mode="r"
                            ) as tei_content_in_zip:
                                if the_config["reference_markers"] != "original":
                                    map_reference = create_reference_map(
                                        tei_content_in_zip, config=the_config
                                    )

                            with archive.open(
                                tei_file_in_zip, mode="r"
                            ) as tei_content_in_zip:
                                txt_content, metadata = convert_tei_file(
                                    tei_content_in_zip,
                                    config=the_config,
                                    reference_map=map_reference,
                                )
                                if txt_content is None:
                                    continue
                                main_language = metadata["language"]["lang"]
                                output_file = get_output_file_zip(
                                    tei_file_in_zip,
                                    input_file,
                                    output_path,
                                    main_language,
                                )
                                zip_output.writestr(output_file, txt_content)

                            if limit > 0 and i >= limit:
                                print("Limit reached")
                                break

            exit(1)
    elif input_corpus_path is not None:
        if not os.path.isdir(input_corpus_path):
            print(
                "The path to the directory of TEI files is not valid: ",
                input_corpus_path,
            )
            exit(-1)
        else:
            if output_path is not None and not os.path.exists(output_path):
                os.makedirs(output_path, exist_ok=True)
            convert_batch_tei_files(
                input_corpus_path,
                output_path=output_path,
                config=the_config,
                limit=limit,
            )
            exit(1)
    else:
        print("The supplied arguments were not sufficient. ")
        parser.print_help()
