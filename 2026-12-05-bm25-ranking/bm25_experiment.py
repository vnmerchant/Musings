#!/usr/bin/env python3
"""
BM25 prototype and ablation vs TF-IDF on a tiny synthetic corpus.
Inspired by the tweet explaining BM25 components.
"""
import math
from collections import Counter
import json
import matplotlib.pyplot as plt
import numpy as np

# Tiny corpus of short documents about IR / search topics
documents = [
    "bm25 ranking function improves on tf idf with saturation and length normalization",
    "term frequency saturation prevents keyword stuffing in search ranking",
    "document length normalization favors concise relevant documents over long ones",
    "okapi bm25 uses parameters k1 and b for tuning relevance scores",
    "inverse document frequency rewards rare terms that discriminate well",
    "tf idf multiplies term frequency by inverse document frequency linearly",
    "long documents accumulate higher scores without length penalty in basic tf idf",
    "search engines use bm25 by default in lucene elasticsearch and others",
    "probabilistic retrieval models like bm25 estimate relevance probability",
    "bag of words models ignore term order and proximity in documents"
]
queries = [
    "bm25 ranking",
    "term frequency saturation",
    "document length",
    "k1 b parameters"
]

def tokenize(text):
    return text.lower().split()

# Preprocess
tokenized_docs = [tokenize(d) for d in documents]
doc_lens = [len(d) for d in tokenized_docs]
avgdl = sum(doc_lens) / len(doc_lens)
N = len(documents)

# Document frequencies
df = Counter()
for doc in tokenized_docs:
    for term in set(doc):
        df[term] += 1

def idf(term):
    n_qi = df.get(term, 0)
    return math.log(1 + (N - n_qi + 0.5) / (n_qi + 0.5))

def tf_idf_score(query_terms, doc_tokens, doc_len):
    score = 0.0
    tf = Counter(doc_tokens)
    for term in query_terms:
        if term in tf:
            # Simple TF-IDF: raw TF * IDF (no length norm)
            score += tf[term] * idf(term)
    return score

def bm25_score(query_terms, doc_tokens, doc_len, k1=1.5, b=0.75):
    score = 0.0
    tf = Counter(doc_tokens)
    for term in query_terms:
        if term in tf:
            f = tf[term]
            idf_val = idf(term)
            denom = f + k1 * (1 - b + b * (doc_len / avgdl))
            score += idf_val * (f * (k1 + 1)) / denom
    return score

# Results for default params
results = []
for qi, q in enumerate(queries):
    q_terms = tokenize(q)
    for di, doc in enumerate(tokenized_docs):
        tfidf = tf_idf_score(q_terms, doc, doc_lens[di])
        bm25 = bm25_score(q_terms, doc, doc_lens[di])
        results.append({
            "query": q,
            "doc_id": di,
            "doc_preview": documents[di][:50] + "...",
            "tfidf": round(tfidf, 3),
            "bm25": round(bm25, 3)
        })

# Ablation on k1 for fixed query "bm25 ranking" and a document with high TF
ablation_k1 = []
test_doc = tokenized_docs[0]  # has "bm25" etc.
test_len = doc_lens[0]
q_terms = tokenize("bm25 ranking")
for k1 in [0.5, 1.2, 1.5, 2.0, 5.0]:
    s = bm25_score(q_terms, test_doc, test_len, k1=k1, b=0.75)
    ablation_k1.append({"k1": k1, "score": round(s, 3)})

# Ablation on b for length effect: compare short vs long doc
short_doc = tokenized_docs[3]  # shorter
long_doc = tokenized_docs[6]   # longer
ablation_b = []
for b in [0.0, 0.25, 0.5, 0.75, 1.0]:
    s_short = bm25_score(q_terms, short_doc, len(short_doc), k1=1.5, b=b)
    s_long = bm25_score(q_terms, long_doc, len(long_doc), k1=1.5, b=b)
    ablation_b.append({"b": b, "short_score": round(s_short, 3), "long_score": round(s_long, 3)})

output = {
    "corpus_size": N,
    "avgdl": round(avgdl, 2),
    "sample_results": results[:12],  # first few
    "k1_ablation": ablation_k1,
    "b_ablation": ablation_b,
    "notes": "Default k1=1.5 b=0.75. Higher k1 reduces saturation (more like raw TF). Higher b stronger length penalty."
}
print(json.dumps(output, indent=2))

# Save full results
with open("results.json", "w") as f:
    json.dump({"all_results": results, "ablations": {"k1": ablation_k1, "b": ablation_b}}, f, indent=2)

# Plot ablation
fig, axes = plt.subplots(1, 2, figsize=(10, 4))
ks = [a["k1"] for a in ablation_k1]
ss = [a["score"] for a in ablation_k1]
axes[0].plot(ks, ss, marker='o')
axes[0].set_title("BM25 score vs k1 (fixed b=0.75)")
axes[0].set_xlabel("k1")
axes[0].set_ylabel("Score")
axes[0].grid(True)

bs = [a["b"] for a in ablation_b]
shorts = [a["short_score"] for a in ablation_b]
longs = [a["long_score"] for a in ablation_b]
axes[1].plot(bs, shorts, marker='o', label="short doc")
axes[1].plot(bs, longs, marker='s', label="long doc")
axes[1].set_title("BM25 short vs long doc vs b (k1=1.5)")
axes[1].set_xlabel("b")
axes[1].set_ylabel("Score")
axes[1].legend()
axes[1].grid(True)
plt.tight_layout()
plt.savefig("bm25_ablation.png", dpi=150)
print("Saved bm25_ablation.png and results.json")
