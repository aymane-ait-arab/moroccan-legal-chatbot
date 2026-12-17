
"""
Retrieval Evaluation — Moroccan Legal Chatbot
Dev D: Comparison of three BGE-M3 retrieval strategies.

Strategy A: Baseline (no filtering).
Strategy B: Language Filtering.
Strategy C: Law + Language Filtering.

Metrics:
- Recall@1, Recall@3, Recall@5, Recall@10.
- Global metrics.
- Metrics by language and law.
- Strategy comparison.
- Detailed JSON results.
"""

import os
import json
import unicodedata

from pathlib import Path
from collections import defaultdict

import torch
import chromadb

from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer


# ==================================================
# 1. CONFIGURATION
# ==================================================

ROOT_DIR = Path(__file__).resolve().parent.parent

load_dotenv(ROOT_DIR / ".env")

BENCHMARK_PATH = (
    ROOT_DIR / "evaluation"
    / "questions"
    / "benchmark_final.json"
)

RESULTS_DIR = (
    ROOT_DIR / "evaluation"
    / "results"
)

CHROMA_PATH = os.getenv(
    "CHROMA_DB_PATH",
    "./data/vectorstore"
)

COLLECTION_NAME = os.getenv(
    "CHROMA_COLLECTION_NAME",
    "moroccan_law"
)

MODEL_NAME = os.getenv(
    "EMBEDDING_MODEL",
    "BAAI/bge-m3"
)

TOP_K = 10

EVALUATION_K = [1, 3, 5, 10]

MAX_SEQ_LENGTH = 512

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


# ==================================================
# 2. HELPER FUNCTIONS
# ==================================================

def normalize_text(value: str) -> str:
    """Normalize text before comparing references."""

    value = unicodedata.normalize("NFC", str(value))

    return " ".join(value.strip().lower().split())


def resolve_chroma_path() -> Path:
    """Resolve ChromaDB path relative to project root."""

    path = Path(CHROMA_PATH)

    if not path.is_absolute():
        path = ROOT_DIR / path

    return path.resolve()


def load_benchmark() -> list:
    """Load benchmark questions from JSON."""

    if not BENCHMARK_PATH.exists():
        raise FileNotFoundError(
            f"Benchmark not found: {BENCHMARK_PATH}"
        )

    with open(
        BENCHMARK_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        questions = json.load(file)

    if not isinstance(questions, list):
        raise ValueError(
            "Invalid benchmark format: expected a JSON list."
        )

    return questions


def get_expected_references(question: dict) -> set:
    """
    Build expected references using:
    law + article + language.
    """

    loi = normalize_text(question["loi"])
    langue = normalize_text(question["langue"])

    expected_articles = question.get(
        "expected_articles",
        []
    )

    return {
        (
            loi,
            normalize_text(article),
            langue,
        )
        for article in expected_articles
    }


# ==================================================
# 3. RETRIEVAL FUNCTION
# ==================================================

def retrieve_articles(
    embedding: list,
    collection,
    strategy: str,
    question: dict,
) -> list:
    """
    Retrieve articles using one of three strategies.

    A: No filtering.
    B: Language filtering.
    C: Law + language filtering.
    """

    # Strategy A: complete collection
    if strategy == "baseline":

        where_filter = None

    # Strategy B: language filtering
    elif strategy == "language_filtering":

        where_filter = {
            "langue": question["langue"]
        }

    # Strategy C: law + language filtering
    elif strategy == "law_language_filtering":

        where_filter = {
            "$and": [
                {"loi": question["loi"]},
                {"langue": question["langue"]}
            ]
        }

    else:
        raise ValueError(
            f"Unknown strategy: {strategy}"
        )

    # Count available documents
    # ChromaDB compatibility: count() does not accept where.
    if where_filter is None:

        available_count = collection.count()

    else:

        matching_documents = collection.get(
            where=where_filter,
            include=[]
        )

        available_count = len(
            matching_documents["ids"]
        )

    if available_count == 0:
        return []

    n_results = min(
        TOP_K,
        available_count
    )

    # Build query parameters
    search_parameters = {
        "query_embeddings": [embedding],
        "n_results": n_results,
        "include": [
            "metadatas",
            "distances"
        ],
    }

    if where_filter is not None:
        search_parameters["where"] = where_filter

    # Execute ChromaDB search
    results = collection.query(
        **search_parameters
    )

    retrieved = []

    if results["metadatas"] and results["metadatas"][0]:

        for metadata, distance in zip(
            results["metadatas"][0],
            results["distances"][0],
        ):

            retrieved.append({

                "loi": metadata.get("loi", ""),

                "article": metadata.get("article", ""),

                "langue": metadata.get("langue", ""),

                "score": round(1.0 - distance, 4),

            })

    return retrieved


# ==================================================
# 4. CALCULATE RECALL
# ==================================================

def calculate_recall(
    retrieved_articles: list,
    expected: set,
    k: int,
) -> float:
    """
    Calculate Recall@K.

    Recall@K =
    Relevant retrieved documents / Expected documents
    """

    retrieved_references = {

        (
            normalize_text(item["loi"]),
            normalize_text(item["article"]),
            normalize_text(item["langue"]),
        )

        for item in retrieved_articles[:k]

    }

    relevant = expected.intersection(
        retrieved_references
    )

    return len(relevant) / len(expected)


def calculate_all_recalls(
    retrieved_articles: list,
    expected: set,
) -> dict:
    """Calculate Recall@1, @3, @5 and @10."""

    return {

        f"recall_at_{k}": round(
            calculate_recall(
                retrieved_articles,
                expected,
                k
            ),
            4
        )

        for k in EVALUATION_K

    }


# ==================================================
# 5. EVALUATE ONE QUESTION
# ==================================================

def evaluate_question(
    question: dict,
    model: SentenceTransformer,
    collection,
) -> dict:

    """Evaluate one question using all three strategies."""

    query = question["question"]

    expected = get_expected_references(question)

    if not expected:
        raise ValueError(
            f"Question {question.get('id')} "
            "has no expected articles."
        )

    # Generate query embedding ONCE
    embedding = model.encode(
        query,
        normalize_embeddings=True,
        show_progress_bar=False,
    ).tolist()

    strategies = {

        "baseline": "Strategy A — Baseline",

        "language_filtering": "Strategy B — Language Filtering",

        "law_language_filtering": "Strategy C — Law + Language Filtering",

    }

    strategy_results = {}

    for strategy, description in strategies.items():

        retrieved = retrieve_articles(
            embedding=embedding,
            collection=collection,
            strategy=strategy,
            question=question,
        )

        recalls = calculate_all_recalls(
            retrieved,
            expected,
        )

        strategy_results[strategy] = {

            "description": description,

            "retrieved_articles": retrieved,

            **recalls,

        }

    return {

        "id": question["id"],

        "question": query,

        "langue": question["langue"],

        "loi": question["loi"],

        "expected_articles": question["expected_articles"],

        **strategy_results,

    }


# ==================================================
# 6. CALCULATE GLOBAL AND GROUPED METRICS
# ==================================================

def calculate_metrics(
    results: list,
    strategy: str,
) -> dict:

    """Calculate global and grouped Recall metrics."""

    total = len(results)

    if total == 0:
        raise ValueError(
            "No questions to evaluate."
        )

    metric_names = [
        f"recall_at_{k}"
        for k in EVALUATION_K
    ]

    global_metrics = {}

    # Global metrics
    for metric in metric_names:

        average = sum(
            item[strategy][metric]
            for item in results
        ) / total

        global_metrics[metric] = round(
            average,
            4
        )

    # Group by language and law
    groups = defaultdict(list)

    for item in results:

        groups[
            f"language:{item['langue']}"
        ].append(item)

        groups[
            f"law:{item['loi']}"
        ].append(item)

    grouped_metrics = {}

    for group_name, group_results in groups.items():

        group_total = len(group_results)

        group_values = {
            "questions": group_total
        }

        for metric in metric_names:

            average = sum(
                item[strategy][metric]
                for item in group_results
            ) / group_total

            group_values[metric] = round(
                average,
                4
            )

        grouped_metrics[group_name] = group_values

    return {

        "total_questions": total,

        **global_metrics,

        "groups": grouped_metrics,

    }


# ==================================================
# 7. COMPARE STRATEGIES
# ==================================================

def analyze_comparison(results: list) -> dict:
    """
    Compare strategies using Recall@3 and Recall@10.
    """

    strategy_names = [
        "baseline",
        "language_filtering",
        "law_language_filtering"
    ]

    comparison = {}

    for metric in ["recall_at_3", "recall_at_10"]:

        comparison[metric] = {}

        for strategy in strategy_names:

            values = [
                item[strategy][metric]
                for item in results
            ]

            comparison[metric][strategy] = round(
                sum(values) / len(values),
                4
            )

    # Compare B and C against baseline
    changes = {}

    for strategy in strategy_names[1:]:

        changes[strategy] = {}

        for metric in ["recall_at_3", "recall_at_10"]:

            changes[strategy][metric] = round(
                comparison[metric][strategy]
                - comparison[metric]["baseline"],
                4
            )

    # Per-question improvement / degradation
    question_comparison = {}

    for strategy in strategy_names[1:]:

        improved = 0
        degraded = 0
        unchanged = 0

        for item in results:

            baseline = item["baseline"]["recall_at_10"]

            current = item[strategy]["recall_at_10"]

            if current > baseline:
                improved += 1

            elif current < baseline:
                degraded += 1

            else:
                unchanged += 1

        question_comparison[strategy] = {

            "improved_questions": improved,

            "degraded_questions": degraded,

            "unchanged_questions": unchanged,

        }

    return {

        "average_recall": comparison,

        "improvement_vs_baseline": changes,

        "question_analysis_recall_at_10": question_comparison,

    }


# ==================================================
# 8. SAVE RESULTS
# ==================================================

def save_results(output: dict) -> Path:

    """Save evaluation results to JSON."""

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        RESULTS_DIR / "retrieval_comparison_3_strategies.json"
    )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output,
            file,
            ensure_ascii=False,
            indent=4,
        )

    return output_path


# ==================================================
# 9. PRINT REPORT
# ==================================================

def print_metrics(
    title: str,
    metrics: dict,
):

    print("\n" + "=" * 60)

    print(title)

    print("=" * 60)

    print(
        f"Total questions: {metrics['total_questions']}"
    )

    for k in EVALUATION_K:

        metric = f"recall_at_{k}"

        print(
            f"Recall@{k}: "
            f"{metrics[metric] * 100:.2f}%"
        )

    print("\nMETRICS BY GROUP")

    for group, values in metrics["groups"].items():

        print(f"\n{group}")

        print(
            f"Questions: {values['questions']}"
        )

        for k in EVALUATION_K:

            metric = f"recall_at_{k}"

            print(
                f"Recall@{k}: "
                f"{values[metric] * 100:.2f}%"
            )


# ==================================================
# 10. MAIN
# ==================================================

def main():

    print("\n" + "=" * 65)

    print("       MOROCCAN LEGAL CHATBOT")

    print("       THREE RETRIEVAL STRATEGIES EVALUATION")

    print("=" * 65)

    # Step 1: Device
    print("\n[1/6] Checking computation device...")

    print(f"Device: {DEVICE}")

    if DEVICE == "cuda":

        print(
            f"GPU: {torch.cuda.get_device_name(0)}"
        )

    else:

        print("GPU not available. Using CPU.")

    # Step 2: Benchmark
    print("\n[2/6] Loading benchmark...")

    questions = load_benchmark()

    in_scope_questions = [

        q for q in questions

        if q.get("type") == "in_scope"

    ]

    print(
        f"Total benchmark questions: {len(questions)}"
    )

    print(
        f"In-scope questions: {len(in_scope_questions)}"
    )

    if not in_scope_questions:

        raise ValueError(
            "No in-scope questions found."
        )

    # Step 3: Load BGE-M3
    print("\n[3/6] Loading BGE-M3...")

    model = SentenceTransformer(
        MODEL_NAME,
        device=DEVICE,
    )

    model.max_seq_length = MAX_SEQ_LENGTH

    print(
        f"Model loaded successfully on: {model.device}"
    )

    # Step 4: Connect to ChromaDB
    print("\n[4/6] Connecting to ChromaDB...")

    client = chromadb.PersistentClient(
        path=str(resolve_chroma_path())
    )

    collection = client.get_collection(
        name=COLLECTION_NAME
    )

    indexed_articles = collection.count()

    print(f"Collection: {collection.name}")

    print(
        f"Indexed articles: {indexed_articles}"
    )

    if indexed_articles == 0:

        raise RuntimeError(
            "ChromaDB collection is empty."
        )

    # Step 5: Evaluate all strategies
    print("\n[5/6] Starting evaluation...\n")

    evaluation_results = []

    for index, question in enumerate(
        in_scope_questions,
        start=1
    ):

        result = evaluate_question(
            question,
            model,
            collection,
        )

        evaluation_results.append(result)

        a = result["baseline"]
        b = result["language_filtering"]
        c = result["law_language_filtering"]

        print(
            f"[{index:02d}/{len(in_scope_questions)}] "
            f"ID: {result['id']} | "
            f"A: {a['recall_at_3']:.0%} | "
            f"B: {b['recall_at_3']:.0%} | "
            f"C: {c['recall_at_3']:.0%}"
        )

    # Step 6: Calculate metrics
    print("\n[6/6] Calculating final metrics...")

    strategies = [
        "baseline",
        "language_filtering",
        "law_language_filtering"
    ]

    all_metrics = {}

    for strategy in strategies:

        all_metrics[strategy] = calculate_metrics(
            evaluation_results,
            strategy,
        )

    comparison = analyze_comparison(
        evaluation_results
    )

    # Prepare output
    output = {

        "evaluation": "Three Retrieval Strategies Comparison",

        "model": MODEL_NAME,

        "device": str(model.device),

        "collection": COLLECTION_NAME,

        "indexed_articles": indexed_articles,

        "top_k": TOP_K,

        "evaluation_k": EVALUATION_K,

        "strategies": {

            "A": "Baseline",

            "B": "Language Filtering",

            "C": "Law + Language Filtering",

        },

        "metrics": all_metrics,

        "comparison": comparison,

        "details": evaluation_results,

    }

    # Save JSON
    output_path = save_results(output)

    # Final report
    print_metrics(
        "STRATEGY A — BASELINE",
        all_metrics["baseline"]
    )

    print_metrics(
        "STRATEGY B — LANGUAGE FILTERING",
        all_metrics["language_filtering"]
    )

    print_metrics(
        "STRATEGY C — LAW + LANGUAGE FILTERING",
        all_metrics["law_language_filtering"]
    )

    # Comparison summary
    print("\n" + "=" * 65)

    print("COMPARISON SUMMARY")

    print("=" * 65)

    for strategy, values in comparison[
        "improvement_vs_baseline"
    ].items():

        print(f"\n{strategy.upper()}")

        for metric, improvement in values.items():

            print(
                f"{metric}: "
                f"{improvement * 100:+.2f} percentage points"
            )

    print("\nQUESTION ANALYSIS (Recall@10)")

    for strategy, values in comparison[
        "question_analysis_recall_at_10"
    ].items():

        print(f"\n{strategy.upper()}")

        print(
            f"Improved: {values['improved_questions']}"
        )

        print(
            f"Degraded: {values['degraded_questions']}"
        )

        print(
            f"Unchanged: {values['unchanged_questions']}"
        )

    print("\n" + "=" * 65)

    print("EVALUATION COMPLETED SUCCESSFULLY")

    print("=" * 65)

    print(
        f"\nResults saved at:\n{output_path}"
    )


# ==================================================
# ENTRY POINT
# ==================================================

if __name__ == "__main__":

    main()
