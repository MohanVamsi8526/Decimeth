
import math


class ResearchEvaluator:

    @staticmethod
    def evaluate(predicted_files, reference_files):

        ranked = list(dict.fromkeys(
            predicted_files
        ))

        predicted = set(ranked)
        reference = set(reference_files)

        tp = len(predicted & reference)
        fp = len(predicted - reference)
        fn = len(reference - predicted)

        precision = (
            tp / len(predicted)
            if predicted else 0.0
        )

        recall = (
            tp / len(reference)
            if reference else 0.0
        )

        f1 = (
            2 * precision * recall /
            (precision + recall)
            if precision + recall else 0.0
        )

        reciprocal_rank = 0.0
        average_precision = 0.0
        hits = 0

        for rank, path in enumerate(
            ranked, start=1
        ):

            if path in reference:

                hits += 1

                average_precision += hits / rank

                if reciprocal_rank == 0:

                    reciprocal_rank = 1 / rank

        average_precision = (
            average_precision / len(reference)
            if reference else 0.0
        )

        dcg = sum(
            1 / math.log2(rank + 1)
            for rank, path in enumerate(
                ranked, start=1
            )
            if path in reference
        )

        ideal_hits = min(
            len(reference),
            len(ranked)
        )

        idcg = sum(
            1 / math.log2(rank + 1)
            for rank in range(
                1, ideal_hits + 1
            )
        )

        ndcg = dcg / idcg if idcg else 0.0

        return {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "reciprocal_rank": round(
                reciprocal_rank, 4
            ),
            "average_precision": round(
                average_precision, 4
            ),
            "ndcg": round(ndcg, 4),
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "correct_predictions": sorted(
                predicted & reference
            ),
            "incorrect_predictions": sorted(
                predicted - reference
            ),
            "missed_files": sorted(
                reference - predicted
            )
        }

    @staticmethod
    def recall_at_k(
        predicted_files,
        reference_files,
        k=5
    ):

        reference = set(reference_files)

        ranked = list(dict.fromkeys(
            predicted_files
        ))

        predicted = set(ranked[:k])

        return round(
            len(predicted & reference)
            / len(reference),
            4
        ) if reference else 0.0
