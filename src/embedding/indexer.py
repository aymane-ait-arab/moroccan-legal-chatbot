"""
Indexing script — embeds parsed articles into ChromaDB using BGE-M3.

Usage:
    python src/embedding/indexer.py --input data/processed/
    python src/embedding/indexer.py --input data/processed/code_travail_fr.json
    python src/embedding/indexer.py --input data/processed/ --reset --test
"""
import argparse
import json
import os
import time
from pathlib import Path
from typing import Any

import torch

# Optimisation CPU : forcer 4 threads pour utiliser tous les coeurs logiques
torch.set_num_threads(4)
torch.set_num_interop_threads(2)

import chromadb
from chromadb.config import Settings
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

load_dotenv()

CHROMA_PATH = os.getenv("CHROMA_DB_PATH", "./data/vectorstore")
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "moroccan_law")
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")
EMBED_BATCH_SIZE = 8
CHROMA_BATCH_SIZE = 64
MAX_SEQ_LENGTH = 512


def get_collection(reset: bool = False):
    """Initialize (or reset) the persistent ChromaDB collection."""
    Path(CHROMA_PATH).mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(
        path=CHROMA_PATH,
        settings=Settings(anonymized_telemetry=False),
    )

    if reset:
        try:
            client.delete_collection(COLLECTION_NAME)
            print(f"🗑️  Collection '{COLLECTION_NAME}' supprimée (reset).")
        except Exception:
            pass

    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def load_json_files(input_path: str) -> list[dict[str, Any]]:
    """Load articles from a single JSON file or all JSON files in a directory."""
    path = Path(input_path)
    if path.is_file():
        files = [path]
    elif path.is_dir():
        files = sorted(path.glob("*.json"))
    else:
        raise FileNotFoundError(f"Chemin introuvable : {input_path}")

    if not files:
        raise FileNotFoundError(f"Aucun fichier JSON trouvé dans : {input_path}")

    articles: list[dict[str, Any]] = []
    for file_path in files:
        with open(file_path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError(f"Format inattendu dans {file_path} (liste JSON attendue).")
        print(f"  📄 {file_path.name} : {len(data)} articles")
        articles.extend(data)

    return articles


def build_record(article: dict[str, Any]) -> tuple[str, str, dict[str, Any]] | None:
    """Build (id, document_text, metadata) for a single parsed article."""
    texte = str(article.get("texte", "")).strip()
    if not texte:
        return None

    loi = str(article.get("loi", "unknown")).strip()
    langue = str(article.get("langue", "unknown")).strip()
    num = str(article.get("article", "unknown")).strip()
    domaine = str(article.get("domaine", "")).strip()

    doc_id = f"{loi}_{langue}_{num}".replace(" ", "_")
    metadata = {
        "loi": loi,
        "article": num,
        "langue": langue,
        "domaine": domaine,
    }
    return doc_id, texte, metadata


def index_articles(input_path: str, reset: bool = False, run_test: bool = False) -> None:
    """Load parsed articles, embed them with BGE-M3, and upsert into ChromaDB."""
    print(f"📂 Chargement des articles depuis : {input_path}")
    raw_articles = load_json_files(input_path)

    records = []
    for art in raw_articles:
        rec = build_record(art)
        if rec is not None:
            records.append(rec)

    print(f"✅ Total articles valides à indexer : {len(records)}")
    if not records:
        return

    print(f"📚 Chargement du modèle BGE-M3 ({MODEL_NAME})...")
    model = SentenceTransformer(MODEL_NAME)
    model.max_seq_length = MAX_SEQ_LENGTH
    collection = get_collection(reset=reset)

    # Récupérer les IDs déjà indexés pour ne pas recalculer ce qui est déjà fait
    existing_ids = set()
    if not reset:
        try:
            existing_data = collection.get(include=[])
            existing_ids = set(existing_data.get("ids", []))
            if existing_ids:
                print(f"ℹ️  {len(existing_ids)} articles sont déjà indexés. On continue les restants !")
        except Exception:
            pass

    records_to_index = [r for r in records if r[0] not in existing_ids]
    print(f"📦 Articles restants à calculer : {len(records_to_index)} / {len(records)}")

    if not records_to_index:
        print("🎉 Tous les articles sont déjà indexés dans ChromaDB !")
        if run_test:
            test_queries(collection, model)
        return

    start_time = time.time()
    print(f"⚙️  Génération des embeddings + indexation ChromaDB (4 cœurs actifs)...")

    for i in tqdm(range(0, len(records_to_index), CHROMA_BATCH_SIZE), desc="Indexation"):
        batch = records_to_index[i : i + CHROMA_BATCH_SIZE]
        ids = [r[0] for r in batch]
        texts = [r[1] for r in batch]
        metadatas = [r[2] for r in batch]

        embeddings = model.encode(
            texts,
            batch_size=EMBED_BATCH_SIZE,
            normalize_embeddings=True,
            show_progress_bar=False,
        ).tolist()

        collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    elapsed = time.time() - start_time
    print(f"✅ Indexation terminée en {elapsed:.1f}s — {collection.count()} articles dans '{COLLECTION_NAME}'.")

    if run_test:
        test_queries(collection, model)


def test_queries(collection, model: SentenceTransformer) -> None:
    """Run quick FR/AR retrieval sanity checks."""
    sample_questions = [
        "Quelle est la durée légale du travail au Maroc ?",
        "ما هي شروط الطلاق في مدونة الأسرة؟",
    ]
    print("\n🧪 Test de recherche ChromaDB...")
    for q in sample_questions:
        q_emb = model.encode(q, normalize_embeddings=True).tolist()
        res = collection.query(
            query_embeddings=[q_emb],
            n_results=3,
            include=["documents", "metadatas", "distances"],
        )
        print(f"\n❓ {q}")
        for doc, meta, dist in zip(
            res["documents"][0], res["metadatas"][0], res["distances"][0]
        ):
            score = 1.0 - dist
            preview = doc.replace("\n", " ")[:100]
            print(f"   • [{meta['loi']} | {meta['article']} | {meta['langue']}] score={score:.3f} → {preview}...")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BGE-M3 → ChromaDB indexer")
    parser.add_argument("--input", required=True, help="JSON file or directory of processed JSONs")
    parser.add_argument("--reset", action="store_true", help="Reset ChromaDB collection before indexing")
    parser.add_argument("--test", action="store_true", help="Run a quick FR/AR retrieval test after indexing")
    args = parser.parse_args()

    index_articles(args.input, reset=args.reset, run_test=args.test)
