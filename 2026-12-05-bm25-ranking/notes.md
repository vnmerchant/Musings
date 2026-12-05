# BM25 Ranking Experiment (2026-12-05)

## Source tweet
https://x.com/abhi1thakur/status/1990737114611302560
"Explaining BM25 in one post. BM25: How relevant is this document to this query?
3 parts: IDF, TF, Length normalization. Parameters: k (token frequency penalization), b (document length penalization)"

Image diagram matches Wikipedia formula closely.

## Formula (sourced)
From Wikipedia Okapi BM25:

\[
\text{score}(D, Q) = \sum_{i=1}^{n} \text{IDF}(q_i) \cdot \frac{f(q_i, D) \cdot (k_1 + 1)}{f(q_i, D) + k_1 \cdot (1 - b + b \cdot \frac{|D|}{\text{avgdl}})}
\]

\[
\text{IDF}(q_i) = \ln\left(1 + \frac{N - n(q_i) + 0.5}{n(q_i) + 0.5}\right)
\]

Typical defaults: \( k_1 \in [1.2, 2.0] \), \( b = 0.75 \).

Source: https://en.wikipedia.org/wiki/Okapi_BM25

## Why better than raw TF-IDF
- TF saturation: repeated terms have diminishing returns (controlled by k1). Prevents keyword stuffing.
- Length normalization: long docs not automatically favored (controlled by b). Short focused docs compete better.

Sources:
- https://olafuraron.is/blog/bm25vstfidf/
- https://parallel.ai/learn/lexical-search
- https://en.wikipedia.org/wiki/Okapi_BM25

## Prototype results
Tiny synthetic corpus of 10 short IR-related docs (avgdl ≈ 10.3).

Implemented pure Python BM25 and simple TF*IDF.

Default k1=1.5, b=0.75.

Example scores for query "bm25 ranking" (higher = more relevant):

| Doc preview | TF-IDF | BM25 |
|-------------|--------|------|
| bm25 ranking function improves... | 2.375 | 2.211 |
| okapi bm25 uses parameters k1... | 0.894 | 0.867 |
| search engines use bm25 by default... | 0.894 | 0.867 |
| probabilistic retrieval models like bm25... | 0.894 | 0.994 |

## Ablations
**k1 effect** (on a doc with the terms, b=0.75): higher k1 → slightly lower saturated score (less aggressive saturation / more linear TF).

**b effect** (same TF=1 for term "ranking" in short len=3 vs long len=23 doc):

| b | short score | long score |
|---|-------------|------------|
| 0.0 | 1.482 | 1.482 |
| 0.25 | 1.658 | 1.250 |
| 0.5 | 1.882 | 1.082 |
| 0.75 | 2.175 | 0.953 |
| 1.0 | 2.578 | 0.852 |

Higher b strongly favors shorter documents when term frequency is equal.

Visual: bm25_ablation.png (local experiment artifact)

## Insights
- BM25's saturation and length norm make rankings more robust on variable-length corpora.
- Defaults work well; tune k1/b on held-out relevance judgments for production.
- Still bag-of-words; modern systems combine with dense embeddings / hybrid search.
- Easy to implement from first principles; used in Lucene, Elasticsearch, etc.

## Code
See bm25_experiment.py (self-contained, no external IR libs).
