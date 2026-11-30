"""
RAG Pipeline — retrieves relevant articles and generates answers via LLM.
Supports Gemini 3.1 Flash-Lite with fallback to Groq (Qwen/Llama).
"""
import os
import sys
from pathlib import Path

# Ajouter la racine du projet au sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import chromadb
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

from src.guardrails.detector import is_out_of_scope, get_refusal

load_dotenv()

CHROMA_PATH = os.getenv("CHROMA_DB_PATH", "./data/vectorstore")
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "moroccan_law")
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")
TOP_K = 5

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")


class RAGPipeline:
    def __init__(self):
        print("🔄 Chargement du pipeline RAG...")
        self.model = SentenceTransformer(MODEL_NAME)
        self.client = chromadb.PersistentClient(path=CHROMA_PATH)
        self.collection = self.client.get_collection(COLLECTION_NAME)
        self.gemini_key = os.getenv("GEMINI_API_KEY", "")
        self.groq_key = os.getenv("GROQ_API_KEY", "")
        print(f"✅ Pipeline RAG prêt ! Base vectorielle : {self.collection.count()} articles.")

    def retrieve(self, query: str, lois: list[str] = None, top_k: int = TOP_K) -> list[dict]:
        """Trouve les articles les plus pertinents pour une requête."""
        query_embedding = self.model.encode(query, normalize_embeddings=True).tolist()
        where_filter = {"loi": {"$in": lois}} if lois else None

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )

        articles = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        ):
            score = 1.0 - dist
            articles.append({"texte": doc, "score": score, **meta})
        return articles

    def _call_gemini(self, prompt: str) -> str:
        """Génération via Google Generative AI (Gemini 3.1 Flash-Lite)."""
        import requests
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={self.gemini_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1024}
        }
        res = requests.post(url, json=payload, timeout=25)
        if res.status_code == 200:
            data = res.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        else:
            raise RuntimeError(f"Erreur API Gemini ({res.status_code}): {res.text[:200]}")

    def _call_groq(self, system_msg: str, user_msg: str) -> str:
        """Génération via Groq Cloud (Fallback ultra-rapide)."""
        from groq import Groq
        client = Groq(api_key=self.groq_key)
        res = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg}
            ],
            temperature=0.2,
            max_tokens=1024
        )
        return res.choices[0].message.content.strip()

    def generate(self, query: str, articles: list[dict], langue: str = "fr") -> str:
        """Génère une réponse étayée par les articles officiels trouvés."""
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

        # 1. Tentative avec Gemini
        if self.gemini_key:
            try:
                full_prompt = f"{system_prompt}\n\n{user_prompt}"
                return self._call_gemini(full_prompt)
            except Exception as e:
                print(f"⚠️ Échec Gemini ({e}), passage sur Groq...")

        # 2. Fallback avec Groq
        if self.groq_key:
            try:
                return self._call_groq(system_prompt, user_prompt)
            except Exception as e:
                print(f"⚠️ Échec Groq ({e})")

        raise RuntimeError("Aucun fournisseur LLM n'a pu répondre. Vérifiez vos clés et votre connexion.")

    def answer(self, query: str, lois: list[str] = None, langue: str = "fr") -> dict:
        """
        Pipeline RAG complet :
        1. Guardrails : détection hors périmètre
        2. Recherche vectorielle ChromaDB
        3. Génération de réponse avec sources
        """
        # 1. Guardrail Check
        if is_out_of_scope(query, langue=langue):
            return {
                "response": get_refusal(langue=langue),
                "sources": [],
                "guardrail_triggered": True
            }

        # 2. Retrieval
        articles = self.retrieve(query, lois=lois, top_k=TOP_K)

        # 3. Generation
        response = self.generate(query, articles, langue=langue)

        return {
            "response": response,
            "sources": articles,
            "guardrail_triggered": False
        }


if __name__ == "__main__":
    pipeline = RAGPipeline()
    print("\n" + "="*50)
    
    test_q_fr = "Quelle est la durée légale du travail par an au Maroc ?"
    print(f"❓ Question: {test_q_fr}")
    res_fr = pipeline.answer(test_q_fr, langue="fr")
    print(f"🤖 Réponse:\n{res_fr['response']}\n")
    print("📚 Sources:")
    for s in res_fr["sources"][:3]:
        print(f"  - {s.get('loi')} | {s.get('article')} (Score: {s.get('score'):.2f})")
    
    print("\n" + "="*50)
    test_q_ar = "ما هي شروط الطلاق في مدونة الأسرة؟"
    print(f"❓ سؤال: {test_q_ar}")
    res_ar = pipeline.answer(test_q_ar, langue="ar")
    print(f"🤖 إجابة:\n{res_ar['response']}")
