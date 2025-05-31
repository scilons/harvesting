import os
import json

from resources import DATA_PATH


def compute_token_stats(directory):
    total_tokens = 0
    file_count = 0

    for filename in os.listdir(directory):
        if filename.endswith('.json'):
            file_path = os.path.join(directory, filename)
            with open(file_path, 'r') as file:
                data = json.load(file)
                tokens = data['summary']['total']
                total_tokens += tokens
                file_count += 1

    if file_count == 0:
        print("No JSON files found in the directory.")
        return

    average_tokens = total_tokens / file_count
    print(f"Total number of tokens: {total_tokens}")
    print(f"Average number of tokens per file: {average_tokens:.2f}")

# Specify the directory containing the JSON files
directory = os.path.join(DATA_PATH, 'token_stats', 'summary', 'token_count')
compute_token_stats(directory)

