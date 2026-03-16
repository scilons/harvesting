from dataclasses import dataclass

from fasttext import FastText


@dataclass
class WeightedScores:
    data: dict[str, float]

    def get_best_lang(self) -> tuple[str, float]:
        """Returns the most likely language (str) and its confidence score (float) in tuple

        Returns:
        -------
        tuple[str, float]

        """
        return sorted(self.data.items(), key=lambda item: item[1])[-1]


@dataclass
class LangDetector:
    langid_model: FastText

    def compute_weighted_scores(self, lines: list[str]) -> WeightedScores:
        """Compute weighted language detection scores aggregated from line-by-line results.
        Reference: https://aclanthology.org/2022.lrec-1.463/
        Parameters
        ----------
        lines : list[str]
            Lines from a document to be identified

        Returns:
        -------
        WeightedScores

        """
        per_lang_and_results: dict[str, list] = {}
        seen_langs = []
        doc_size = 0

        for line in lines:
            labels, scores = self.langid_model.predict(text=line)
            output = {
                "lang": labels[0].replace("__label__", ""),
                "score": min(float(scores[0]), 1.0),
                "size": len(line),
            }
            if output["lang"] not in per_lang_and_results.keys():
                per_lang_and_results[output["lang"]] = []
            per_lang_and_results[output["lang"]].append(output)
            doc_size += output["size"]
            seen_langs.append(output["lang"])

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
                if doc_size > 0
                else 0.0
            )
        return WeightedScores(data=weighted_scores_for_langs)
