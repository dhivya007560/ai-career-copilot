"""Evaluation metrics for NLP skill extraction and job recommendation ranking."""

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Set

from ml.skill_extractor import extract_skill_names

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SKILL_EVAL_PATH = PROJECT_ROOT / "datasets" / "skill_eval.json"


def compute_precision_recall_f1(
    predicted: Set[str], expected: Set[str]
) -> Dict[str, float]:
    """Compute precision, recall, and F1 score between two sets."""
    if not predicted and not expected:
        return {"precision": 1.0, "recall": 1.0, "f1": 1.0}
    if not predicted or not expected:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    true_positives = len(predicted & expected)
    precision = true_positives / len(predicted)
    recall = true_positives / len(expected)
    f1 = (
        (2 * precision * recall) / (precision + recall)
        if (precision + recall) > 0
        else 0.0
    )
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def evaluate_skill_extraction(eval_path: str | None = None) -> Dict[str, Any]:
    """Evaluate NLP skill extractor against labeled ground-truth benchmark samples."""
    path = Path(eval_path) if eval_path else SKILL_EVAL_PATH
    with path.open("r", encoding="utf-8") as f:
        samples: List[Dict[str, Any]] = json.load(f)

    total_tp = 0
    total_pred = 0
    total_exp = 0
    macro_precisions: List[float] = []
    macro_recalls: List[float] = []
    macro_f1s: List[float] = []
    per_sample: List[Dict[str, Any]] = []

    for sample in samples:
        predicted = extract_skill_names(sample["text"])
        expected = set(sample["expected_skills"])
        metrics = compute_precision_recall_f1(predicted, expected)

        total_tp += len(predicted & expected)
        total_pred += len(predicted)
        total_exp += len(expected)

        macro_precisions.append(metrics["precision"])
        macro_recalls.append(metrics["recall"])
        macro_f1s.append(metrics["f1"])

        per_sample.append(
            {
                "id": sample["id"],
                "predicted": sorted(predicted),
                "expected": sorted(expected),
                "false_positives": sorted(predicted - expected),
                "false_negatives": sorted(expected - predicted),
                **metrics,
            }
        )

    micro_precision = total_tp / total_pred if total_pred else 0.0
    micro_recall = total_tp / total_exp if total_exp else 0.0
    micro_f1 = (
        (2 * micro_precision * micro_recall) / (micro_precision + micro_recall)
        if (micro_precision + micro_recall) > 0
        else 0.0
    )

    n = len(samples) or 1
    return {
        "num_samples": len(samples),
        "micro_precision": round(micro_precision, 4),
        "micro_recall": round(micro_recall, 4),
        "micro_f1": round(micro_f1, 4),
        "macro_precision": round(sum(macro_precisions) / n, 4),
        "macro_recall": round(sum(macro_recalls) / n, 4),
        "macro_f1": round(sum(macro_f1s) / n, 4),
        "per_sample": per_sample,
    }


def precision_at_k(recommended_items: Sequence[Any], relevant_items: Set[Any], k: int = 5) -> float:
    """Compute Precision@K for ranked job recommendations."""
    if k <= 0:
        return 0.0
    top_k = list(recommended_items[:k])
    if not top_k:
        return 0.0
    hits = sum(1 for item in top_k if item in relevant_items)
    return round(hits / k, 4)


def recall_at_k(recommended_items: Sequence[Any], relevant_items: Set[Any], k: int = 5) -> float:
    """Compute Recall@K for ranked job recommendations."""
    if not relevant_items or k <= 0:
        return 0.0
    top_k = list(recommended_items[:k])
    hits = sum(1 for item in top_k if item in relevant_items)
    return round(hits / len(relevant_items), 4)


def evaluate_recommendations(
    test_cases: Iterable[Dict[str, Any]], k: int = 5
) -> Dict[str, Any]:
    """Compute mean Precision@K and Recall@K across recommendation benchmark queries."""
    precisions: List[float] = []
    recalls: List[float] = []
    details: List[Dict[str, Any]] = []

    for case in test_cases:
        recommended = case["recommended"]
        relevant = set(case["relevant"])
        p_k = precision_at_k(recommended, relevant, k=k)
        r_k = recall_at_k(recommended, relevant, k=k)
        precisions.append(p_k)
        recalls.append(r_k)
        details.append(
            {
                "query_id": case.get("id", ""),
                f"precision@{k}": p_k,
                f"recall@{k}": r_k,
            }
        )

    n = len(precisions) or 1
    return {
        "num_queries": len(precisions),
        "k": k,
        f"mean_precision@{k}": round(sum(precisions) / n, 4),
        f"mean_recall@{k}": round(sum(recalls) / n, 4),
        "details": details,
    }
