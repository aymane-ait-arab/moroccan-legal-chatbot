
"""
MOROCCAN LEGAL CHATBOT
STRATEGY F - QUERY EXPANSION + WEIGHTED RRF + RERANKING

Includes:
- Gemini / Groq Query Expansion
- BGE-M3 Retrieval
- Weighted Reciprocal Rank Fusion
- BGE Reranker
- Question 31 diagnostic
- Article 231 database verification
"""

import os
import json
import re
import time
import requests
import chromadb
import torch

from pathlib import Path
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from FlagEmbedding import FlagReranker


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

CHROMA_PATH = os.getenv(
    "CHROMA_DB_PATH",
    str(ROOT_DIR / "data" / "vectorstore")
)

COLLECTION_NAME = os.getenv(
    "CHROMA_COLLECTION_NAME",
    "moroccan_law"
)

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "BAAI/bge-m3"
)

RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.1-flash-lite"
)

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "qwen/qwen3.8-27b"
)

BENCHMARK_PATH = (
    ROOT_DIR / "evaluation" /
    "questions" / "benchmark_final.json"
)

OUTPUT_DIR = ROOT_DIR / "evaluation" / "results"

OUTPUT_PATH = (
    OUTPUT_DIR / "retrieval_strategy_f_reranking_top20.json"
)

TOP_K_PER_QUERY = 20
RERANK_CANDIDATES = 40

RRF_K = 60
ORIGINAL_QUERY_WEIGHT = 2.0
REFORMULATION_WEIGHT = 1.0

NUMBER_OF_REFORMULATIONS = 3

EVALUATION_K = [1, 3, 5, 10]

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


# ============================================================
# 2. DATA HELPERS
# ============================================================

def get_question_language(question):

    language = question.get(
        "langue",
        question.get("language", "")
    )

    if language:
        return language.lower()

    text = question.get("question", "")

    if re.search(r"[\u0600-\u06FF]", text):
        return "ar"

    return "fr"


def normalize_article(article):

    return re.sub(
        r"\s+",
        " ",
        str(article).strip().lower()
    )


def get_expected_articles(question):

    return {
        normalize_article(article)
        for article in question.get("expected_articles", [])
    }


def is_in_scope(question):

    return bool(question.get("expected_articles", []))


def contains_expected_article(candidates, expected):

    return any(
        normalize_article(candidate["article"]) in expected
        for candidate in candidates
    )


# ============================================================
# 3. QUERY EXPANSION
# ============================================================

def extract_json_array(text):

    text = text.strip()

    text = re.sub(
        r"^```(?:json)?\s*",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(r"\s*```$", "", text)

    match = re.search(r"\[[\s\S]*\]", text)

    if not match:
        raise ValueError("No JSON array found.")

    data = json.loads(match.group(0))

    if not isinstance(data, list):
        raise ValueError("Expected a JSON array.")

    return [
        item.strip()
        for item in data
        if isinstance(item, str) and item.strip()
    ]


def generate_with_gemini(prompt):

    url = (
        "https://generativelanguage.googleapis.com/"
        f"v1beta/models/{GEMINI_MODEL}:generateContent"
    )

    response = requests.post(
        url,
        params={"key": GEMINI_API_KEY},
        json={
            "contents": [
                {
                    "parts": [{"text": prompt}]
                }
            ],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 700
            }
        },
        timeout=40
    )

    response.raise_for_status()

    data = response.json()

    return (
        data["candidates"][0]
        ["content"]["parts"][0]["text"]
    )


def generate_with_groq(prompt):

    from groq import Groq

    client = Groq(api_key=GROQ_API_KEY)

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a Moroccan legal search assistant. "
                    "Return only a valid JSON array."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2,
        max_tokens=700
    )

    return response.choices[0].message.content


def expand_query(question, language):

    if language == "ar":
        language_instruction = "Write all reformulations in Arabic."
    else:
        language_instruction = "Write all reformulations in French."

    prompt = f"""
You are an expert in Moroccan law and legal information retrieval.

Your task is to reformulate a user's legal question to help retrieve
the most relevant legal article from a Moroccan legislation database.

ORIGINAL QUESTION:
{question}

Generate exactly {NUMBER_OF_REFORMULATIONS} different search queries.

STRICT REQUIREMENTS:

1. {language_instruction}
2. Preserve the exact legal meaning and scope of the original question.
3. Preserve the important legal concepts and keywords.
4. NEVER remove or weaken a central legal expression.
5. Do not introduce unrelated legal concepts.
6. Do not answer the question.
7. Do not invent article numbers or legal provisions.
8. Do not add facts that are not stated or clearly implied.
9. Keep the same legal issue in all reformulations.
10. Prefer terminology used in Moroccan legislation.

Generate these three types:

1. Close reformulation preserving the original keywords.
2. Reformulation using relevant Moroccan legal synonyms.
3. Natural legal search query preserving all central concepts.

Return ONLY a valid JSON array containing exactly
{NUMBER_OF_REFORMULATIONS} strings.

Example:
["query 1", "query 2", "query 3"]
"""

    errors = []

    # Gemini with retry
    if GEMINI_API_KEY:

        for attempt in range(2):

            try:

                raw = generate_with_gemini(prompt)
                queries = extract_json_array(raw)

                if len(queries) >= NUMBER_OF_REFORMULATIONS:

                    return (
                        queries[:NUMBER_OF_REFORMULATIONS],
                        "Gemini"
                    )

                raise ValueError(
                    "Not enough reformulations."
                )

            except Exception as error:

                errors.append(f"Gemini: {error}")

                if attempt == 0:
                    time.sleep(2)
                else:
                    print(
                        "  Gemini failed. Switching to Groq..."
                    )

    # Groq fallback
    if GROQ_API_KEY:

        try:

            raw = generate_with_groq(prompt)
            queries = extract_json_array(raw)

            if len(queries) >= NUMBER_OF_REFORMULATIONS:

                return (
                    queries[:NUMBER_OF_REFORMULATIONS],
                    "Groq"
                )

            raise ValueError(
                "Not enough reformulations from Groq."
            )

        except Exception as error:

            errors.append(f"Groq: {error}")

    raise RuntimeError(
        "All LLM providers failed: " + " | ".join(errors)
    )


# ============================================================
# 4. RETRIEVAL WITH BGE-M3
# ============================================================

def retrieve_candidates(
    collection,
    embedding_model,
    query,
    law,
    language
):

    embedding = embedding_model.encode(
        query,
        normalize_embeddings=True
    ).tolist()

    results = collection.query(
        query_embeddings=[embedding],
        n_results=TOP_K_PER_QUERY,
        where={
            "$and": [
                {"loi": law},
                {"langue": language}
            ]
        },
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    candidates = []

    documents = results["documents"][0] or []
    metadatas = results["metadatas"][0] or []
    distances = results["distances"][0] or []

    for doc, metadata, distance in zip(
        documents,
        metadatas,
        distances
    ):

        candidates.append({
            "texte": doc,
            "metadata": metadata,
            "distance": float(distance),
            "article": metadata.get("article", ""),
            "loi": metadata.get("loi", ""),
            "langue": metadata.get("langue", "")
        })

    return candidates


# ============================================================
# 5. WEIGHTED RECIPROCAL RANK FUSION
# ============================================================

def article_key(candidate):

    metadata = candidate["metadata"]

    return (
        metadata.get("loi", ""),
        normalize_article(metadata.get("article", "")),
        metadata.get("langue", "")
    )


def weighted_rrf(all_results):

    fused = {}

    for query_index, candidates in enumerate(all_results):

        if query_index == 0:
            weight = ORIGINAL_QUERY_WEIGHT
        else:
            weight = REFORMULATION_WEIGHT

        for rank, candidate in enumerate(candidates, start=1):

            key = article_key(candidate)

            if key not in fused:

                fused[key] = {
                    **candidate,
                    "rrf_score": 0.0
                }

            fused[key]["rrf_score"] += (
                weight / (RRF_K + rank)
            )

    ranked = sorted(
        fused.values(),
        key=lambda item: item["rrf_score"],
        reverse=True
    )

    return ranked


# ============================================================
# 6. QUESTION 31 DATABASE VERIFICATION
# ============================================================

def verify_expected_articles_in_database(
    collection,
    question_data
):

    expected_articles = question_data.get(
        "expected_articles", []
    )

    law = question_data.get("loi", "")
    language = get_question_language(question_data)

    print("\n" + "=" * 65)
    print("DATABASE VERIFICATION — QUESTION 31")
    print("=" * 65)

    print("Law:", law)
    print("Language:", language)
    print("Expected articles:", expected_articles)

    for article_label in expected_articles:

        matching = collection.get(
            where={
                "$and": [
                    {"loi": law},
                    {"langue": language},
                    {"article": article_label}
                ]
            },
            include=[
                "documents",
                "metadatas"
            ]
        )

        print("\nArticle:", article_label)
        print(
            "Exact metadata matches:",
            len(matching.get("ids", []))
        )

        if matching.get("ids"):

            for doc_id, document, metadata in zip(
                matching["ids"],
                matching.get("documents") or [],
                matching.get("metadatas") or []
            ):

                print("ID:", doc_id)
                print("Metadata:", metadata)
                print("Text:", (document or "")[:1000])

        else:

            print("Exact match not found.")

            # Inspect all article labels for this law/language
            available = collection.get(
                where={
                    "$and": [
                        {"loi": law},
                        {"langue": language}
                    ]
                },
                include=["metadatas"]
            )

            labels = sorted({
                str(meta.get("article", ""))
                for meta in (available.get("metadatas") or [])
                if meta
            })

            target = normalize_article(article_label)

            close_labels = [
                label for label in labels
                if target in normalize_article(label)
                or normalize_article(label) in target
            ]

            print(
                "Similar stored labels:",
                close_labels[:20] or "None"
            )

    print("=" * 65)


# ============================================================
# 7. QUESTION 31 RETRIEVAL DIAGNOSTIC
# ============================================================

def diagnose_question_31(
    question_data,
    all_results,
    ranked_e
):

    expected = get_expected_articles(question_data)

    print("\n" + "=" * 65)
    print("DETAILED DIAGNOSTIC — QUESTION 31")
    print("=" * 65)

    print("Question:", question_data["question"])
    print("Expected articles:", sorted(expected))

    # Individual searches
    for index, candidates in enumerate(all_results, 1):

        found = contains_expected_article(
            candidates,
            expected
        )

        print("\nSEARCH", index)

        print(
            "Articles:",
            [candidate["article"] for candidate in candidates]
        )

        print(
            "Expected article found:",
            "YES" if found else "NO"
        )

    # After Weighted RRF
    found_rrf = contains_expected_article(
        ranked_e,
        expected
    )

    print("\n" + "-" * 65)
    print("AFTER WEIGHTED RRF")
    print("-" * 65)

    print(
        "Expected article found:",
        "YES" if found_rrf else "NO"
    )

    print("\nTOP 15 AFTER WEIGHTED RRF:")

    for rank, candidate in enumerate(ranked_e[:15], 1):

        print(
            f"Rank {rank:02d} | "
            f"{candidate['article']} | "
            f"RRF Score: {candidate['rrf_score']:.6f}"
        )

    if not found_rrf:

        print("\nDIAGNOSIS:")
        print(
            "Expected article was not retrieved "
            "by any search."
        )

    else:

        print("\nDIAGNOSIS:")
        print(
            "Expected article reached the RRF candidate pool."
        )

    print("=" * 65)


# ============================================================
# 8. BGE RERANKER
# ============================================================

def rerank_candidates(
    question,
    candidates,
    reranker
):

    candidates_to_rerank = candidates[:RERANK_CANDIDATES]

    if not candidates_to_rerank:
        return []

    pairs = [
        [question, candidate["texte"]]
        for candidate in candidates_to_rerank
    ]

    scores = reranker.compute_score(
        pairs,
        batch_size=4
    )

    if isinstance(scores, (int, float)):
        scores = [scores]

    for candidate, score in zip(
        candidates_to_rerank,
        scores
    ):

        candidate["rerank_score"] = float(score)

    reranked = sorted(
        candidates_to_rerank,
        key=lambda item: item["rerank_score"],
        reverse=True
    )

    return reranked


# ============================================================
# 9. RECALL METRICS
# ============================================================

def calculate_recall(retrieved, expected, k):

    if not expected:
        return 0.0

    retrieved_articles = {
        normalize_article(item["article"])
        for item in retrieved[:k]
    }

    found = retrieved_articles.intersection(expected)

    return len(found) / len(expected)


def calculate_metrics(results):

    metrics = {}

    total = len(results)

    for k in EVALUATION_K:

        recalls_e = [
            calculate_recall(
                result["retrieved_e"],
                result["expected"],
                k
            )
            for result in results
        ]

        recalls_f = [
            calculate_recall(
                result["retrieved_f"],
                result["expected"],
                k
            )
            for result in results
        ]

        metrics[f"recall_at_{k}"] = {
            "strategy_e": round(
                sum(recalls_e) / total, 4
            ),
            "strategy_f": round(
                sum(recalls_f) / total, 4
            )
        }

    return metrics


# ============================================================
# 10. MAIN
# ============================================================

def main():

    print("\n" + "=" * 65)
    print("MOROCCAN LEGAL CHATBOT")
    print("STRATEGY F — QUERY EXPANSION + WEIGHTED RRF + RERANKING")
    print("=" * 65)

    # Device
    print("\n[1/7] Checking device...")

    print("Device:", DEVICE)

    if DEVICE == "cuda":
        print("GPU:", torch.cuda.get_device_name(0))

    # Benchmark
    print("\n[2/7] Loading benchmark...")

    with open(
        BENCHMARK_PATH,
        encoding="utf-8"
    ) as file:

        questions = json.load(file)

    questions = [
        question for question in questions
        if is_in_scope(question)
    ]

    print("In-scope questions:", len(questions))

    # LLM configuration
    print("\n[3/7] Checking LLM configuration...")

    print(
        "Gemini:",
        "Configured" if GEMINI_API_KEY else "Not configured"
    )

    print(
        "Groq:",
        "Configured" if GROQ_API_KEY else "Not configured"
    )

    if not GEMINI_API_KEY and not GROQ_API_KEY:
        raise RuntimeError("No LLM API key configured.")

    # BGE-M3
    print("\n[4/7] Loading BGE-M3...")

    embedding_model = SentenceTransformer(
        EMBEDDING_MODEL,
        device=DEVICE
    )

    embedding_model.max_seq_length = 512

    print("BGE-M3 loaded.")

    # ChromaDB
    print("\n[5/7] Connecting to ChromaDB...")

    client = chromadb.PersistentClient(
        path=CHROMA_PATH
    )

    collection = client.get_collection(
        COLLECTION_NAME
    )

    print("Collection:", COLLECTION_NAME)
    print("Indexed articles:", collection.count())

    # Reranker
    print("\n[6/7] Loading BGE Reranker...")

    reranker = FlagReranker(
        RERANKER_MODEL,
        use_fp16=(DEVICE == "cuda")
    )

    print("Reranker loaded successfully.")

    # Evaluation
    print("\n[7/7] Starting evaluation...")

    # Verify Question 31 article directly in ChromaDB
    question_31 = next(
        (
            item for item in questions
            if item.get("id") == 31
        ),
        None
    )

    if question_31 is not None:

        verify_expected_articles_in_database(
            collection,
            question_31
        )

    else:

        print(
            "\nQuestion 31 is not present "
            "in the in-scope benchmark."
        )

    evaluation_results = []
    failed_questions = []

    for index, question_data in enumerate(
        questions,
        1
    ):

        question_id = question_data["id"]
        question = question_data["question"]
        law = question_data["loi"]
        language = get_question_language(question_data)

        expected = get_expected_articles(question_data)

        print("\n" + "-" * 65)

        print(
            f"[{index:02d}/{len(questions)}] "
            f"Question ID: {question_id}"
        )

        try:

            # Query Expansion
            reformulations, provider = expand_query(
                question,
                language
            )

            queries = [question] + reformulations

            print("Provider:", provider)
            print("Number of queries:", len(queries))

            # Display generated queries for Question 31
            if question_id == 31:

                print("\n" + "=" * 65)
                print("QUERY EXPANSION DIAGNOSTIC — QUESTION 31")
                print("=" * 65)

                for query_number, generated_query in enumerate(
                    queries,
                    1
                ):

                    print(f"\nQuery {query_number}:")
                    print(generated_query)

                print("=" * 65)

            # Retrieval
            all_results = []

            for query_index, query in enumerate(
                queries,
                1
            ):

                print(
                    f"Searching query "
                    f"{query_index}/{len(queries)}..."
                )

                candidates = retrieve_candidates(
                    collection,
                    embedding_model,
                    query,
                    law,
                    language
                )

                all_results.append(candidates)

            # Strategy E: Weighted RRF
            ranked_e = weighted_rrf(all_results)

            # Diagnostic before reranking
            if question_id == 31:

                diagnose_question_31(
                    question_data,
                    all_results,
                    ranked_e
                )

            # Strategy F: RRF + Reranking
            ranked_f = rerank_candidates(
                question,
                ranked_e,
                reranker
            )

            # Final question results
            result = {
                "id": question_id,
                "question": question,
                "loi": law,
                "langue": language,
                "provider": provider,
                "expected": sorted(expected),
                "retrieved_e": ranked_e,
                "retrieved_f": ranked_f
            }

            evaluation_results.append(result)

            # Recall
            recall_e_1 = calculate_recall(
                ranked_e,
                expected,
                1
            )

            recall_e_3 = calculate_recall(
                ranked_e,
                expected,
                3
            )

            recall_f_1 = calculate_recall(
                ranked_f,
                expected,
                1
            )

            recall_f_3 = calculate_recall(
                ranked_f,
                expected,
                3
            )

            print(
                f"Strategy E: Recall@1={recall_e_1:.0%} | "
                f"Recall@3={recall_e_3:.0%}"
            )

            print(
                f"Strategy F: Recall@1={recall_f_1:.0%} | "
                f"Recall@3={recall_f_3:.0%}"
            )

            # Diagnostic after reranking
            if question_id == 31:

                print("\n" + "=" * 65)
                print("AFTER RERANKING — QUESTION 31")
                print("=" * 65)

                for rank, candidate in enumerate(
                    ranked_f[:15],
                    1
                ):

                    print(
                        f"Rank {rank:02d} | "
                        f"{candidate['article']} | "
                        f"Rerank Score: "
                        f"{candidate['rerank_score']:.6f}"
                    )

                found_f = contains_expected_article(
                    ranked_f,
                    expected
                )

                print(
                    "\nExpected article in reranked results:",
                    "YES" if found_f else "NO"
                )

                print("=" * 65)

        except Exception as error:

            print("ERROR:", error)

            failed_questions.append({
                "id": question_id,
                "error": str(error)
            })

            continue

    # ========================================================
    # FINAL METRICS
    # ========================================================

    print("\n" + "=" * 65)
    print("FINAL COMPARISON — STRATEGY E vs STRATEGY F")
    print("=" * 65)

    if not evaluation_results:

        raise RuntimeError(
            "No questions were evaluated successfully."
        )

    metrics = calculate_metrics(evaluation_results)

    print(
        "Successfully evaluated:",
        len(evaluation_results)
    )

    print(
        "Failed questions:",
        len(failed_questions)
    )

    for metric, values in metrics.items():

        print("\n" + metric.upper())

        print(
            f"Strategy E: {values['strategy_e']:.2%}"
        )

        print(
            f"Strategy F: {values['strategy_f']:.2%}"
        )

        difference = (
            values["strategy_f"] -
            values["strategy_e"]
        ) * 100

        print(
            f"Difference: {difference:+.2f} "
            "percentage points"
        )

    # ========================================================
    # SAVE RESULTS
    # ========================================================

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_data = {
        "strategy": (
            "F - Query Expansion + Weighted RRF + Reranking"
        ),

        "baseline": (
            "E - Query Expansion + Weighted RRF"
        ),

        "embedding_model": EMBEDDING_MODEL,

        "reranker_model": RERANKER_MODEL,

        "rrf_parameters": {
            "original_query_weight": ORIGINAL_QUERY_WEIGHT,
            "reformulation_weight": REFORMULATION_WEIGHT,
            "rrf_k": RRF_K
        },

        "retrieval_parameters": {
            "top_k_per_query": TOP_K_PER_QUERY,
            "rerank_candidates": RERANK_CANDIDATES,
            "number_of_reformulations": (
                NUMBER_OF_REFORMULATIONS
            )
        },

        "total_questions": len(questions),

        "successfully_evaluated": len(evaluation_results),

        "failed_questions": failed_questions,

        "metrics": metrics,

        "details": [
            {
                "id": result["id"],
                "question": result["question"],
                "loi": result["loi"],
                "langue": result["langue"],
                "provider": result["provider"],
                "expected": result["expected"],

                "strategy_e": [
                    {
                        "article": item["article"],
                        "rrf_score": item["rrf_score"]
                    }
                    for item in result["retrieved_e"][:10]
                ],

                "strategy_f": [
                    {
                        "article": item["article"],
                        "rrf_score": item["rrf_score"],
                        "rerank_score": item["rerank_score"]
                    }
                    for item in result["retrieved_f"][:10]
                ]
            }
            for result in evaluation_results
        ]
    }

    with open(
        OUTPUT_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output_data,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\n" + "=" * 65)
    print("STRATEGY F EVALUATION COMPLETED")
    print("=" * 65)

    print("\nResults saved at:")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
