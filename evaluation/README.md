# Évaluation du Moroccan Legal Chatbot

## Responsable

Youssef Ouaboud (DEV D) : benchmark, évaluation du système RAG et analyse des performances.

## Benchmark

Le benchmark contient 40 questions réparties entre le français et l'arabe :

- 32 questions dans le périmètre juridique.
- 8 questions hors périmètre.
- 3 domaines : Code du Travail, Moudawana et DOC.

Fichier utilisé : `questions/benchmark_final.json`.

## Stratégie retenue

Après avoir testé plusieurs méthodes de retrieval, nous avons retenu la stratégie F avec la configuration suivante :

- Embedding : BAAI/bge-m3.
- Query Expansion : 3 reformulations.
- Retrieval : 20 candidats par requête.
- Weighted RRF : K = 60.
- Poids de la question originale : 2.
- Poids des reformulations : 1.
- Reranker : BAAI/bge-reranker-v2-m3.
- Nombre maximum de candidats au reranking : 40.
- Contexte final : 3 articles.

## Résultats

Les premières expérimentations ont permis de sélectionner la stratégie F. Après son intégration au backend, une évaluation complète du pipeline a été réalisée le 19 décembre 2026 sur le commit `d938d89`.

| Métrique | Évaluation initiale | Système intégré |
|---|---:|---:|
| Recall@1 | 87,50 % | 87,50 % |
| Recall@3 | 100 % | 100 % |
| Exactitude des guardrails | 100 % | 100 % |
| Robustesse des guardrails | 43,75 % | 93,75 % |
| Taux de génération réussie | 100 % | 100 % |
| Fidélité préliminaire | 87,50 % | 78,13 % |
| Couverture des citations attendues | 100 % | 100 % |
| Couverture des réponses de référence | 96,88 % | 96,88 % |
| Temps moyen de réponse | Non mesuré | 4,784 s |

Les deux évaluations utilisent des protocoles différents. L'évaluation finale recherche les articles dans les trois codes juridiques, sans filtrage préalable par la loi attendue. Le dernier test de robustesse contient également 16 nouvelles questions.

## Observations

- Les 32 questions juridiques ont obtenu une réponse.
- Les 8 questions hors périmètre du benchmark ont été refusées.
- L'article 231 du DOC a été retrouvé dans le Top 3 pour les questions en français et en arabe.
- Le nouveau test de robustesse a donné 15 bonnes classifications sur 16.
- Le mécanisme de secours vers Groq a permis de poursuivre l'évaluation lors des dépassements du quota Gemini.
- Aucune erreur technique finale n'a été enregistrée.

La revue préliminaire des réponses a identifié quelques imprécisions et interprétations non suffisamment justifiées par les sources. Les annotations de fidélité, réalisées avec l'assistance de l'IA, restent à valider humainement.

## Exécution

Depuis la racine du projet, avec l'environnement virtuel activé, les clés API configurées et ChromaDB indexé.

### Évaluations initiales

```powershell
python evaluation/evaluate_reranking_top20.py
python evaluation/evaluate_guardrails.py
python evaluation/evaluate_guardrails_robustness.py
python evaluation/evaluate_generation.py
```

### Évaluation du pipeline intégré

```powershell
python evaluation/evaluate_end_to_end.py
```

### Consolidation des résultats enregistrés

```powershell
python evaluation/finalize_end_to_end.py
```

Le script de consolidation finale utilise les résultats enregistrés le 19 décembre 2026. Les annotations doivent être réévaluées si les réponses sont régénérées.

## Résultats pour le dashboard

Le fichier `evaluation_summary_final.json` contient les métriques issues de l'évaluation finale. Il est destiné à l'intégration dans le dashboard Streamlit.

Les résultats détaillés sont conservés dans `evaluation/results/` et transmis séparément aux membres de l'équipe.

## Limites

- Le benchmark a été utilisé pendant le développement et l'optimisation du retrieval.
- Les tests de robustesse restent limités en nombre de questions.
- Une réponse générée avec succès n'est pas nécessairement correcte sur le plan juridique.
- Les annotations de fidélité nécessitent une validation humaine.
- Une évaluation du retrieval sur de nouvelles questions indépendantes reste recommandée.

## Travaux restants

- Validation humaine des annotations de fidélité.
- Intégration des métriques dans le dashboard.
- Tests finaux de l'application complète avec l'équipe.