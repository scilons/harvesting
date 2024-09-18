from dataclasses import dataclass
from typing import cast

from ftlangdetect import detect


@dataclass
class WeightedScores:
    data: dict[str, float]

    def get_best_lang(self) -> tuple[str, float]:
        """Returns the most likely language (str) and its confidence score (float) in tuple

        Returns
        -------
        tuple[str, float]
            
        """
        return sorted(self.data.items(), key=lambda item: item[1])[-1]


@dataclass
class LangDetector:
    def compute_weighted_scores(self, lines: list[str]) -> WeightedScores:
        """Compute weighted language detection scores aggregated from line-by-line results.
        Reference: https://aclanthology.org/2022.lrec-1.463/

        Parameters
        ----------
        lines : list[str]
            Lines from a document to be identified

        Returns
        -------
        WeightedScores
            
        """
        per_lang_and_results: dict[str, list] = {}
        seen_langs = []
        doc_size = 0

        for line in lines:
            ft_output = detect(text=line, low_memory=True)
            ft_output["size"] = len(line)
            lang = cast(str, ft_output["lang"])
            if ft_output["lang"] not in per_lang_and_results.keys():
                per_lang_and_results[lang] = []
            per_lang_and_results[lang].append(ft_output)
            doc_size += ft_output["size"]
            seen_langs.append(lang)

        langs_set = set(seen_langs)
        weighted_scores_for_langs = {}
        for lang in langs_set:
            weighted_scores_for_langs[lang] = (
                sum(
                    [
                        result["score"] * result["size"]
                        for result in per_lang_and_results[lang]
                    ]
                )
                / doc_size
            )
        return WeightedScores(data=weighted_scores_for_langs)
