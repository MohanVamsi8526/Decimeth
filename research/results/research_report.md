# Decimeth V2.0 Research Results

## Hybrid Engineering Impact Ranking

Generated: 2026-12-16T06:52:39.103484+00:00

## 1. Experimental Dataset

- Total Cases: 2
- Successful Cases: 2
- Failed Cases: 0

## 2. Comparative Benchmark

Status: completed

| Method | Cases | Precision | Recall | F1 | MRR | MAP | nDCG | Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 2 | 0.4222 | 0.9000 | 0.5714 | 0.6666 | 0.4868 | 0.6762 | 0.0065 |
| Dense | 2 | 0.2500 | 0.5750 | 0.3477 | 0.7500 | 0.3035 | 0.4992 | 0.0486 |
| Hybrid | 2 | 0.3500 | 0.7750 | 0.4809 | 0.7500 | 0.4788 | 0.6644 | 0.0448 |
| GraphBaseline | 2 | 0.4500 | 1.0000 | 0.6190 | 0.7500 | 0.6380 | 0.8009 | 0.0455 |
| HEIR | 2 | 0.3500 | 0.7750 | 0.4809 | 0.7500 | 0.5017 | 0.6763 | 0.0460 |

## 3. Ablation Study

Status: completed

| Method | Cases | Precision | Recall | F1 | MRR | MAP | nDCG | Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Full_HEIR | 2 | 0.4500 | 1.0000 | 0.6190 | 1.0000 | 0.6589 | 0.8467 | 0.0604 |
| Without_Static | 2 | 0.4500 | 1.0000 | 0.6190 | 1.0000 | 0.6553 | 0.8458 | 0.0603 |
| Without_Dependency | 2 | 0.3500 | 0.8000 | 0.4857 | 0.7500 | 0.4639 | 0.6545 | 0.0601 |
| Retrieval_Only | 2 | 0.2500 | 0.5750 | 0.3477 | 0.7500 | 0.4202 | 0.5752 | 0.0604 |
| Dependency_Only | 2 | 0.4000 | 0.9000 | 0.5524 | 1.0000 | 0.6083 | 0.7959 | 0.0600 |

## 4. Component Effects

Differences are calculated as Full HEIR minus the alternative configuration.

| Configuration | Precision Difference | Recall Difference | F1 Difference | nDCG Difference |
|---|---:|---:|---:|---:|
| Without_Static | 0.0000 | 0.0000 | 0.0000 | 0.0009 |
| Without_Dependency | 0.1000 | 0.2000 | 0.1333 | 0.1922 |
| Retrieval_Only | 0.2000 | 0.4250 | 0.2713 | 0.2715 |
| Dependency_Only | 0.0500 | 0.1000 | 0.0666 | 0.0508 |

## 5. Experimental Configuration

```json
{
    "retrieval_k": 20,
    "evaluation_k": 10,
    "dependency_depth": 2,
    "ranking_weights": {
        "retrieval": 0.5,
        "dependency": 0.35,
        "static": 0.15
    },
    "methods": [
        "BM25",
        "Dense",
        "Hybrid",
        "GraphBaseline",
        "HEIR"
    ],
    "aggregation": "macro_average"
}
```

## 6. Failed Cases

### Benchmark: 0 failures
### Ablation: 0 failures

## 7. Research Limitations

- Historical changed files are silver-standard labels.
- Only indexable existing files are evaluated.
- Excluded reference files are recorded per case.
- The initial dataset is a pilot experiment.
- HEIR weights are heuristic.
- GraphBaseline uses hybrid retrieval seeds.
- All methods share the same parsed decision.
- Method latency excludes shared preparation.
- Graph and HEIR latency include shared hybrid retrieval time.
- Results do not establish statistical superiority.
- Initial pilot dataset is small.
- Reference labels are silver-standard.
- Ranking weights are heuristic.
- Dependency-only still requires retrieval seeds.
- Disabled components are removed from ranking eligibility where applicable.
- The ranker still computes all signals, so latency does not measure computational savings from removing components.
- Positive differences favor Full HEIR.
- Negative differences favor the alternative configuration.
- Results do not establish statistical significance.

## 8. Interpretation

These results represent an initial pilot experiment.
They must not be interpreted as proof of statistical superiority.
Historical changed-file references require manual validation.
A larger and more diverse dataset is required before publication.