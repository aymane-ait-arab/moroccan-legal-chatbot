"""
Moroccan Legal Chatbot
Evaluation Results Consolidation - DEV D

Prepare a single JSON summary for the dashboard.
"""

import json
from pathlib import Path


# ==================================================
# 1. CONFIGURATION
# ==================================================

ROOT_DIR = Path(__file__).resolve().parent.parent

RESULTS_DIR = (
    ROOT_DIR / "evaluation" / "results"
)

OUTPUT_PATH = (
    RESULTS_DIR / "evaluation_summary.json"
)


# ==================================================
# 2. LOAD JSON RESULTS
# ==================================================

def load_result(filename):

    path = RESULTS_DIR / filename

    if not path.exists():

        raise FileNotFoundError(
            f"Missing result file: {path}"
        )

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


# ==================================================
# 3. MAIN
# ==================================================

def main():

    print("=" * 65)
    print("MOROCCAN LEGAL CHATBOT")
    print("EVALUATION RESULTS CONSOLIDATION")
    print("=" * 65)

    retrieval = load_result(
        "retrieval_strategy_f_reranking_top20.json"
    )

    guardrails = load_result(
        "guardrails_evaluation.json"
    )

    robustness = load_result(
        "guardrails_robustness.json"
    )

    generation = load_result(
        "generation_for_review.json"
    )

    faithfulness = load_result(
        "faithfulness_evaluation.json"
    )

    retrieval_metrics = retrieval["metrics"]

    generation_total = generation[
        "total_expected_questions"
    ]

    generation_success = generation[
        "successful_generations"
    ]

    generation_rate = (
        generation_success / generation_total
    )

    # ==================================================
    # 4. CONSOLIDATED SUMMARY
    # ==================================================

    summary = {

        "project": "Moroccan Legal Chatbot",

        "responsibility": "DEV D - Evaluation",

        "benchmark": {
            "total_questions": 40,
            "in_scope": 32,
            "out_of_scope": 8
        },

        "retrieval": {

            "strategy": (
                "Query Expansion + "
                "Weighted RRF + Reranking"
            ),

            "evaluation_questions": (
                retrieval["successfully_evaluated"]
            ),

            "law_and_language_filters": True,

            "metrics": {
                metric: values["strategy_f"]
                for metric, values
                in retrieval_metrics.items()
            },

            "comparison": retrieval_metrics,

            "parameters": retrieval[
                "retrieval_parameters"
            ],

            "rrf_parameters": retrieval[
                "rrf_parameters"
            ],

            "validation_status": (
                "Development benchmark evaluation"
            )
        },

        "guardrails": {

            "official_benchmark": {
                "metrics": guardrails["metrics"],

                "metrics_by_language": guardrails[
                    "metrics_by_language"
                ]
            },

            "robustness_test": {
                "metrics": robustness["metrics"],

                "metrics_by_language": robustness[
                    "metrics_by_language"
                ]
            },

            "validation_status": (
                "Robustness weaknesses identified"
            )
        },

        "generation": {

            "total_questions": generation_total,

            "successful_generations": generation_success,

            "failed_generations": generation[
                "failed_generations"
            ],

            "success_rate": round(
                generation_rate,
                4
            ),

            "evaluation_type": (
                "Generation using fixed retrieval results"
            )
        },

        "faithfulness": {

            "metrics": faithfulness["metrics"],

            "metrics_by_language": faithfulness[
                "metrics_by_language"
            ],

            "review_method": faithfulness[
                "review_method"
            ],

            "review_status": faithfulness[
                "review_status"
            ],

            "human_validated": faithfulness[
                "human_validated"
            ]
        },

        "limitations": [

            "Retrieval parameters were optimized on "
            "the development benchmark.",

            "Retrieval evaluation used known law and "
            "language filters.",

            "The robustness test is a targeted "
            "challenge set, not a representative "
            "sample of all user questions.",

            "Faithfulness and reference coverage "
            "are preliminary AI-assisted annotations "
            "requiring human validation.",

            "Expected citation coverage measures "
            "whether expected article numbers "
            "are mentioned, not full legal accuracy.",

            "Final integrated end-to-end validation "
            "is still required."

        ]
    }

    # ==================================================
    # 5. SAVE SUMMARY
    # ==================================================

    with open(
        OUTPUT_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            ensure_ascii=False,
            indent=4
        )

    # ==================================================
    # 6. PRINT SUMMARY
    # ==================================================

    print("\nRETRIEVAL")

    for metric, value in summary[
        "retrieval"
    ]["metrics"].items():

        print(f"{metric}: {value:.2%}")

    print("\nGUARDRAILS")

    print(
        "Official benchmark accuracy: "
        f"{guardrails['metrics']['accuracy']:.2%}"
    )

    print(
        "Robustness accuracy: "
        f"{robustness['metrics']['accuracy']:.2%}"
    )

    print("\nGENERATION")

    print(
        f"Success rate: {generation_rate:.2%}"
    )

    print("\nFAITHFULNESS")

    metrics = faithfulness["metrics"]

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

    print("\n" + "=" * 65)
    print("CONSOLIDATION COMPLETED")
    print("=" * 65)

    print("\nSummary saved at:")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()