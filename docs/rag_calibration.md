# Retrieval threshold calibration

Embedding model `BAAI/bge-small-en-v1.5`, cosine similarity (1 - distance), top-1 score per question, run against
the ingested 50-chunk index (`tests/rag_questions.py`).

| Answerable question (10) | top-1 score |
|---|---|
| annual leave days | 0.857 |
| sick days | 0.806 |
| carry-forward | 0.860 |
| min password length | 0.789 |
| working hours | 0.823 |
| VPN won't connect | 0.866 |
| stolen laptop | 0.713 |
| phishing email | 0.752 |
| work from home on Fridays | 0.688 |
| reset password | 0.767 |

| Unanswerable question | top-1 score |
|---|---|
| salary band | 0.557 |
| stock options | 0.601 |
| office parking | 0.545 |
| free cafeteria lunch | 0.520 |
| capital of France | 0.392 |

All ten answerable questions retrieved the correct document at rank 1. Lowest answerable score is 0.688 and highest
unanswerable score is 0.601, so `RETRIEVAL_MIN_SCORE=0.65` separates the two sets with a margin on both sides.
Caveat: this is a small set; the threshold is a first filter, and the generation step is also instructed to say the
documents are insufficient when the context does not support an answer. Re-calibrate if documents or the embedding
model change.
