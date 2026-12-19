"""
Moroccan Legal Chatbot
Generation Evaluation - DEV D

Generate answers using the previously evaluated
Strategy F Top 3 articles.
"""

import sys
import json
import time
from pathlib import Path


# ==================================================
# 1. CONFIGURATION
# ==================================================

ROOT_DIR = Path(__file__).resolve().parent.parent

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.rag.pipeline import RAGPipeline


BENCHMARK_PATH = (
    ROOT_DIR
    / "evaluation"
    / "questions"
    / "benchmark_final.json"
)

RETRIEVAL_PATH = (
    ROOT_DIR
    / "evaluation"
    / "results"
    / "retrieval_strategy_f_reranking_top20.json"
)

OUTPUT_PATH = (
    ROOT_DIR
    / "evaluation"
    / "results"
    / "generation_for_review.json"
)

FINAL_TOP_K = 3
API_DELAY = 1.0


# ==================================================
# 2. LOAD JSON
# ==================================================

def load_json(path):

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


# ==================================================
# 3. RECOVER RETRIEVED ARTICLES
# ==================================================

def recover_articles(collection, retrieval_result):

    sources = []

    top_articles = retrieval_result["strategy_f"][
        :FINAL_TOP_K
    ]

    if len(top_articles) != FINAL_TOP_K:
        raise ValueError("Incomplete retrieval results.")

    for rank, item in enumerate(top_articles, start=1):

        matching = collection.get(
            where={
                "$and": [
                    {"loi": retrieval_result["loi"]},
                    {"langue": retrieval_result["langue"]},
                    {"article": item["article"]}
                ]
            },
            include=[
                "documents",
                "metadatas"
            ]
        )

        if not matching["ids"]:

            raise ValueError(
                f"Article not found: {item['article']}"
            )

        chunks = sorted(
            zip(
                matching["ids"],
                matching["documents"]
            ),
            key=lambda item: item[0]
        )

        article_text = "\n\n".join(
            text
            for _, text in chunks
            if text
        )

        if not article_text.strip():
            raise ValueError("Empty article text.")

        sources.append({
            "rank": rank,
            "loi": retrieval_result["loi"],
            "langue": retrieval_result["langue"],
            "article": item["article"],
            "texte": article_text,
            "chunk_ids": matching["ids"],
            "chunk_count": len(matching["ids"]),
            "rrf_score": item["rrf_score"],
            "rerank_score": item["rerank_score"]
        })

    return sources


# ==================================================
# 4. SAVE RESULTS
# ==================================================

def save_results(results):

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    successful = [
        result
        for result in results
        if result["status"] == "success"
    ]

    output = {
        "evaluation": "Generation Evaluation",
        "strategy": "F - Weighted RRF + Reranking",
        "total_expected_questions": 32,
        "processed_questions": len(results),
        "successful_generations": len(successful),
        "failed_generations": (
            len(results) - len(successful)
        ),
        "faithfulness_evaluated": False,
        "details": results
    }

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


# ==================================================
# 5. MAIN
# ==================================================

def main():

    print("=" * 65)
    print("MOROCCAN LEGAL CHATBOT")
    print("GENERATION EVALUATION")
    print("=" * 65)

    # Load benchmark

    benchmark = load_json(BENCHMARK_PATH)

    questions = {
        item["id"]: item
        for item in benchmark
        if item["type"] == "in_scope"
    }

    if len(questions) != 32:
        raise ValueError(
            "Expected 32 in-scope questions."
        )

    # Load previous retrieval results

    retrieval_data = load_json(RETRIEVAL_PATH)

    retrieval_details = retrieval_data["details"]

    if len(retrieval_details) != 32:
        raise ValueError(
            "Expected 32 retrieval results."
        )

    retrieval_ids = {
        item["id"]
        for item in retrieval_details
    }

    if retrieval_ids != set(questions):
        raise ValueError(
            "Benchmark and retrieval IDs do not match."
        )

    # Check benchmark consistency

    for item in retrieval_details:

        question = questions[item["id"]]

        for field in ("question", "loi", "langue"):

            if item[field] != question[field]:

                raise ValueError(
                    f"Mismatch for question {item['id']}: "
                    f"{field}"
                )

    # Load existing RAG pipeline

    print("\nLoading existing RAG pipeline...")

    pipeline = RAGPipeline()

    results = []

    # Generate answers

    for index, retrieval_result in enumerate(
        retrieval_details,
        start=1
    ):

        question_id = retrieval_result["id"]

        question = questions[question_id]

        print(
            f"\n[{index:02d}/32] Question ID: "
            f"{question_id}"
        )

        print(question["question"])

        result = {
            "id": question_id,
            "question": question["question"],
            "loi": question["loi"],
            "langue": question["langue"],
            "expected_articles": question["expected_articles"],
            "reference_answer": question["reference_answer"]
        }

        start = time.perf_counter()

        try:

            sources = recover_articles(
                pipeline.collection,
                retrieval_result
            )

            result["sources"] = sources

            # Use existing generation method from DEV B

            generated_answer = pipeline.generate(
                query=question["question"],
                articles=sources,
                langue=question["langue"]
            )

            if not generated_answer.strip():
                raise ValueError("Empty generated answer.")

            result.update({
                "generated_answer": generated_answer,
                "status": "success",
                "faithfulness": None,
                "citation_correctness": None,
                "review_notes": None
            })

            print("\nGenerated answer:")
            print(generated_answer)

        except Exception as error:

            result.update({
                "generated_answer": None,
                "status": "failed",
                "error_type": type(error).__name__
            })

            print(
                f"Generation failed: "
                f"{type(error).__name__}"
            )

        result["processing_time_seconds"] = round(
            time.perf_counter() - start,
            3
        )

        results.append(result)

        # Save progress after every question

        save_results(results)

        time.sleep(API_DELAY)

    print("\n" + "=" * 65)

    successful = sum(
        result["status"] == "success"
        for result in results
    )

    print("GENERATION COMPLETED")
    print(f"Successful: {successful}/32")
    print(f"Failed: {32 - successful}/32")

    print("\nResults saved at:")
    print(OUTPUT_PATH)

    print("\nManual faithfulness review required.")
    print("=" * 65)


if __name__ == "__main__":
    main()