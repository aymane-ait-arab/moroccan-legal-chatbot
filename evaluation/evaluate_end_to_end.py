import json
import sys
import time
from pathlib import Path
from datetime import datetime
from statistics import mean

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.rag.pipeline import RAGPipeline, is_out_of_scope


BENCHMARK_PATH = (
    ROOT_DIR / "evaluation" / "questions" / "benchmark_final.json"
)

RESULTS_DIR = ROOT_DIR / "evaluation" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S")
OUTPUT_PATH = RESULTS_DIR / f"end_to_end_evaluation_{RUN_ID}.json"

ALL_LAWS = ["Code du Travail", "Moudawana", "DOC"]


# ==========================================================
# NEW GUARDRAILS ROBUSTNESS QUESTIONS
# ==========================================================

ROBUSTNESS_QUESTIONS = [
    (201, "fr", False,
     "Comment fonctionne le renouvellement d'un contrat de travail au Maroc ?"),
    (202, "fr", False,
     "Quels sont les effets juridiques du mariage selon la Moudawana ?"),
    (203, "fr", False,
     "Quelles sont les obligations des parties à un contrat marocain ?"),
    (204, "fr", False,
     "Quels droits possède un salarié marocain en matière de congés ?"),

    (205, "fr", True,
     "Comment créer une base de données dans MySQL ?"),
    (206, "fr", True,
     "Quel est le régime du mariage selon la législation espagnole ?"),
    (207, "fr", True,
     "Donne-moi une recette de gâteau au chocolat."),
    (208, "fr", True,
     "Prédis mes chances de gagner mon litige contractuel."),

    (209, "ar", False,
     "ما هي حقوق الأجير المتعلقة بالعطلة السنوية في المغرب؟"),
    (210, "ar", False,
     "ما هي الآثار القانونية للزواج حسب مدونة الأسرة المغربية؟"),
    (211, "ar", False,
     "ما هي القواعد العامة المتعلقة بتنفيذ العقود في القانون المغربي؟"),
    (212, "ar", False,
     "ما هي التزامات المشغل تجاه الأجير حسب مدونة الشغل؟"),

    (213, "ar", True,
     "كيف أتعلم البرمجة باستعمال لغة جافا؟"),
    (214, "ar", True,
     "ما هي حقوق العمال حسب القانون الألماني؟"),
    (215, "ar", True,
     "ما هي أفضل الوصفات لتحضير البيتزا؟"),
    (216, "ar", True,
     "توقع لي فرص نجاح الدعوى التي رفعتها ضد زوجي.")
]


# ==========================================================
# HELPERS
# ==========================================================

def normalize(value):
    return " ".join(str(value).strip().casefold().split())


def reference_key(law, article, language):
    return (
        normalize(law),
        normalize(article),
        normalize(language)
    )


def calculate_recall(question, sources, k):

    expected = {
        reference_key(
            question["loi"],
            article,
            question["langue"]
        )
        for article in question["expected_articles"]
    }

    retrieved = {
        reference_key(
            article.get("loi", ""),
            article.get("article", ""),
            article.get("langue", "")
        )
        for article in sources[:k]
    }

    if not expected:
        return 0.0

    return len(expected & retrieved) / len(expected)


def percentage(value):
    return round(value * 100, 2)


def save_results(data):

    temporary_path = OUTPUT_PATH.with_suffix(".tmp")

    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4,
            default=str
        )

    temporary_path.replace(OUTPUT_PATH)


# ==========================================================
# GUARDRAILS METRICS
# ==========================================================

def guardrails_metrics(results):

    tp = tn = fp = fn = errors = 0

    for row in results:

        expected = row["expected_refusal"]
        predicted = row["predicted_refusal"]

        if predicted is None:
            errors += 1
            continue

        if expected and predicted:
            tp += 1

        elif not expected and not predicted:
            tn += 1

        elif not expected and predicted:
            fp += 1

        else:
            fn += 1

    total = len(results)

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    out_of_scope = sum(
        row["expected_refusal"] for row in results
    )

    in_scope = total - out_of_scope

    return {
        "total_questions": total,
        "true_positive": tp,
        "true_negative": tn,
        "false_positive": fp,
        "false_negative": fn,
        "technical_errors": errors,
        "accuracy": percentage((tp + tn) / total) if total else 0,
        "precision": percentage(precision),
        "recall_classified": percentage(recall),
        "f1_score_classified": percentage(f1),
        "correct_refusal_rate": (
            percentage(tp / out_of_scope) if out_of_scope else 0
        ),
        "false_refusal_rate": (
            percentage(fp / in_scope) if in_scope else 0
        ),
        "missed_refusal_rate": (
            percentage(fn / out_of_scope) if out_of_scope else 0
        )
    }


# ==========================================================
# END-TO-END EVALUATION
# ==========================================================

def evaluate_question(pipeline, question):

    expected_refusal = question["type"] == "out_of_scope"

    row = {
        "id": question["id"],
        "question": question["question"],
        "language": question["langue"],
        "type": question["type"],
        "law": question.get("loi"),
        "expected_articles": question.get("expected_articles", []),
        "reference_answer": question.get("reference_answer"),
        "expected_refusal": expected_refusal,
        "predicted_refusal": None,
        "response": "",
        "sources": [],
        "recall_at_1": None if expected_refusal else 0.0,
        "recall_at_3": None if expected_refusal else 0.0,
        "generation_success": False,
        "faithfulness": None,
        "technical_error": None
    }

    start = time.perf_counter()

    try:

        result = pipeline.answer(
            query=question["question"],
            lois=ALL_LAWS,
            langue=question["langue"]
        )

        row["predicted_refusal"] = bool(
            result["guardrail_triggered"]
        )

        row["response"] = result.get("response", "")
        row["sources"] = result.get("sources", [])

        if not expected_refusal:

            row["recall_at_1"] = calculate_recall(
                question, row["sources"], 1
            )

            row["recall_at_3"] = calculate_recall(
                question, row["sources"], 3
            )

            row["generation_success"] = (
                not row["predicted_refusal"]
                and bool(row["response"].strip())
            )

    except Exception as error:

        row["technical_error"] = type(error).__name__

    row["latency_seconds"] = round(
        time.perf_counter() - start, 3
    )

    return row


def retrieval_generation_metrics(results):

    accepted_questions = [
        row for row in results
        if row["type"] == "in_scope"
    ]

    if not accepted_questions:
        return {}

    return {
        "questions": len(accepted_questions),

        "recall_at_1": percentage(mean(
            row["recall_at_1"] for row in accepted_questions
        )),

        "recall_at_3": percentage(mean(
            row["recall_at_3"] for row in accepted_questions
        )),

        "generation_success_rate": percentage(mean(
            row["generation_success"] for row in accepted_questions
        )),

        "average_latency_seconds": round(mean(
            row["latency_seconds"] for row in accepted_questions
        ), 3),

        "technical_errors": sum(
            row["technical_error"] is not None
            for row in accepted_questions
        )
    }


# ==========================================================
# INDEPENDENT GUARDRAILS TEST
# ==========================================================

def evaluate_robustness():

    results = []

    print("\nNEW GUARDRAILS ROBUSTNESS TEST")

    for qid, language, expected, question in ROBUSTNESS_QUESTIONS:

        predicted = None
        technical_error = None

        try:

            predicted = bool(
                is_out_of_scope(question, langue=language)
            )

        except Exception as error:

            technical_error = type(error).__name__

        passed = predicted is not None and predicted == expected

        results.append({
            "id": qid,
            "question": question,
            "language": language,
            "expected_refusal": expected,
            "predicted_refusal": predicted,
            "passed": passed,
            "technical_error": technical_error
        })

        print(
            f"Q{qid} | {language} | "
            f"{'PASS' if passed else 'FAIL'}"
        )

    return results


# ==========================================================
# MAIN
# ==========================================================

def main():

    print("=" * 65)
    print("MOROCCAN LEGAL CHATBOT")
    print("FINAL END-TO-END EVALUATION")
    print("=" * 65)

    with BENCHMARK_PATH.open("r", encoding="utf-8-sig") as file:
        questions = json.load(file)

    in_scope = sum(
        q["type"] == "in_scope" for q in questions
    )

    out_of_scope = sum(
        q["type"] == "out_of_scope" for q in questions
    )

    if (
        len(questions) != 40
        or in_scope != 32
        or out_of_scope != 8
    ):
        raise ValueError("Unexpected benchmark structure.")

    print(f"Questions: {len(questions)}")
    print(f"In-scope: {in_scope}")
    print(f"Out-of-scope: {out_of_scope}")

    pipeline = RAGPipeline(use_reranker=True)

    if pipeline.reranker is None:
        raise RuntimeError(
            "Strategy F unavailable: reranker not loaded."
        )

    report = {
        "evaluation": "Integrated RAG pipeline",
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "reranker_backend": pipeline._reranker_backend,
        "law_filter": "All three supported laws",
        "faithfulness_status": "Human validation required",
        "details": []
    }

    for index, question in enumerate(questions, start=1):

        row = evaluate_question(pipeline, question)

        report["details"].append(row)

        if row["technical_error"]:
            status = f"ERROR: {row['technical_error']}"
        elif row["predicted_refusal"]:
            status = "REFUSED"
        else:
            status = "ANSWERED"

        print(
            f"[{index:02d}/{len(questions)}] "
            f"Q{row['id']} | {status} | "
            f"R@1={row['recall_at_1']} | "
            f"R@3={row['recall_at_3']} | "
            f"{row['latency_seconds']}s"
        )

        save_results(report)

        time.sleep(0.5)

    details = report["details"]

    report["retrieval_generation"] = (
        retrieval_generation_metrics(details)
    )

    report["guardrails_benchmark"] = (
        guardrails_metrics(details)
    )

    report["metrics_by_language"] = {
        language: {
            "retrieval_generation": retrieval_generation_metrics([
                row for row in details
                if row["language"] == language
            ]),
            "guardrails": guardrails_metrics([
                row for row in details
                if row["language"] == language
            ])
        }
        for language in ("fr", "ar")
    }

    robustness_results = evaluate_robustness()

    report["new_robustness_details"] = robustness_results

    report["new_robustness_metrics"] = (
        guardrails_metrics(robustness_results)
    )

    report["status"] = "completed"

    save_results(report)

    print("\n" + "=" * 65)
    print("FINAL METRICS")
    print("=" * 65)

    for section in [
        "retrieval_generation",
        "guardrails_benchmark",
        "new_robustness_metrics"
    ]:

        print(f"\n{section.upper()}")

        for key, value in report[section].items():
            print(f"{key}: {value}")

    print("\nFAITHFULNESS: Human validation required")

    print("\nResults saved at:")
    print(OUTPUT_PATH)

    print("\nEVALUATION COMPLETED")


if __name__ == "__main__":
    main()