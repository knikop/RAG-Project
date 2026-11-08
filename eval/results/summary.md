# Evaluation results

## Retrieval

| run | date | embedder | chunk words | k | n | Hit Rate@k | MRR@k | Recall@k |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| retrieval-c450-20261108-1725 | 2026-11-08 | gemini:gemini-embedding-2:768 | 450 | 1 | 12 | 1.0 | 1.0 | 0.694 |
| retrieval-c450-20261108-1725 | 2026-11-08 | gemini:gemini-embedding-2:768 | 450 | 3 | 12 | 1.0 | 1.0 | 0.847 |
| retrieval-c450-20261108-1725 | 2026-11-08 | gemini:gemini-embedding-2:768 | 450 | 5 | 12 | 1.0 | 1.0 | 1.0 |
| retrieval-c450-20261108-1725 | 2026-11-08 | gemini:gemini-embedding-2:768 | 450 | 10 | 12 | 1.0 | 1.0 | 1.0 |
| retrieval-c450-20261108-1750 | 2026-11-08 | gemini:gemini-embedding-2:768 | 450 | 1 | 12 | 1.0 | 1.0 | 0.694 |
| retrieval-c450-20261108-1750 | 2026-11-08 | gemini:gemini-embedding-2:768 | 450 | 3 | 12 | 1.0 | 1.0 | 0.847 |
| retrieval-c450-20261108-1750 | 2026-11-08 | gemini:gemini-embedding-2:768 | 450 | 5 | 12 | 1.0 | 1.0 | 1.0 |
| retrieval-c450-20261108-1750 | 2026-11-08 | gemini:gemini-embedding-2:768 | 450 | 10 | 12 | 1.0 | 1.0 | 1.0 |

## Full RAG

| run | date | model | chunk words | k | n | Hit@k | MRR | Faithfulness /5 | Relevance /5 | Correctness /5 | Latency ms | Tokens |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| k5-c450-gemini-3.5-flash-lite-20261108-1753 | 2026-11-08 | gemini-3.5-flash-lite | 450 | 5 | 3 | 1.0 | 1.0 | 5 | 5 | 5 | 1709.233 | 3563 |
| k5-c450-gemini-3.5-flash-lite-20261108-1810 | 2026-11-08 | gemini-3.5-flash-lite | 450 | 5 | 15 (judged 14) | 1.0 | 1.0 | 5 | 5 | 4.857 | 1799.96 | 7528.2 |
| k5-c450-gemini-3.5-flash-lite-20261108-1820 | 2026-11-08 | gemini-3.5-flash-lite | 450 | 5 | 15 | 1.0 | 1.0 | 5 | 5 | 5 | 4679.633 | 7524.667 |
