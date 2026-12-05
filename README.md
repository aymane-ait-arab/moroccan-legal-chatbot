# ⚖️ Moroccan Legal Chatbot — RAG System

A bilingual (FR/AR) RAG-powered chatbot for Moroccan law, covering:
- 📘 **Code du Travail** (Loi 65-99) — 588 FR + 589 AR articles
- 👨‍👩‍👧 **Moudawana** (Dahir 1-04-22) — 400 FR + 397 AR articles
- ⚖️ **Dahir des Obligations et Contrats (DOC)** — 1 308 FR + 1 238 AR articles

> **Total : 4 520 articles parsés et prêts pour l'indexation vectorielle.**

---

## 🏗️ Architecture

```
Question utilisateur (FR / AR)
       ↓
[Guardrails — src/guardrails/detector.py] → Hors périmètre ? → Refus poli (FR / AR)
       ↓
[BGE-M3 Embedding] → vecteur normalisé de la question (1 024 dims, max_seq_length=512)
       ↓
[ChromaDB — data/vectorstore/] → Top-5 articles les plus pertinents (filtre par loi optionnel)
       ↓
[LLM Gemini 3.1 Flash-Lite → Fallback Groq (Qwen)] → Réponse citant loi + article
       ↓
Réponse JSON : { "response", "sources", "guardrail_triggered" }
```

---

## ✅ Avancement du projet

| Étape | Statut | Détails |
|-------|--------|---------|
| Structure du projet | ✅ Done | Dossiers, Git, GitHub |
| Collecte des données | ✅ Done | 6 PDFs officiels (FR + AR) |
| Parsing des articles | ✅ Done | Parser FR + AR |
| | Nettoyage JSON | ✅ Done | 4 520 articles propres dans `data/processed/` |
| Indexation ChromaDB | ✅ Done | BGE-M3 embeddings + reprise auto (`feature/backend` mergé sur `main`, PR #1) |
| Guardrails (refus) | ✅ Done | Détecteur hors périmètre FR/AR intégré au pipeline (Duo 1) |
| RAG Pipeline | ✅ Done | `RAGPipeline` complet avec Gemini + fallback Groq (Duo 1) |
| Interface Streamlit | 🔄 En cours | `app/main.py`, `app/views/chat.py`, `app/views/dashboard.py` (**Duo 2**) |
| Jeu d'évaluation | 🔄 En cours | 40 questions benchmark FR/AR (**Duo 2**) |
| Métriques RAG | 🔄 En cours | Recall@3, Fidélité, Taux de refus (**Duo 2**) |

---

## 📁 Structure du projet

```
moroccan-legal-chatbot/
├── data/
│   ├── raw/                      # PDFs officiels
│   │   ├── code_travail/
│   │   ├── moudawana/
│   │   └── doc/
│   ├── processed/                # ✅ 6 fichiers JSON — 4 520 articles
│   │   ├── code_travail_fr.json  (588 articles)
│   │   ├── code_travail_ar.json  (589 articles)
│   │   ├── moudawana_fr.json     (400 articles)
│   │   ├── moudawana_ar.json     (397 articles)
│   │   ├── doc_fr.json           (1 308 articles)
│   │   └── doc_ar.json           (1 238 articles)
│   └── vectorstore/              # ChromaDB local (non versionné — à générer localement)
├── src/
│   ├── parsing/
│   │   ├── extract_text.py       # Extraction texte PDF
│   │   └── parse_laws.py         # ✅ Parsing structuré
│   ├── embedding/
│   │   └── indexer.py            # ✅ BGE-M3 → ChromaDB [Duo 1]
│   ├── rag/
│   │   └── pipeline.py           # ✅ Retrieve + Generate (Gemini / Groq) [Duo 1]
│   └── guardrails/
│       └── detector.py           # ✅ Refus hors périmètre FR/AR [Duo 1]
├── app/
│   ├── main.py                   # 🔄 Streamlit entry point [Duo 2]
│   └── views/
│       ├── chat.py               # 🔄 Interface chat bilingue [Duo 2]
│       └── dashboard.py          # 🔄 Métriques d'évaluation [Duo 2]
├── evaluation/
│   ├── questions/                # 🔄 benchmark.json (40 questions) [Duo 2]
│   └── results/                  # 🔄 Résultats benchmark [Duo 2]
├── tests/
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## 📋 Prérequis (pour Duo 2 & nouveaux postes)

Avant de lancer le pipeline RAG ou d'implémenter le frontend/évaluation, vérifiez ces prérequis :

1. **Python & matériel :**
   - **Python 3.10+** (testé sous Python 3.13).
   - **RAM :** 16 Go recommandés (ou GPU NVIDIA avec CUDA).
   - **Disque & réseau :** ~3 Go libres pour télécharger `BAAI/bge-m3` (~2,3 Go) lors du premier lancement.
2. **Clés API (`.env`) :**
   - Au moins une clé API LLM valide :
     - `GEMINI_API_KEY` (fournisseur principal, modèle par défaut : `gemini-3.1-flash-lite`)
     - `GROQ_API_KEY` (fallback automatique, modèle par défaut : `qwen/qwen3.8-27b`)
   - Variables optionnelles supportées dans `.env` :
     `CHROMA_DB_PATH`, `CHROMA_COLLECTION_NAME`, `EMBEDDING_MODEL`, `GEMINI_MODEL`, `GROQ_MODEL`, `APP_LANG`.
3. **Base vectorielle locale (`data/vectorstore/`) :**
   - ⚠️ `data/vectorstore/` est **ignoré par Git** (`.gitignore`). Chaque membre de **Duo 2** doit exécuter `indexer.py` une fois sur sa machine pour générer la base ChromaDB locale avant de lancer `pipeline.py` ou Streamlit.

---

## 🚀 Installation & Quick Start

```bash
# 1. Cloner le repo et se placer sur main à jour
git clone https://github.com/aymane-ait-arab/moroccan-legal-chatbot.git
cd moroccan-legal-chatbot
git checkout main
git pull origin main

# 2. Environnement virtuel
python -m venv venv
venv\Scripts\activate          # Windows PowerShell/CMD
# source venv/bin/activate     # Mac/Linux

# 3. Installer les dépendances
pip install -r requirements.txt
pip install requests           # Requis par _call_gemini dans src/rag/pipeline.py

# (Optionnel — si vous avez un GPU NVIDIA CUDA, ex. RTX 2050+)
# pip uninstall -y torch
# pip install torch --index-url https://download.pytorch.org/whl/cu124

# 4. Configuration des clés API
cp .env.example .env           # Windows PowerShell : Copy-Item .env.example .env
# Remplir GEMINI_API_KEY et/ou GROQ_API_KEY dans .env

# 5. Construire l'index ChromaDB local (obligatoire la première fois)
python src/embedding/indexer.py --input data/processed/ --test
```

---

## 🧪 Tests de vérification (à exécuter avant de coder Duo 2)

Exécutez ces 4 vérifications depuis la racine du projet pour confirmer que tout le backend fonctionne sur votre machine :

### 1. Vérifier les variables `.env` et la base ChromaDB
```bash
python -c "import os, chromadb; from dotenv import load_dotenv; load_dotenv(); print('GEMINI:', bool(os.getenv('GEMINI_API_KEY')), '| GROQ:', bool(os.getenv('GROQ_API_KEY'))); c = chromadb.PersistentClient(os.getenv('CHROMA_DB_PATH', './data/vectorstore')); print('Articles indexés:', c.get_collection('moroccan_law').count())"
```
> Résultat attendu : clés à `True` et `Articles indexés` > 0 (4 520 articles avec les JSONs du repo).

### 2. Tester les Guardrails (détection hors périmètre)
```bash
python src/guardrails/detector.py
```
> Résultat attendu : les questions d'information générale sont `✅ AUTORISÉ`, les demandes d'avis personnel / pronostic sont `🚫 REFUS`.

### 3. Tester l'indexeur et la recherche vectorielle FR / AR
```bash
python src/embedding/indexer.py --input data/processed/ --test
```
> Résultat attendu : détecte les articles déjà indexés sans tout recalculer et affiche le Top-3 pour une requête FR et une requête AR.

### 4. Tester le pipeline RAG complet (Retrieval + LLM)
```bash
# Test complet fourni (1 question FR + 1 question AR)
python src/rag/pipeline.py
```
Tests rapides ciblés en CLI :
```bash
# Test FR
python -c "from src.rag.pipeline import RAGPipeline; rag = RAGPipeline(); r = rag.answer('Quelle est la durée du préavis de démission ?', langue='fr'); print(r['response']); print('Sources:', [(s['loi'], s['article']) for s in r['sources']])"

# Test AR
python -c "from src.rag.pipeline import RAGPipeline; rag = RAGPipeline(); r = rag.answer('ما هي شروط الزواج في مدونة الأسرة؟', langue='ar'); print(r['response'])"

# Test Guardrail via RAG
python -c "from src.rag.pipeline import RAGPipeline; rag = RAGPipeline(); r = rag.answer('Est-ce que je vais gagner mon procès ?', langue='fr'); print('guardrail_triggered:', r['guardrail_triggered']); print(r['response'])"
```

---

## 🔌 Contrat d'intégration Backend → Frontend & Évaluation (Duo 2)

Le backend (`src/rag/pipeline.py`) expose la classe `RAGPipeline` prête à être connectée à Streamlit et aux scripts d'évaluation :

```python
from src.rag.pipeline import RAGPipeline

# ⚠️ Dans Streamlit, mettre en cache avec @st.cache_resource pour éviter
# de recharger BGE-M3 (~2.3 Go) à chaque question utilisateur.
rag = RAGPipeline()

# 1. Pipeline complet (Guardrails + Retrieval + Génération LLM)
result = rag.answer(
    query="Quelle est la durée du congé annuel payé ?",
    lois=["Code du Travail"],   # Optionnel : None ou liste parmi ["Code du Travail", "Moudawana", "DOC"]
    langue="fr",                # "fr" ou "ar"
)
# result = {
#     "response": str,          # Réponse rédigée (ou message de refus si guardrail_triggered=True)
#     "sources": list[dict],    # [{"loi", "article", "langue", "domaine", "texte", "score"}, ...]
#     "guardrail_triggered": bool
# }

# 2. Recherche seule (utile pour calculer Recall@K dans evaluation/run_benchmark.py)
articles = rag.retrieve(query="...", lois=None, top_k=5)
```

### ⚠️ Points d'attention pour Duo 2 avant implémentation
1. **Correction import Streamlit dans `app/main.py` :** `app/main.py` importe actuellement `from pages.chat` et `from pages.dashboard`, alors que le dossier existant s'appelle `app/views/`. Mettre à jour les imports vers `from views.chat` et `from views.dashboard` avant de lancer `streamlit run app/main.py`.
2. **Placeholders à remplacer :** `app/views/chat.py` (connecter `RAGPipeline` + afficher `sources` et `guardrail_triggered`) et `app/views/dashboard.py` (charger les résultats depuis `evaluation/results/`).
3. **Dossier `evaluation/` :** Créer `evaluation/questions/benchmark.json` (40 questions FR/AR + articles attendus + cas hors périmètre) et `evaluation/run_benchmark.py`.

---

## 👥 Organisation — 2 Duos

### 🔵 Duo 1 — Backend · branche `feature/backend` *(✅ Mergé dans `main`)*

| Développeur | Module | Fichiers |
|-------------|--------|---------|
| Dev A | Indexation ChromaDB + BGE-M3 | `src/embedding/indexer.py` |
| Dev B | RAG Pipeline + Guardrails | `src/rag/pipeline.py`, `src/guardrails/detector.py` |

### 🟣 Duo 2 — Frontend & Évaluation · branches `feature/frontend` / `feature/evaluation`

| Développeur | Module | Fichiers |
|-------------|--------|---------|
| Dev C | Interface Streamlit | `app/main.py`, `app/views/chat.py`, `app/views/dashboard.py` |
| Dev D | Évaluation & Benchmark | `evaluation/questions/benchmark.json`, `evaluation/run_benchmark.py` |

---

## 🌿 Git — Instructions pour Duo 2 (récupérer le backend mergé)

> Note : le backend de Duo 1 a été mergé directement dans **`main`** (PR #1). Pensez à partir de **`main`** (et non d'un `develop` ancien) pour récupérer le backend à jour.

```bash
# 1. Mettre à jour main local
git checkout main
git pull origin main

# 2. Mettre à jour votre branche de travail (ex: feature/frontend ou feature/evaluation)
git checkout feature/frontend
git merge main
git push -u origin feature/frontend
```

```bash
# Workflow quotidien — les membres de Duo 2
git pull origin feature/frontend   # récupérer le travail de votre binôme
# ... coder ...
git add .
git commit -m "feat(frontend): description claire"
git push origin feature/frontend
```

### 🔀 Merger dans `main` (via Pull Request quand un module est terminé)
```bash
git checkout feature/frontend
git pull origin main               # vérifier qu'il n'y a pas de conflits avec main
git push origin feature/frontend
# Puis ouvrir une Pull Request sur GitHub : feature/frontend → main
```

---

## ⚠️ Règles Git pour tout le monde

- ❌ **Ne jamais pusher directement sur `main`** (toujours passer par une branche + Pull Request)
- ❌ **Ne jamais committer `.env` ni `data/vectorstore/`**
- ✅ Toujours `git pull` avant de commencer à coder
- ✅ Commits clairs : `feat:` / `fix:` / `docs:` / `test:`
- ✅ En cas de conflit : ouvrir le fichier, chercher `<<<<<<<`, garder le bon code, puis `git add . && git commit`

---

## 🔑 Accès collaborateurs

Le propriétaire du repo peut gérer les accès via :
> **GitHub → Settings → Collaborators → Add people**

---

## 📄 Licence
MIT
