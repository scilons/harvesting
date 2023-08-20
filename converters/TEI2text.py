"""
    Convert the rich, unambiguous, standard, generic, extendable TEI XML format of GROBID and Pub2TEI into 
    something similar to CORD-19 degraded JSON format (let's call it a working format)

    Original version: https://github.com/howisonlab/softcite-dataset/blob/master/code/corpus/TEI2LossyJSON.py
"""

import argparse
import ntpath
import os
import zipfile

from converters.TEI2LossyJSON import convert_tei_file
from converters.lossyJSON2text import process_content


def get_output_filename(input_file, output_path):
    if output_path is None:
        output_file = tei_file.replace(".tei.xml", ".txt")
    else:
        output_file = os.path.join(output_path, ntpath.basename(input_file).replace(".tei.xml", ".txt"))
    print(output_file)

    return output_file


def convert_batch_tei_files(path_to_tei_files, output_path=None):
    for root, directories, filenames in os.walk(path_to_tei_files):
        for filename in filenames:
            if not filename.endswith(".xml"):
                continue

            input_file_path = os.path.join(path_to_tei_files, filename)
            if output_path is None:
                json_content = convert_tei_file(input_file_path)
            else:
                json_content = convert_tei_file(input_file_path)

            txt_content = process_content(json_content)
            output_file = get_output_filename(input_file_path, output_path)
            with open(output_file, 'w') as outfile:
                outfile.write(txt_content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Convert a TEI XML file into plain text format. Supports input as compressed Zip file.")
    parser.add_argument("--tei-file", type=str, help="path to a TEI XML file to convert (as XML or zip file)")
    parser.add_argument("--tei-corpus", type=str, help="path to a directory containing XML or ZIP files.")
    parser.add_argument("--output", type=str,
                        help="path to an output directory where to write the converted TEI XML file, "
                             "default is the same directory as the input file")

    args = parser.parse_args()
    tei_file = args.tei_file
    tei_corpus_path = args.tei_corpus
    output_path = args.output

    # check path and call methods
    if tei_file is not None:
        if not os.path.isfile(tei_file):
            print("the path to the TEI XML file is not valid: ", tei_file)
            exit(-1)
        else:
            if tei_file.endswith("xml"):
                json_content = convert_tei_file(tei_file)
                txt_content = process_content(json_content)
                output_file = get_output_filename(tei_file, output_path)
                with open(output_file, 'w') as outfile:
                    outfile.write(txt_content)
            elif tei_file.endswith("zip") or zipfile.is_zipfile(tei_file):
                with zipfile.ZipFile(tei_file, 'w') as archive:
                    for info in archive.infolist():
                        filename = info.filename
                        if not filename.endswith("*.tei.xml"):
                            continue
                        with archive.open(filename, mode="r") as tei_file_in_zip:
                            json_content = convert_tei_file(tei_file_in_zip)
                            txt_content = process_content(json_content)
                            output_file = get_output_filename(tei_file, output_path)
                            with open(output_file, 'w') as outfile:
                                outfile.write(txt_content)

            exit(1)
    elif tei_corpus_path is not None:
        if not os.path.isdir(tei_corpus_path):
            print("the path to the directory of TEI files is not valid: ", tei_corpus_path)
            exit(-1)
        else:
            convert_batch_tei_files(tei_corpus_path, output_path=output_path)
            exit(1)
    else:
        print("The supplied arguments were not sufficient. ")
        parser.print_help()
