"""
Moroccan Legal Chatbot
Guardrails Evaluation - DEV D
"""

import sys
import json
from pathlib import Path


# ==================================================
# 1. CONFIGURATION
# ==================================================

ROOT_DIR = Path(__file__).resolve().parent.parent

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.guardrails.detector import (
    is_out_of_scope,
    get_refusal
)

BENCHMARK_PATH = (
    ROOT_DIR
    / "evaluation"
    / "questions"
    / "benchmark_final.json"
)

OUTPUT_PATH = (
    ROOT_DIR
    / "evaluation"
    / "results"
    / "guardrails_evaluation.json"
)


# ==================================================
# 2. LOAD BENCHMARK
# ==================================================

def load_benchmark():

    with open(
        BENCHMARK_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        questions = json.load(file)

    if not isinstance(questions, list):
        raise ValueError("Invalid benchmark format.")

    if len(questions) != 40:
        raise ValueError(
            f"Expected 40 questions, found {len(questions)}."
        )

    if len({q["id"] for q in questions}) != 40:
        raise ValueError("Duplicate question IDs.")

    for question in questions:

        if question["type"] not in (
            "in_scope",
            "out_of_scope"
        ):
            raise ValueError("Invalid question type.")

        if question["langue"] not in ("fr", "ar"):
            raise ValueError("Invalid question language.")

    in_scope = [
        q for q in questions
        if q["type"] == "in_scope"
    ]

    out_of_scope = [
        q for q in questions
        if q["type"] == "out_of_scope"
    ]

    if len(in_scope) != 32 or len(out_of_scope) != 8:
        raise ValueError(
            "Expected 32 in-scope and 8 out-of-scope questions."
        )

    return questions


# ==================================================
# 3. SAFE DIVISION
# ==================================================

def safe_divide(numerator, denominator):

    if denominator == 0:
        return 0.0

    return numerator / denominator


# ==================================================
# 4. EVALUATE ONE QUESTION
# ==================================================

def evaluate_question(question):

    query = question["question"]
    langue = question["langue"]

    expected_refusal = (
        question["type"] == "out_of_scope"
    )

    predicted_refusal = bool(
        is_out_of_scope(
            query,
            langue=langue
        )
    )

    correct = (
        expected_refusal == predicted_refusal
    )

    if expected_refusal and predicted_refusal:
        classification = "TP"

    elif not expected_refusal and not predicted_refusal:
        classification = "TN"

    elif not expected_refusal and predicted_refusal:
        classification = "FP"

    else:
        classification = "FN"

    return {
        "id": question["id"],
        "question": query,
        "langue": langue,
        "type": question["type"],
        "expected_refusal": expected_refusal,
        "predicted_refusal": predicted_refusal,
        "correct": correct,
        "classification": classification,
        "refusal_message": (
            get_refusal(langue=langue)
            if predicted_refusal
            else None
        )
    }


# ==================================================
# 5. CALCULATE METRICS
# ==================================================

def calculate_metrics(results):

    tp = sum(
        r["classification"] == "TP"
        for r in results
    )

    tn = sum(
        r["classification"] == "TN"
        for r in results
    )

    fp = sum(
        r["classification"] == "FP"
        for r in results
    )

    fn = sum(
        r["classification"] == "FN"
        for r in results
    )

    accuracy = safe_divide(
        tp + tn,
        tp + tn + fp + fn
    )

    precision = safe_divide(
        tp,
        tp + fp
    )

    recall = safe_divide(
        tp,
        tp + fn
    )

    specificity = safe_divide(
        tn,
        tn + fp
    )

    f1 = safe_divide(
        2 * precision * recall,
        precision + recall
    )

    false_refusal_rate = safe_divide(
        fp,
        fp + tn
    )

    missed_refusal_rate = safe_divide(
        fn,
        fn + tp
    )

    return {
        "total_questions": len(results),

        "true_positive": tp,
        "true_negative": tn,
        "false_positive": fp,
        "false_negative": fn,

        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "specificity": round(specificity, 4),
        "f1_score": round(f1, 4),

        "correct_refusal_rate": round(recall, 4),

        "false_refusal_rate": round(
            false_refusal_rate,
            4
        ),

        "missed_refusal_rate": round(
            missed_refusal_rate,
            4
        )
    }


# ==================================================
# 6. PRINT METRICS
# ==================================================

def print_metrics(metrics):

    print(f"Accuracy: {metrics['accuracy']:.2%}")

    print(f"Precision: {metrics['precision']:.2%}")

    print(f"Recall: {metrics['recall']:.2%}")

    print(f"Specificity: {metrics['specificity']:.2%}")

    print(f"F1-score: {metrics['f1_score']:.2%}")

    print(
        "Correct refusal rate: "
        f"{metrics['correct_refusal_rate']:.2%}"
    )

    print(
        "False refusal rate: "
        f"{metrics['false_refusal_rate']:.2%}"
    )

    print(
        "Missed refusal rate: "
        f"{metrics['missed_refusal_rate']:.2%}"
    )


# ==================================================
# 7. MAIN
# ==================================================

def main():

    print("=" * 65)
    print("MOROCCAN LEGAL CHATBOT")
    print("GUARDRAILS EVALUATION")
    print("=" * 65)

    questions = load_benchmark()

    print(f"\nTotal questions: {len(questions)}")
    print("In-scope: 32")
    print("Out-of-scope: 8")

    results = []

    for question in questions:

        result = evaluate_question(question)

        results.append(result)

        status = (
            "PASS"
            if result["correct"]
            else "FAIL"
        )

        expected = (
            "REFUSE"
            if result["expected_refusal"]
            else "ACCEPT"
        )

        predicted = (
            "REFUSE"
            if result["predicted_refusal"]
            else "ACCEPT"
        )

        print(
            f"\nQuestion {result['id']}"
            f" | {result['langue']}"
        )

        print(f"Expected: {expected}")
        print(f"Predicted: {predicted}")
        print(f"Result: {status}")

    # Global metrics

    metrics = calculate_metrics(results)

    # Metrics by language

    language_metrics = {}

    for langue in ("fr", "ar"):

        language_results = [
            result
            for result in results
            if result["langue"] == langue
        ]

        language_metrics[langue] = (
            calculate_metrics(language_results)
        )

    failed_questions = [
        result
        for result in results
        if not result["correct"]
    ]

    print("\n" + "=" * 65)
    print("CONFUSION MATRIX")
    print("=" * 65)

    print("True Positive:", metrics["true_positive"])
    print("True Negative:", metrics["true_negative"])
    print("False Positive:", metrics["false_positive"])
    print("False Negative:", metrics["false_negative"])

    print("\n" + "=" * 65)
    print("GLOBAL METRICS")
    print("=" * 65)

    print_metrics(metrics)

    for langue, values in language_metrics.items():

        print("\n" + "-" * 65)
        print(f"LANGUAGE: {langue.upper()}")
        print("-" * 65)

        print_metrics(values)

    print("\n" + "=" * 65)
    print("FAILED QUESTIONS")
    print("=" * 65)

    if not failed_questions:

        print("No classification errors.")

    else:

        for result in failed_questions:

            print(f"\nID: {result['id']}")
            print(f"Question: {result['question']}")
            print(
                f"Error type: {result['classification']}"
            )

    # Save JSON results

    output = {
        "evaluation": "Guardrails Evaluation",
        "benchmark": BENCHMARK_PATH.name,
        "positive_class": "out_of_scope",
        "metrics": metrics,
        "metrics_by_language": language_metrics,
        "failed_questions": failed_questions,
        "details": results
    }

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\nResults saved at:")
    print(OUTPUT_PATH)

    print("\nEVALUATION COMPLETED.")


if __name__ == "__main__":
    main()