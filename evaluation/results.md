# Evaluation results

Questions: 46 in total, 36 that the papers can answer and 10 that they cannot. Papers: 3. Both systems use the same papers, the same database and the same Gemini model.

## 1. Retrieval (is the right page among the first results?)

| Search | Hit@1 | Hit@5 | MRR |
|---|---|---|---|
| Dense search only (baseline) | 39% (14/36) | 83% (30/36) | 0.57 |
| Hybrid search (PaperLens-AI) | 67% (24/36) | 81% (29/36) | 0.718 |

## 2. Answers to questions that the papers can answer

| System | Correct | Partly correct | Wrong | Refused | Wrong among answered |
|---|---|---|---|---|---|
| Baseline RAG | 72% (26/36) | 6% (2/36) | 14% (5/36) | 8% (3/36) | 15% (5/33) |
| PaperLens-AI | 72% (26/36) | 0% (0/36) | 14% (5/36) | 14% (5/36) | 16% (5/31) |

## 3. Questions that the papers cannot answer (refusing is the right behaviour)

| System | Refused (good) | Answered anyway (bad) |
|---|---|---|
| Baseline RAG | 100% (10/10) | 0% (0/10) |
| PaperLens-AI | 100% (10/10) | 0% (0/10) |

## 4. Citations (right paper and right pages)

| System | Average precision | Answers with at least one right citation |
|---|---|---|
| Baseline RAG | 0.61 | 76% (25/33) |
| PaperLens-AI | 0.51 | 77% (24/31) |

## 5. Cost per question

| System | Average seconds | Average tokens |
|---|---|---|
| Baseline RAG | 2.41 | 1403.2 |
| PaperLens-AI | 4.73 | 3494.52 |

Average number of statements removed by the verification, per answered question: 0.0

## 6. Hand check of the automatic judge

Checked by hand: 10 answers of PaperLens-AI.

- Questions whose reference answer was right: 100% (10/10)
- Judge agrees with the human verdict: 60% (6/10)
- Judge and human agree on correct vs not correct: 70% (7/10)

## How to read this

- The questions were written by an LLM from passages of the papers and the answers were graded by an LLM. Both steps can make mistakes, and generated questions tend to share words with their passage, which can make retrieval look easier than it is.
- The numbers come from a small set of questions, so a difference of a few percent is not meaningful.
