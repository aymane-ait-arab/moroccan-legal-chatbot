import json
import hashlib
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "evaluation" / "results"

INPUT_PATH = (
    RESULTS / "end_to_end_evaluation_20261219_173947.json"
)

OUTPUT_PATH = (
    RESULTS / "evaluation_summary_final.json"
)

REVIEW_PATH = (
    RESULTS / "faithfulness_review_final.json"
)


# ==========================================================
# PRELIMINARY AI-ASSISTED REVIEW
# Applies only to the recorded evaluation run.
# ==========================================================

FAITHFULNESS_ISSUES = {
    7: "Formulation ambigue de l'exception relative a la faute grave.",

    9: "Generalisation insuffisamment justifiee des conditions de transformation du CDD en CDI.",

    11: "Interpretation supplementaire du regime de responsabilite du depositaire.",

    16: "Confusion entre capacite d'ecrire et connaissance de l'ecriture.",

    26: "Generalisation de l'exception relative aux effets des obligations envers les tiers.",

    31: "Certaines conditions et exceptions sont omises dans la conclusion.",

    32: "Inference insuffisamment justifiee concernant la preuve de la negligence."
}

COVERAGE_ISSUES = {
    8: "Omission de la possibilite de renouveler la periode d'essai une seule fois."
}


def percentage(numerator, denominator):

    if denominator == 0:
        return 0.0

    value = Decimal(numerator) * 100 / Decimal(denominator)

    return float(
        value.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )
    )


def save_json(path, data):

    with path.open("w", encoding="utf-8") as file:

        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False
        )


def main():

    print("=" * 65)
    print("FINAL EVALUATION CONSOLIDATION")
    print("=" * 65)

    with INPUT_PATH.open("r", encoding="utf-8") as file:

        evaluation = json.load(file)

    if evaluation["status"] != "completed":
        raise ValueError("Evaluation is not completed.")

    questions = [
        row for row in evaluation["details"]
        if row["type"] == "in_scope"
    ]

    if len(questions) != 32:
        raise ValueError("Expected exactly 32 in-scope questions.")

    if {row["id"] for row in questions} != set(range(1, 33)):
        raise ValueError("Unexpected question identifiers.")

    if not all(row["generation_success"] for row in questions):
        raise ValueError("Unexpected generation failure.")

    source_hash = hashlib.sha256(
        INPUT_PATH.read_bytes()
    ).hexdigest()

    annotations = []

    for question in questions:

        qid = question["id"]

        annotation = {
            "id": qid,
            "language": question["language"],
            "faithfulness": int(qid not in FAITHFULNESS_ISSUES),
            "expected_citation_coverage": 1,
            "reference_answer_coverage": int(
                qid not in COVERAGE_ISSUES
            ),
            "faithfulness_issue": FAITHFULNESS_ISSUES.get(qid),
            "coverage_issue": COVERAGE_ISSUES.get(qid),
            "human_validated": False
        }

        annotations.append(annotation)

    total = len(annotations)

    faithful = sum(
        row["faithfulness"]
        for row in annotations
    )

    cited = sum(
        row["expected_citation_coverage"]
        for row in annotations
    )

    covered = sum(
        row["reference_answer_coverage"]
        for row in annotations
    )

    faithfulness_metrics = {
        "total_questions": total,
        "faithful_answers": faithful,
        "faithfulness_percentage": percentage(faithful, total),
        "expected_citation_coverage_percentage": percentage(
            cited, total
        ),
        "reference_answer_coverage_percentage": percentage(
            covered, total
        ),
        "review_status": "preliminary_ai_assisted",
        "human_validation_required": True,
        "faithfulness_failed_ids": sorted(FAITHFULNESS_ISSUES),
        "coverage_failed_ids": sorted(COVERAGE_ISSUES)
    }

    review = {
        "source_file": INPUT_PATH.name,
        "source_sha256": source_hash,
        "review_method": "Strict response-level source grounding",
        "metrics": faithfulness_metrics,
        "annotations": annotations
    }

    summary = {
        "project": "Moroccan Legal Chatbot",
        "evaluation_type": "Integrated end-to-end evaluation",
        "backend_commit": "d938d89",
        "strategy": "Strategy F",
        "source_file": INPUT_PATH.name,
        "source_sha256": source_hash,
        "supported_languages": ["fr", "ar"],
        "benchmark_questions": 40,
        "in_scope_questions": 32,
        "out_of_scope_questions": 8,
        "retrieval_generation": evaluation["retrieval_generation"],
        "guardrails_benchmark": evaluation["guardrails_benchmark"],
        "guardrails_robustness": evaluation["new_robustness_metrics"],
        "metrics_by_language": evaluation["metrics_by_language"],
        "faithfulness": faithfulness_metrics,
        "limitations": [
            "Evaluation on development benchmark.",
            "All three supported laws searched without expected-law filtering.",
            "Small additional guardrails robustness test.",
            "Gemini and Groq fallback used.",
            "Faithfulness requires human validation.",
            "Generation success does not guarantee legal correctness."
        ]
    }

    save_json(REVIEW_PATH, review)
    save_json(OUTPUT_PATH, summary)

    print("\nRETRIEVAL AND GENERATION")

    for key, value in summary["retrieval_generation"].items():
        print(f"{key}: {value}")

    print("\nFAITHFULNESS")

    print(
        f"Faithfulness: "
        f"{faithfulness_metrics['faithfulness_percentage']}%"
    )

    print(
        f"Expected citation coverage: "
        f"{faithfulness_metrics['expected_citation_coverage_percentage']}%"
    )

    print(
        f"Reference answer coverage: "
        f"{faithfulness_metrics['reference_answer_coverage_percentage']}%"
    )

    print("\nREVIEW STATUS: HUMAN VALIDATION REQUIRED")

    print("\nFiles generated:")
    print(OUTPUT_PATH)
    print(REVIEW_PATH)

    print("\nCONSOLIDATION COMPLETED")


if __name__ == "__main__":
    main()