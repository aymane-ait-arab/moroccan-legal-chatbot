"""
Moroccan Legal Chatbot
Faithfulness Evaluation - DEV D

Records the preliminary AI-assisted qualitative
review of the 32 generated answers.
"""

import json
import re
from pathlib import Path


# ==================================================
# 1. CONFIGURATION
# ==================================================

ROOT_DIR = Path(__file__).resolve().parent.parent

INPUT_PATH = (
    ROOT_DIR
    / "evaluation"
    / "results"
    / "generation_for_review.json"
)

OUTPUT_PATH = (
    ROOT_DIR
    / "evaluation"
    / "results"
    / "faithfulness_evaluation.json"
)


# ==================================================
# 2. REVIEW ANNOTATIONS
# ==================================================

FAITHFULNESS_ISSUES = {

    16: (
        "The answer changes the condition of being "
        "able to write into knowing how to write."
    ),

    19: (
        "The answer implies that marriage is "
        "necessarily preceded by engagement, "
        "which is not established by the sources."
    ),

    23: (
        "The answer introduces a classification "
        "of obligations by legal origin that is "
        "not explicitly established by the sources."
    ),

    26: (
        "The exception concerning third parties "
        "is formulated too broadly compared "
        "with the provided French source."
    )

}


REFERENCE_COVERAGE_ISSUES = {

    8: (
        "The answer gives the correct three-month "
        "probation period but omits the possibility "
        "of renewal once."
    )

}


# ==================================================
# 3. EXPECTED CITATION COVERAGE
# ==================================================

def normalize_article_number(article):

    match = re.search(r"\d+", str(article))

    return match.group(0) if match else None


def extract_cited_articles(answer):

    pattern = (
        r"(?:\bArt(?:icle)?\.?\s*|"
        r"مادة\s*|فصل\s*)"
        r"(\d+)"
    )

    return set(
        re.findall(
            pattern,
            answer,
            flags=re.IGNORECASE
        )
    )


def evaluate_expected_citations(
    answer,
    expected_articles
):

    expected = {
        normalize_article_number(article)
        for article in expected_articles
    }

    expected.discard(None)

    cited = extract_cited_articles(answer)

    return bool(expected) and expected.issubset(cited)


# ==================================================
# 4. CALCULATE METRICS
# ==================================================

def calculate_metrics(results):

    total = len(results)

    if total == 0:
        raise ValueError("No reviewed answers.")

    faithful = sum(
        r["faithfulness"] for r in results
    )

    citations = sum(
        r["expected_citation_coverage"]
        for r in results
    )

    coverage = sum(
        r["reference_answer_coverage"]
        for r in results
    )

    return {
        "total_questions": total,

        "faithful_answers": faithful,

        "strict_response_level_faithfulness": round(
            faithful / total,
            4
        ),

        "expected_citations_found": citations,

        "expected_citation_coverage": round(
            citations / total,
            4
        ),

        "complete_reference_answers": coverage,

        "reference_answer_coverage": round(
            coverage / total,
            4
        )
    }


# ==================================================
# 5. MAIN
# ==================================================

def main():

    print("=" * 65)
    print("MOROCCAN LEGAL CHATBOT")
    print("FAITHFULNESS EVALUATION")
    print("=" * 65)

    with open(
        INPUT_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        generation_data = json.load(file)

    details = generation_data["details"]

    if len(details) != 32:
        raise ValueError("Expected 32 generated answers.")

    expected_ids = set(range(1, 33))

    if {item["id"] for item in details} != expected_ids:
        raise ValueError("Unexpected question IDs.")

    results = []

    for item in details:

        if item["status"] != "success":

            raise ValueError(
                f"Generation failed for ID {item['id']}"
            )

        question_id = item["id"]

        faithfulness = int(
            question_id not in FAITHFULNESS_ISSUES
        )

        reference_coverage = int(
            question_id not in REFERENCE_COVERAGE_ISSUES
        )

        citation_coverage = int(
            evaluate_expected_citations(
                item["generated_answer"],
                item["expected_articles"]
            )
        )

        notes = []

        if question_id in FAITHFULNESS_ISSUES:

            notes.append(
                FAITHFULNESS_ISSUES[question_id]
            )

        if question_id in REFERENCE_COVERAGE_ISSUES:

            notes.append(
                REFERENCE_COVERAGE_ISSUES[question_id]
            )

        if question_id == 25:

            notes.append(
                "The answer includes additional legal "
                "information that is not essential "
                "to the original question."
            )

        if not citation_coverage:

            notes.append(
                "Expected article citation not found "
                "by the citation checker."
            )

        if not notes:

            notes.append(
                "No issue identified in the "
                "preliminary review."
            )

        result = {
            **item,

            "faithfulness": faithfulness,

            "expected_citation_coverage": (
                citation_coverage
            ),

            "reference_answer_coverage": (
                reference_coverage
            ),

            "review_notes": notes,

            "review_method": (
                "AI-assisted qualitative review"
            ),

            "human_validated": False
        }

        results.append(result)

        print(
            f"Q{question_id:02d} | "
            f"Faithfulness={faithfulness} | "
            f"Citation={citation_coverage} | "
            f"Coverage={reference_coverage}"
        )

    # Global metrics

    metrics = calculate_metrics(results)

    # Metrics by language

    language_metrics = {}

    for langue in ("fr", "ar"):

        subset = [
            result
            for result in results
            if result["langue"] == langue
        ]

        language_metrics[langue] = (
            calculate_metrics(subset)
        )

    print("\n" + "=" * 65)
    print("FINAL METRICS - PRELIMINARY REVIEW")
    print("=" * 65)

    print(
        "Faithfulness: "
        f"{metrics['strict_response_level_faithfulness']:.2%}"
    )

    print(
        "Expected citation coverage: "
        f"{metrics['expected_citation_coverage']:.2%}"
    )

    print(
        "Reference answer coverage: "
        f"{metrics['reference_answer_coverage']:.2%}"
    )

    print("\nMETRICS BY LANGUAGE:")

    print(
        json.dumps(
            language_metrics,
            indent=4,
            ensure_ascii=False
        )
    )

    # Save results

    output = {
        "evaluation": "Faithfulness Evaluation",

        "strategy": "F - Weighted RRF + Reranking",

        "review_method": (
            "Preliminary AI-assisted qualitative review"
        ),

        "review_status": "pending_human_validation",

        "human_validated": False,

        "scoring": {
            "faithfulness": (
                "Binary response-level assessment"
            ),

            "expected_citation_coverage": (
                "Expected article numbers mentioned"
            ),

            "reference_answer_coverage": (
                "Binary coverage of reference answer"
            )
        },

        "metrics": metrics,

        "metrics_by_language": language_metrics,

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
            indent=4,
            ensure_ascii=False
        )

    print("\nResults saved at:")
    print(OUTPUT_PATH)

    print("\nPRELIMINARY REVIEW RECORDED.")
    print("HUMAN VALIDATION REQUIRED.")


if __name__ == "__main__":
    main()