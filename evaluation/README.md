
# Evaluation du Moroccan Legal Chatbot

## Responsable

DEV D - Evaluation et Benchmark.

## Benchmark

- 40 questions au total.
- 32 questions in-scope.
- 8 questions hors périmètre.
- Evaluation bilingue français et arabe.

Le benchmark final est `questions/benchmark_final.json`.

## Configuration retenue

Strategy F :

- Embedding : BAAI/bge-m3
- Query Expansion : 3 reformulations
- Retrieval : 20 candidats par requête
- RRF K : 60
- Poids de la question originale : 2
- Poids des reformulations : 1
- Reranker : BAAI/bge-reranker-v2-m3
- Candidats maximum pour le reranking : 40
- Contexte final : 3 articles

## Résultats

| Métrique | Résultat |
|---|---:|
| Recall@1 | 87.50% |
| Recall@3 | 100.00% |
| Recall@5 | 100.00% |
| Recall@10 | 100.00% |
| Guardrails - Benchmark officiel | 100.00% |
| Guardrails - Robustesse | 43.75% |
| Generation Success Rate | 100.00% |
| Faithfulness stricte préliminaire | 87.50% |
| Expected Citation Coverage | 100.00% |
| Reference Answer Coverage | 96.88% |

## Exécution

Depuis la racine du projet, avec l'environnement
virtuel activé et ChromaDB correctement indexé :

```powershell
python evaluation/evaluate_reranking_top20.py
python evaluation/evaluate_guardrails.py
python evaluation/evaluate_guardrails_robustness.py
python evaluation/evaluate_generation.py
```

Le script evaluate_faithfulness.py enregistre les
annotations de la revue qualitative des réponses
actuellement évaluées. Ces annotations doivent être
revues si les réponses sont régénérées.

```powershell
python evaluation/evaluate_faithfulness.py
python evaluation/consolidate_results.py
```

## Résultats pour le Dashboard

Le fichier consolidé est :

evaluation/results/evaluation_summary.json

Il est destiné à DEV C pour le dashboard.

Les résultats JSON sont ignorés par Git selon la
configuration actuelle du projet et doivent être
générés ou transmis séparément.

## Limites méthodologiques

- Les paramètres de retrieval ont été optimisés
  sur le benchmark de développement.
- Les évaluations utilisent les filtres de loi et
  de langue connus.
- Le test de robustesse est un test ciblé sur
  les limites du détecteur.
- Les annotations de fidélité sont préliminaires,
  assistées par IA et à valider humainement.
- La couverture des références attendues ne garantit
  pas l'exactitude juridique complète des réponses.
- Une validation indépendante du pipeline intégré
  reste nécessaire.

## Travaux restants

- Intégration de Strategy F par DEV B.
- Amélioration des guardrails par DEV B.
- Validation humaine des annotations.
- Intégration des métriques au dashboard par DEV C.
- Evaluation finale sur des questions indépendantes.
