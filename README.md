# ⚖️ Moroccan Legal Chatbot — RAG System

A bilingual (**FR / AR**) RAG-powered legal information assistant for Moroccan law, covering:
- 📘 **Code du Travail** (Loi 65-99) — 588 FR + 589 AR articles
- 👨‍👩‍👧 **Moudawana** (Dahir 1-04-22) — 400 FR + 397 AR articles
- ⚖️ **Dahir des Obligations et Contrats (DOC)** — 1 308 FR + 1 238 AR articles

> **Total : 4 520 articles nettoyés et indexés dans ChromaDB.**

---

## 🏗️ Architecture

```
Question utilisateur (FR / AR)
       ↓
[Guardrails — src/guardrails/detector.py] → Hors périmètre / droit étranger / conseil perso ? → Refus poli (FR / AR)
       ↓
[Query Expansion] → 3 reformulations juridiques (Gemini → fallback Groq)
       ↓
[BGE-M3 + ChromaDB] → Top-20 candidats par requête (filtrés par loi + langue) + lookup explicite d'article
       ↓
[Weighted RRF (k=60) + Reranker BAAI/bge-reranker-v2-m3] → Top-3 articles les plus pertinents
       ↓
[LLM Gemini 3.1 Flash-Lite → Fallback Groq (Qwen)] → Réponse citant loi + article
       ↓
Interface Streamlit (app/main.py) : réponse + badge guardrail + sources vérifiables
```

---

## ✅ État actuel du projet

| Composant | Statut | Détails |
|---|---|---|
| Structure & Corpus JSON | ✅ Done | 4 520 articles propres dans `data/processed/` (PR #3) |
| Indexation ChromaDB | ✅ Done | `BAAI/bge-m3` + reprise auto (`src/embedding/indexer.py`, PR #1) |
| Guardrails (détecteur) | ✅ Done (PR #7) | 3 couches FR/AR (`personal_advice`, `foreign_law`, `off_topic`) dans `src/guardrails/detector.py` : **100,00 %** (40/40) sur benchmark officiel et **100,00 %** (16/16) sur test de robustesse |
| RAG Pipeline (Strategy F) | ✅ Done (PR #7) | `RAGPipeline` avec Query Expansion, Retrieval filtré loi/langue Top-20, Weighted RRF, lookup explicite d'article, Reranker `BAAI/bge-reranker-v2-m3` → Top-3, et Gemini + fallback Groq (`src/rag/pipeline.py`) |
| Interface Chat Streamlit | ✅ Done | UI bilingue FR/AR avec support RTL, filtres par loi, cache modèle, sources & scores (`app/views/chat.py`, PR #5) |
| Évaluation & Benchmark | ✅ Done | Benchmark 40 Q (`benchmark_final.json`), Strategy F (Query Expansion + RRF + `bge-reranker-v2-m3`), scripts de métriques (`evaluation/`, PR #4) |
| Tableau de bord Streamlit | 🔄 En cours | `app/views/dashboard.py` affiche encore des métriques statiques (`"—"`), à brancher sur `evaluation/results/evaluation_summary.json` |

### ⚠️ Conditions et points d'attention actuels
1. **`data/vectorstore/` est local (ignoré par Git) :** chaque machine doit exécuter `indexer.py` une fois pour créer la base vectorielle locale avant de lancer le chatbot ou les évaluations.
2. **Dépendances supplémentaires hors `requirements.txt` :** `requests` (utilisé par `src/rag/pipeline.py`) doit être installé séparément ; `FlagEmbedding` est requis pour `evaluation/evaluate_reranking*.py` (`src/rag/pipeline.py` utilise `FlagReranker` s'il est installé, sinon `CrossEncoder` de `sentence-transformers`).
3. **Reranker `BAAI/bge-reranker-v2-m3` (~2,2 Go) :** activé par défaut dans `src/rag/pipeline.py` ; pour tester localement sans le modèle en cache, il est possible de définir `USE_RERANKER=false` dans `.env` (fallback sur Weighted RRF).
4. **Dashboard :** `evaluation/results/*.json` est ignoré par Git — il faut exécuter la suite d'évaluation (ou copier `evaluation_summary.json`) avant de connecter `app/views/dashboard.py`.

---

## 📁 Structure du projet

```
moroccan-legal-chatbot/
├── app/
│   ├── main.py                              # ✅ Point d'entrée Streamlit (imports views.*)
│   └── views/
│       ├── chat.py                          # ✅ Chat bilingue FR/AR connecté à RAGPipeline
│       └── dashboard.py                     # 🔄 Placeholder métriques (à connecter)
├── data/
│   ├── raw/                                 # Sources PDF / DOC officielles
│   ├── processed/                           # ✅ 6 fichiers JSON — 4 520 articles propres
│   │   ├── code_travail_fr.json (588)
│   │   ├── code_travail_ar.json (589)
│   │   ├── moudawana_fr.json    (400)
│   │   ├── moudawana_ar.json    (397)
│   │   ├── doc_fr.json          (1 308)
│   │   └── doc_ar.json          (1 238)
│   └── vectorstore/                         # ChromaDB local (à générer localement)
├── evaluation/
│   ├── README.md                            # ✅ Protocole et résultats Strategy F
│   ├── questions/
│   │   ├── benchmark.json                   # 48 questions in-scope (24 FR / 24 AR)
│   │   └── benchmark_final.json             # ✅ 40 questions (32 in-scope + 8 out-of-scope)
│   ├── evaluate_retrieval.py
│   ├── evaluate_reranking.py
│   ├── evaluate_reranking_top20.py          # Strategy F (Query Expansion + RRF + Reranker)
│   ├── evaluate_guardrails.py               # Score benchmark officiel : 100.00 %
│   ├── evaluate_guardrails_robustness.py    # Score robustesse : 100.00 % (après PR #7)
│   ├── evaluate_generation.py
│   ├── evaluate_faithfulness.py
│   ├── consolidate_results.py               # Génère evaluation/results/evaluation_summary.json
│   └── results/                             # Fichiers JSON générés localement (gitignored)
├── src/
│   ├── parsing/
│   │   ├── extract_text.py
│   │   └── parse_laws.py                    # ✅ Parser FR
│   ├── embedding/
│   │   └── indexer.py                       # ✅ Indexation BGE-M3 → ChromaDB
│   ├── guardrails/
│   │   └── detector.py                      # ✅ Détection hors périmètre FR/AR (3 couches)
│   └── rag/
│       └── pipeline.py                      # ✅ RAGPipeline Strategy F (RRF + Reranker + Gemini / Groq)
├── tests/
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## 📋 Prérequis

- **Python 3.10+** (testé sous Python 3.13)
- **RAM :** 16 Go recommandés (GPU NVIDIA avec CUDA optionnel mais recommandé — testé sur RTX 2050 4 Go VRAM)
- **Espace disque :** ~5 Go libres pour les modèles Hugging Face (`BAAI/bge-m3` ~2,3 Go + `BAAI/bge-reranker-v2-m3` ~2,2 Go)
- **Clés API (`.env`) :**
  - `GEMINI_API_KEY` (modèle par défaut : `gemini-3.1-flash-lite`)
  - `GROQ_API_KEY` (fallback automatique, modèle par défaut : `qwen/qwen3.8-27b`)

---

## 🚀 Installation & Lancement

```powershell
# 1. Récupérer la dernière version sur main
git clone https://github.com/aymane-ait-arab/moroccan-legal-chatbot.git
cd moroccan-legal-chatbot
git checkout main
git pull origin main

# 2. Créer et activer un environnement virtuel
python -m venv venv
.\venv\Scripts\Activate.ps1     # Windows PowerShell
# source venv/bin/activate       # Mac / Linux

# 3. Installer les dépendances
pip install -r requirements.txt
pip install streamlit requests FlagEmbedding

# (Optionnel — pour utiliser un GPU NVIDIA CUDA au lieu du CPU)
# pip uninstall -y torch
# pip install torch --index-url https://download.pytorch.org/whl/cu124

# 4. Configurer les clés API
Copy-Item .env.example .env      # Mac/Linux : cp .env.example .env
# Ouvrir .env et renseigner GEMINI_API_KEY et/ou GROQ_API_KEY

# 5. Construire la base vectorielle ChromaDB locale (première fois uniquement)
python src/embedding/indexer.py --input data/processed/ --test

# 6. Lancer l'application web Streamlit
streamlit run app/main.py
```
Ouvrez ensuite **`http://localhost:8501`** dans votre navigateur.

---

## 🧪 Commandes de test

### 1. Vérifier `.env` et le nombre d'articles dans ChromaDB
```powershell
python -c "import os, chromadb; from dotenv import load_dotenv; load_dotenv(); print('GEMINI:', bool(os.getenv('GEMINI_API_KEY')), '| GROQ:', bool(os.getenv('GROQ_API_KEY'))); c = chromadb.PersistentClient(os.getenv('CHROMA_DB_PATH', './data/vectorstore')); print('Articles indexés:', c.get_collection('moroccan_law').count())"
```
> Résultat attendu : clés à `True` et `Articles indexés: 4520`.

### 2. Tester les Guardrails
```powershell
# Test unitaire rapide (FR + AR)
python src/guardrails/detector.py

# Évaluation sur le benchmark officiel (40 questions → attendu 100.00%)
python evaluation/evaluate_guardrails.py

# Évaluation de robustesse hors-sujet / droit étranger (16 questions → attendu 100.00%)
python evaluation/evaluate_guardrails_robustness.py
```

### 3. Tester le pipeline RAG en ligne de commande
```powershell
# Scénario intégré (1 question FR + 1 question AR)
python src/rag/pipeline.py
```
Tests ciblés :
```powershell
# Test FR
python -c "from src.rag.pipeline import RAGPipeline; rag = RAGPipeline(); r = rag.answer('Quelle est la durée du préavis de démission ?', langue='fr'); print(r['response']); print('Sources:', [(s['loi'], s['article']) for s in r['sources']])"

# Test AR
python -c "from src.rag.pipeline import RAGPipeline; rag = RAGPipeline(); r = rag.answer('ما هي شروط الزواج في مدونة الأسرة؟', langue='ar'); print(r['response'])"

# Test Guardrail via RAG
python -c "from src.rag.pipeline import RAGPipeline; rag = RAGPipeline(); r = rag.answer('Est-ce que je vais gagner mon procès ?', langue='fr'); print('guardrail_triggered:', r['guardrail_triggered']); print(r['response'])"
```

### 4. Rejouer toute la suite d'évaluation (génère `evaluation_summary.json`)
```powershell
python evaluation/evaluate_reranking_top20.py
python evaluation/evaluate_guardrails.py
python evaluation/evaluate_guardrails_robustness.py
python evaluation/evaluate_generation.py
python evaluation/evaluate_faithfulness.py
python evaluation/consolidate_results.py
```

---

## 👥 Organisation & Travaux restants

- **🔵 Duo 1 — Backend (`src/`) :**
  - [x] Indexation BGE-M3 + ChromaDB (`src/embedding/indexer.py`)
  - [x] RAG Pipeline + Guardrails (`src/rag/pipeline.py`, `src/guardrails/detector.py`)
  - [x] Intégrer **Strategy F** (Query Expansion + RRF + `BAAI/bge-reranker-v2-m3`) dans `src/rag/pipeline.py` (PR #7)
  - [x] Améliorer les **Guardrails** pour bloquer les questions hors-sujet et de droit étranger (PR #7)
- **🟣 Duo 2 — Frontend & Évaluation (`app/`, `evaluation/`) :**
  - [x] Interface Chat Streamlit bilingue FR/AR (`app/main.py`, `app/views/chat.py`)
  - [x] Benchmark 40 questions + scripts de métriques (`evaluation/`)
  - [ ] Relancer l'évaluation complète sur le pipeline intégré (`main`) et valider manuellement les annotations de fidélité
  - [ ] Connecter `app/views/dashboard.py` à `evaluation/results/evaluation_summary.json`
  - [ ] Ajouter `FlagEmbedding` et `requests` dans `requirements.txt`

---

## 🌿 Règles Git

- ❌ Ne jamais pusher directement sur `main` (passer par une branche + Pull Request)
- ❌ Ne jamais committer `.env`, `data/vectorstore/` ni `evaluation/results/*.json`
- ✅ Toujours faire `git pull origin main` avant de créer une nouvelle branche de travail

---

## 📄 Licence
MIT
