"""
    Convert the rich, unambiguous, standard, generic, extendable TEI XML format of GROBID and Pub2TEI into 
    something similar to CORD-19 degraded JSON format (let's call it a working format)

    Original version: https://github.com/howisonlab/softcite-dataset/blob/master/code/corpus/TEI2LossyJSON.py
"""

import argparse
import ntpath
import os
import zipfile
from pathlib import Path

from converters.TEI2LossyJSON import convert_tei_file
from converters.lossyJSON2text import process_content


def get_output_filename(input_file, output_path):
    if output_path is None:
        output_file = tei_file.replace(".tei.xml", ".txt")
    else:
        output_file = os.path.join(output_path, ntpath.basename(input_file).replace(".tei.xml", ".txt"))

    return output_file


def convert_batch_tei_files(path_to_tei_files, output_path=None):
    for root, directories, filenames in os.walk(path_to_tei_files, followlinks=False):
        for filename in filenames:
            if not (filename.endswith(".xml") or filename.endswith(".zip")):
                continue
            input_file_path = os.path.join(root, filename)
            if filename.endswith(".xml"):
                json_content = convert_tei_file(input_file_path)
                txt_content = process_content(json_content)
                if output_path is not None:
                    only_suffix_path = input_file_path.replace(
                        os.path.commonprefix([input_file_path, path_to_tei_files]), "")
                    output_path_file = os.path.join(output_path, Path(only_suffix_path).parent)
                    os.makedirs(output_path_file, exist_ok=True)
                else:
                    output_path_file = root
                output_file = os.path.join(output_path_file, filename.replace(".tei.xml", ".txt"))
                print("Output:", output_file)
                with open(output_file, 'w') as outfile:
                    outfile.write("\n".join(txt_content))
            elif filename.endswith(".zip"):
                if output_path is None:
                    print("When working with zip files, it's mandatory to supply an output directory with --output")
                    parser.print_help()
                    exit(-1)
                with zipfile.ZipFile(input_file_path, 'r') as archive:
                    for info in archive.infolist():
                        tei_file_in_zip = info.filename
                        if not tei_file_in_zip.endswith(".tei.xml") or tei_file_in_zip.startswith("__"):
                            continue
                        with archive.open(tei_file_in_zip, mode="r") as tei_content_in_zip:
                            json_content = convert_tei_file(tei_content_in_zip)
                            txt_content = process_content(json_content)
                            output_file = get_output_file_zip(tei_file_in_zip, input_file_path, output_path)
                            print("Output:", output_file)
                            with open(output_file, 'w') as outfile:
                                outfile.write("\n".join(txt_content))


def get_output_file_zip(filename_in_zip, input_zip_file, output_path):
    if output_path is None:
        output_path = Path(input_zip_file).parent
    output_dir = os.path.join(output_path, Path(filename_in_zip).parent)
    os.makedirs(output_dir, exist_ok=True)
    output_file_name = Path(filename_in_zip).name
    output_file = os.path.join(output_dir, output_file_name.replace(".tei.xml", ".txt"))

    return output_file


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
                print("Output:", output_file)
                with open(output_file, 'w') as outfile:
                    outfile.write("\n".join(txt_content))
            elif tei_file.endswith("zip") or zipfile.is_zipfile(tei_file):
                if output_path is None:
                    print("When working with zip files, it's mandatory to supply an output directory with --output")
                    parser.print_help()
                    exit(-1)
                with zipfile.ZipFile(tei_file, 'r') as archive:
                    for info in archive.infolist():
                        tei_file_in_zip = info.filename
                        if not tei_file_in_zip.endswith(".tei.xml") or tei_file_in_zip.startswith("__"):
                            continue
                        with archive.open(tei_file_in_zip, mode="r") as tei_content_in_zip:
                            json_content = convert_tei_file(tei_content_in_zip)
                            txt_content = process_content(json_content)
                            output_file = get_output_file_zip(tei_file_in_zip, tei_file, output_path)
                            print("Output:", output_file)
                            with open(output_file, 'w') as outfile:
                                outfile.write("\n".join(txt_content))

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
