# GramJob AI – India-Wide Job Matching Engine

AI/ML job-matching module for **GramJob – Smart Village Employment and Livelihood Assistance System**.

## Project Structure

```text
gramjob-ai/
├── data/
│   ├── raw/          # Downloaded public datasets (unmodified)
│   ├── processed/    # Cleaned, normalized datasets & train/val/test splits
│   └── synthetic/    # Clearly labelled synthetic records for rural/informal gaps
├── models/           # Saved models, embeddings, and skill taxonomies
├── notebooks/        # Optional Google Colab notebooks
├── src/
│   ├── preprocessing/# Data cleaning, schema mapping, and normalization
│   ├── skills/       # Multilingual & language-independent skill taxonomy
│   ├── matching/     # Hybrid explainable matching engine
│   ├── training/     # ML ranker training pipelines
│   ├── evaluation/   # Precision@5, Recall@5, NDCG@5 evaluation
│   └── api/          # FastAPI service & modular storage layer
├── tests/            # Unit & integration tests
├── requirements.txt
└── README.md
```

## Development Phases

- [x] **Phase 1**: Environment setup and dataset inspection *(in progress)*
- [ ] **Phase 2**: Dataset preprocessing and skill standardisation
- [ ] **Phase 3**: Initial job-matching algorithm
- [ ] **Phase 4**: Machine-learning ranking model
- [ ] **Phase 5**: Model evaluation and testing
- [ ] **Phase 6**: FastAPI integration
- [ ] **Phase 7**: Documentation and integration instructions
