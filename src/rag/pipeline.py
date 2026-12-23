"""
RAG Pipeline — Strategy F (Query Expansion + Weighted RRF + BGE Reranker)
and answer generation via Gemini (primary) with Groq fallback.
"""
import json
import math
import os
import re
import sys
import time
from pathlib import Path

import torch

# Optimise CPU inference across the 4 logical cores when running without CUDA
torch.set_num_threads(4)

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import chromadb
import requests
from dotenv import load_dotenv
from sentence_transformers import CrossEncoder, SentenceTransformer

from src.guardrails.detector import get_refusal, is_out_of_scope

load_dotenv()

CHROMA_PATH = os.getenv("CHROMA_DB_PATH", "./data/vectorstore")
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "moroccan_law")
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-v2-m3")
USE_RERANKER_ENV = os.getenv("USE_RERANKER", "true").strip().lower() in ("1", "true", "yes")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")

# Strategy F parameters (validated on benchmark_final.json)
TOP_K_PER_QUERY = 20
RERANK_CANDIDATES = 40
FINAL_TOP_K = 3
RRF_K = 60
ORIGINAL_QUERY_WEIGHT = 2.0
REFORMULATION_WEIGHT = 1.0
NUMBER_OF_REFORMULATIONS = 3


def _normalize_article(article: str) -> str:
    return re.sub(r"\s+", " ", str(article).strip().lower())


def _detect_query_language(query: str, fallback: str = "fr") -> str:
    if re.search(r"[\u0600-\u06FF]", query):
        return "ar"
    if re.search(r"[a-zA-ZÀ-ÿ]", query):
        return "fr"
    return fallback


def _extract_json_array(text: str) -> list[str]:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    match = re.search(r"\[[\s\S]*\]", cleaned)
    if not match:
        raise ValueError("No JSON array found in query expansion output.")
    data = json.loads(match.group(0))
    if not isinstance(data, list):
        raise ValueError("Expected a JSON array.")
    return [item.strip() for item in data if isinstance(item, str) and item.strip()]


def _sigmoid(x: float) -> float:
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    exp_x = math.exp(x)
    return exp_x / (1.0 + exp_x)


class RAGPipeline:
    """Bilingual (FR/AR) RAG pipeline implementing Strategy F retrieval and LLM generation."""

    def __init__(self, use_reranker: bool | None = None):
        print("🔄 Chargement du pipeline RAG (Strategy F)...")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = SentenceTransformer(MODEL_NAME, device=self.device)
        self.client = chromadb.PersistentClient(path=CHROMA_PATH)
        self.collection = self.client.get_collection(COLLECTION_NAME)
        self.gemini_key = os.getenv("GEMINI_API_KEY", "")
        self.groq_key = os.getenv("GROQ_API_KEY", "")

        enable_reranker = USE_RERANKER_ENV if use_reranker is None else use_reranker
        self.reranker = None
        self._reranker_backend = None
        if enable_reranker:
            self._load_reranker()

        print(f"✅ Pipeline RAG prêt ! Base vectorielle : {self.collection.count()} articles.")

    def _load_reranker(self) -> None:
        """Load BAAI/bge-reranker-v2-m3 via FlagEmbedding or sentence-transformers CrossEncoder."""
        try:
            from FlagEmbedding import FlagReranker

            self.reranker = FlagReranker(
                RERANKER_MODEL,
                use_fp16=(self.device == "cuda"),
            )
            self._reranker_backend = "flag"
            print(f"✅ Reranker chargé (FlagEmbedding) : {RERANKER_MODEL}")
            return
        except ImportError:
            pass
        except Exception as e:
            print(f"⚠️ FlagReranker indisponible ({e}), essai CrossEncoder...")

        try:
            self.reranker = CrossEncoder(RERANKER_MODEL, device=self.device)
            self._reranker_backend = "cross_encoder"
            print(f"✅ Reranker chargé (CrossEncoder) : {RERANKER_MODEL}")
        except Exception as e:
            print(f"⚠️ Impossible de charger {RERANKER_MODEL} ({e}). Fallback sur Weighted RRF.")
            self.reranker = None
            self._reranker_backend = None

    def _call_gemini(self, prompt: str, max_tokens: int = 1024, timeout: int = 30) -> str:
        """Call Google Gemini REST API."""
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{GEMINI_MODEL}:generateContent"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": max_tokens},
        }
        res = requests.post(url, params={"key": self.gemini_key}, json=payload, timeout=timeout)
        if res.status_code == 200:
            data = res.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        raise RuntimeError(f"Erreur API Gemini ({res.status_code}): {res.text[:200]}")

    def _call_groq(self, system_msg: str, user_msg: str, max_tokens: int = 1024) -> str:
        """Call Groq Cloud fallback."""
        from groq import Groq

        client = Groq(api_key=self.groq_key)
        res = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.2,
            max_tokens=max_tokens,
        )
        return res.choices[0].message.content.strip()

    def expand_query(self, query: str, langue: str = "fr") -> list[str]:
        """Generate 3 legal reformulations of the user query using Gemini with Groq fallback."""
        lang_instruction = (
            "Write all reformulations in Arabic."
            if langue == "ar"
            else "Write all reformulations in French."
        )
        prompt = f"""You are an expert in Moroccan law and legal information retrieval.

Your task is to reformulate a user's legal question to help retrieve the most relevant legal article from a Moroccan legislation database.

ORIGINAL QUESTION:
{query}

Generate exactly {NUMBER_OF_REFORMULATIONS} different search queries.

STRICT REQUIREMENTS:
1. {lang_instruction}
2. Preserve the exact legal meaning and scope of the original question.
3. Preserve the important legal concepts and keywords.
4. NEVER remove or weaken a central legal expression.
5. Do not introduce unrelated legal concepts.
6. Do not answer the question.
7. Do not invent article numbers or legal provisions.
8. Keep the same legal issue in all reformulations.
9. Prefer terminology used in Moroccan legislation.

Generate these three types:
1. Close reformulation preserving the original keywords.
2. Reformulation using relevant Moroccan legal synonyms.
3. Natural legal search query preserving all central concepts.

Return ONLY a valid JSON array containing exactly {NUMBER_OF_REFORMULATIONS} strings.
Example: ["query 1", "query 2", "query 3"]"""

        if self.gemini_key:
            for attempt in range(2):
                try:
                    raw = self._call_gemini(prompt, max_tokens=700, timeout=30)
                    queries = _extract_json_array(raw)
                    if len(queries) >= NUMBER_OF_REFORMULATIONS:
                        return queries[:NUMBER_OF_REFORMULATIONS]
                    raise ValueError("Not enough reformulations returned by Gemini.")
                except Exception as e:
                    if attempt == 0:
                        time.sleep(1.5)
                    else:
                        print(f"⚠️ Query expansion Gemini échouée ({e}), essai Groq...")

        if self.groq_key:
            try:
                system_msg = "You are a Moroccan legal search assistant. Return only a valid JSON array."
                raw = self._call_groq(system_msg, prompt, max_tokens=700)
                queries = _extract_json_array(raw)
                if len(queries) >= NUMBER_OF_REFORMULATIONS:
                    return queries[:NUMBER_OF_REFORMULATIONS]
            except Exception as e:
                print(f"⚠️ Query expansion Groq échouée ({e}), utilisation de la requête originale seule.")

        return []

    @staticmethod
    def _build_where_filter(lois: list[str] | None = None, langue: str | None = None) -> dict | None:
        clauses: list[dict] = []
        if lois:
            clauses.append({"loi": {"$in": lois}} if len(lois) > 1 else {"loi": lois[0]})
        if langue:
            clauses.append({"langue": langue})
        if not clauses:
            return None
        return clauses[0] if len(clauses) == 1 else {"$and": clauses}

    def _retrieve_candidates(
        self,
        query: str,
        lois: list[str] | None = None,
        langue: str | None = None,
        n_results: int = TOP_K_PER_QUERY,
    ) -> list[dict]:
        """Run a single vector query against ChromaDB with optional law/language filters."""
        query_embedding = self.model.encode(query, normalize_embeddings=True).tolist()
        where_filter = self._build_where_filter(lois=lois, langue=langue)

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        candidates = []
        docs = results["documents"][0] or []
        metas = results["metadatas"][0] or []
        dists = results["distances"][0] or []
        for doc, meta, dist in zip(docs, metas, dists):
            score = 1.0 - float(dist)
            candidates.append(
                {
                    "texte": doc,
                    "score": score,
                    "distance": float(dist),
                    **meta,
                }
            )
        return candidates

    def _lookup_explicit_articles(
        self,
        query: str,
        lois: list[str] | None = None,
        langue: str | None = None,
    ) -> list[dict]:
        """Fetch explicitly referenced article numbers (e.g., 'Art. 231' or 'الفصل 231') by metadata."""
        matches = re.findall(r"(?:article|art\.?|فصل|الفصل|مادة|المادة)\s*(\d+)", query, flags=re.IGNORECASE)
        if not matches:
            return []

        extra: list[dict] = []
        seen_ids: set[str] = set()
        for num in matches[:2]:
            for prefix in ("Art.", "Fasl."):
                clauses: list[dict] = [{"article": f"{prefix} {num}"}]
                if lois:
                    clauses.append({"loi": {"$in": lois}} if len(lois) > 1 else {"loi": lois[0]})
                if langue:
                    clauses.append({"langue": langue})
                where_filter = clauses[0] if len(clauses) == 1 else {"$and": clauses}
                res = self.collection.get(where=where_filter, include=["documents", "metadatas"])
                for doc_id, doc, meta in zip(res.get("ids") or [], res.get("documents") or [], res.get("metadatas") or []):
                    if doc_id not in seen_ids and doc:
                        seen_ids.add(doc_id)
                        extra.append({"texte": doc, "score": 0.99, "distance": 0.01, **meta})
        return extra

    @staticmethod
    def _weighted_rrf(all_results: list[list[dict]]) -> list[dict]:
        """Fuse multiple candidate lists using Weighted Reciprocal Rank Fusion."""
        fused: dict[tuple[str, str, str], dict] = {}
        for query_index, candidates in enumerate(all_results):
            weight = ORIGINAL_QUERY_WEIGHT if query_index == 0 else REFORMULATION_WEIGHT
            for rank, candidate in enumerate(candidates, start=1):
                key = (
                    candidate.get("loi", ""),
                    _normalize_article(candidate.get("article", "")),
                    candidate.get("langue", ""),
                )
                if key not in fused:
                    fused[key] = {**candidate, "rrf_score": 0.0}
                fused[key]["rrf_score"] += weight / (RRF_K + rank)

        return sorted(fused.values(), key=lambda item: item["rrf_score"], reverse=True)

    def _rerank_candidates(self, query: str, candidates: list[dict]) -> list[dict]:
        """Rerank top RRF candidates with BAAI/bge-reranker-v2-m3."""
        pool = candidates[:RERANK_CANDIDATES]
        if not pool or self.reranker is None:
            return pool

        pairs = [[query, c["texte"]] for c in pool]
        if self._reranker_backend == "flag":
            scores = self.reranker.compute_score(pairs, batch_size=4)
        else:
            scores = self.reranker.predict(pairs, batch_size=4, show_progress_bar=False)

        if isinstance(scores, (int, float)):
            scores = [scores]
        elif hasattr(scores, "tolist"):
            scores = scores.tolist()

        for candidate, raw_score in zip(pool, scores):
            s = float(raw_score)
            candidate["rerank_score"] = s
            candidate["score"] = _sigmoid(s)

        return sorted(pool, key=lambda item: item["rerank_score"], reverse=True)

    def retrieve(
        self,
        query: str,
        lois: list[str] | None = None,
        langue: str | None = None,
        top_k: int = FINAL_TOP_K,
        use_strategy_f: bool = True,
    ) -> list[dict]:
        """Retrieve the most relevant legal articles using Strategy F (or single-query fallback)."""
        effective_lang = _detect_query_language(query, fallback=langue or "fr") if langue is None else langue

        if not use_strategy_f:
            return self._retrieve_candidates(query, lois=lois, langue=effective_lang, n_results=top_k)

        reformulations = self.expand_query(query, langue=effective_lang)
        queries = [query] + reformulations

        all_results: list[list[dict]] = []
        for q in queries:
            all_results.append(
                self._retrieve_candidates(q, lois=lois, langue=effective_lang, n_results=TOP_K_PER_QUERY)
            )

        ranked_rrf = self._weighted_rrf(all_results)

        # Ensure any explicitly referenced article (e.g. "Art. 231" / "الفصل 231") enters the reranker pool
        explicit_hits = self._lookup_explicit_articles(query, lois=lois, langue=effective_lang)
        if explicit_hits:
            seen = {
                (c.get("loi", ""), _normalize_article(c.get("article", "")), c.get("langue", ""))
                for c in ranked_rrf[:RERANK_CANDIDATES]
            }
            for hit in explicit_hits:
                key = (hit.get("loi", ""), _normalize_article(hit.get("article", "")), hit.get("langue", ""))
                if key not in seen:
                    ranked_rrf.insert(0, hit)
                    seen.add(key)

        reranked = self._rerank_candidates(query, ranked_rrf)
        pinned = explicit_hits[:top_k]
        keys = {(a.get("loi"), a.get("article"), a.get("langue")) for a in pinned}
        rest = [a for a in reranked if (a.get("loi"), a.get("article"), a.get("langue")) not in keys]
        return (pinned + rest)[:top_k]

    def generate(self, query: str, articles: list[dict], langue: str = "fr") -> str:
        """Generate an answer grounded strictly in the retrieved legal articles."""
        context = "\n\n".join(
            f"[{a.get('loi', 'Loi')} — {a.get('article', 'Art.')} ({a.get('langue', '')})]\n{a.get('texte', '')}"
            for a in articles
        )

        if langue == "ar":
            system_prompt = (
                "أنت مساعد قانوني ذكي متخصص في القانون المغربي (مدونة الشغل، مدونة الأسرة، وقانون الالتزامات والعقود).\n"
                "أجب بدقة وموضوعية استناداً حصراً إلى مواد القانون المرفقة في السياق.\n"
                "اذكر دائماً اسم القانون ورقم الفصل أو المادة بدقة.\n"
                "إذا لم تكن المعلومة متوفرة في السياق، اذكر ذلك بوضوح ولا تخترع نصوصاً قانونية."
            )
            user_prompt = f"--- المواد القانونية المرجعية ---\n{context}\n\n--- سؤال المستخدم ---\n{query}\n\nالإجابة القانونية:"
        else:
            system_prompt = (
                "Tu es un assistant juridique expert en droit marocain (Code du Travail, Moudawana, DOC).\n"
                "Réponds avec rigueur et clarté UNIQUEMENT en te basant sur les articles de loi fournis dans le contexte.\n"
                "Cite obligatoirement le nom de la loi et le numéro de l'article pour chaque règle énoncée.\n"
                "Si les articles ne contiennent pas l'information demandée, indique-le honnêtement sans inventer de règles."
            )
            user_prompt = f"--- Articles de loi applicables ---\n{context}\n\n--- Question de l'utilisateur ---\n{query}\n\nRéponse juridique détaillée :"

        if self.gemini_key:
            try:
                return self._call_gemini(f"{system_prompt}\n\n{user_prompt}")
            except Exception as e:
                print(f"⚠️ Échec Gemini ({e}), passage sur Groq...")

        if self.groq_key:
            try:
                return self._call_groq(system_prompt, user_prompt)
            except Exception as e:
                print(f"⚠️ Échec Groq ({e})")

        raise RuntimeError("Aucun fournisseur LLM n'a pu répondre. Vérifiez vos clés et votre connexion.")

    def answer(self, query: str, lois: list[str] | None = None, langue: str = "fr") -> dict:
        """
        Complete RAG pipeline:
        1. Guardrails check (FR/AR)
        2. Strategy F retrieval (Query Expansion + Weighted RRF + BGE Reranker)
        3. LLM generation grounded in top-3 articles
        """
        effective_lang = _detect_query_language(query, fallback=langue)

        if is_out_of_scope(query, langue=effective_lang):
            return {
                "response": get_refusal(langue=effective_lang),
                "sources": [],
                "guardrail_triggered": True,
            }

        articles = self.retrieve(query, lois=lois, langue=effective_lang, top_k=FINAL_TOP_K)
        response = self.generate(query, articles, langue=langue or effective_lang)

        return {
            "response": response,
            "sources": articles,
            "guardrail_triggered": False,
        }


if __name__ == "__main__":
    pipeline = RAGPipeline()
    print("\n" + "=" * 60)

    test_q_fr = "Quelle est la durée légale du travail par an au Maroc ?"
    print(f"❓ Question: {test_q_fr}")
    res_fr = pipeline.answer(test_q_fr, langue="fr")
    print(f"🤖 Réponse:\n{res_fr['response']}\n")
    print("📚 Sources:")
    for s in res_fr["sources"]:
        print(f"  - {s.get('loi')} | {s.get('article')} (Score: {s.get('score'):.3f})")

    print("\n" + "=" * 60)
    test_q_ar = "ما هي شروط الطلاق في مدونة الأسرة؟"
    print(f"❓ سؤال: {test_q_ar}")
    res_ar = pipeline.answer(test_q_ar, langue="ar")
    print(f"🤖 إجابة:\n{res_ar['response']}\n")
    print("📚 المصادر:")
    for s in res_ar["sources"]:
        print(f"  - {s.get('loi')} | {s.get('article')} (Score: {s.get('score'):.3f})")
