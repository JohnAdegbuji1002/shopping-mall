"""
Hybrid search engine: BM25 (keyword) + LSA (semantic) fused with Reciprocal
Rank Fusion, plus structured filters, facet counts, sorting, pagination, and
autocomplete. Loads products from SQLite and builds the indices in memory at
startup (a couple of seconds for 5k products).

SWAPPING IN REAL EMBEDDINGS
---------------------------
The semantic path uses LSA (TruncatedSVD over TF-IDF) so the project runs fully
offline with no API keys. To upgrade quality, replace ONLY the SemanticIndex
class with an embedding model -- everything else (BM25, filters, facets, RRF)
stays identical. A sentence-transformers version is included, commented out,
at the bottom of this file.
"""

from __future__ import annotations
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import (
    CountVectorizer, TfidfVectorizer, ENGLISH_STOP_WORDS,
)
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize

DB_PATH = Path(__file__).parent / "shop.db"


# --------------------------------------------------------------------------- #
# Keyword path: BM25
# --------------------------------------------------------------------------- #
class BM25Index:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.vectorizer = CountVectorizer(lowercase=True, token_pattern=r"[a-z0-9]+")

    def fit(self, corpus: list[str]) -> "BM25Index":
        tf = self.vectorizer.fit_transform(corpus).astype(np.float32)
        self.doc_len = np.asarray(tf.sum(axis=1)).ravel()
        self.avgdl = float(self.doc_len.mean())
        n_docs = tf.shape[0]
        df_t = np.asarray((tf > 0).sum(axis=0)).ravel()
        self.idf = np.log(1 + (n_docs - df_t + 0.5) / (df_t + 0.5)).astype(np.float32)
        self.tf_csc = tf.tocsc()
        self.n_docs = n_docs
        return self

    def score(self, query: str) -> np.ndarray:
        terms = self.vectorizer.build_analyzer()(query)
        vocab = self.vectorizer.vocabulary_
        cols = [vocab[t] for t in terms if t in vocab]
        scores = np.zeros(self.n_docs, dtype=np.float32)
        if not cols:
            return scores
        denom_len = self.k1 * (1 - self.b + self.b * self.doc_len / self.avgdl)
        for j in cols:
            col = self.tf_csc[:, j]
            rows, tf = col.indices, col.data
            scores[rows] += self.idf[j] * (tf * (self.k1 + 1)) / (tf + denom_len[rows])
        return scores

    def content_presence(self, query: str) -> np.ndarray:
        """Boolean per-doc: does the doc contain any *content* query word
        (stopwords excluded)? Used to tell a genuine keyword match from an
        incidental stopword overlap."""
        terms = self.vectorizer.build_analyzer()(query)
        vocab = self.vectorizer.vocabulary_
        cols = [vocab[t] for t in terms
                if t in vocab and t not in ENGLISH_STOP_WORDS]
        present = np.zeros(self.n_docs, dtype=bool)
        for j in cols:
            present[self.tf_csc[:, j].indices] = True
        return present


# --------------------------------------------------------------------------- #
# Semantic path: LSA  (swap this class for embeddings -- see bottom of file)
# --------------------------------------------------------------------------- #
class SemanticIndex:
    def __init__(self, n_components: int = 200):
        self.tfidf = TfidfVectorizer(
            lowercase=True, token_pattern=r"[a-z0-9]+", stop_words="english",
            ngram_range=(1, 2), min_df=2, sublinear_tf=True,
        )
        self.svd = TruncatedSVD(n_components=n_components, random_state=0)

    def fit(self, corpus: list[str]) -> "SemanticIndex":
        X = self.tfidf.fit_transform(corpus)
        self.doc_vecs = normalize(self.svd.fit_transform(X)).astype(np.float32)
        return self

    def score(self, query: str) -> np.ndarray:
        q = normalize(self.svd.transform(self.tfidf.transform([query]))).astype(np.float32)
        return (self.doc_vecs @ q.T).ravel()


# --------------------------------------------------------------------------- #
# Fusion
# --------------------------------------------------------------------------- #
def rrf(rank_lists: list[np.ndarray], k: int = 60) -> dict[int, float]:
    fused: dict[int, float] = {}
    for ranking in rank_lists:
        for rank, doc in enumerate(ranking):
            fused[doc] = fused.get(doc, 0.0) + 1.0 / (k + rank + 1)
    return fused


# --------------------------------------------------------------------------- #
# Engine
# --------------------------------------------------------------------------- #
class HybridSearch:
    SEM_THRESHOLD = 0.2   # minimum cosine similarity for a no-keyword-overlap hit

    def __init__(self, db_path: Path = DB_PATH):
        conn = sqlite3.connect(db_path)
        self.df = pd.read_sql("SELECT * FROM products", conn).reset_index(drop=True)
        conn.close()
        corpus = self.df["search_text"].fillna("").tolist()
        self.bm25 = BM25Index().fit(corpus)
        self.semantic = SemanticIndex().fit(corpus)
        self._name_lower = self.df["name"].str.lower()

    # -- helpers -----------------------------------------------------------
    def _row_to_dict(self, i: int, matched=None) -> dict:
        r = self.df.iloc[i]
        return {
            "product_id": int(r["product_id"]),
            "name": r["name"],
            "brand": r["brand"],
            "price": float(r["price"]),
            "category": r["category"],
            "subcategory": r["subcategory"],
            "description": r["description"],
            "image_url": r["image_url"],
            "matched_via": matched,
        }

    def _query_candidates(self, query: str):
        """Return (kw_scores, sm_scores, base_mask). base_mask marks docs that
        match the text query at all; for an empty query every doc matches."""
        if not query.strip():
            n = len(self.df)
            return None, None, np.ones(n, dtype=bool)
        kw = self.bm25.score(query)
        sm = self.semantic.score(query)
        base = kw > 0
        # include semantic matches with no lexical overlap, but only when the
        # similarity is real -- this keeps gibberish (sim ~ 0) from matching.
        strong_sm = np.flatnonzero(sm >= self.SEM_THRESHOLD)
        strong_sm = strong_sm[np.argsort(-sm[strong_sm])][:200]
        base[strong_sm] = True
        return kw, sm, base

    # -- public API --------------------------------------------------------
    def search(self, query="", category=None, brand=None, price_min=None,
               price_max=None, sort="relevance", page=1, page_size=24):
        kw, sm, base = self._query_candidates(query)

        price = self.df["price"].values
        cats = self.df["category"].values
        brands = self.df["brand"].values

        # mask for faceting: query match + price, but NOT category/brand yet
        facet_mask = base.copy()
        if price_min is not None:
            facet_mask &= price >= price_min
        if price_max is not None:
            facet_mask &= price <= price_max

        # category facet counts respect everything except the chosen category
        cat_mask = facet_mask & ((brands == brand) if brand else True)
        category_facets = (
            pd.Series(cats[cat_mask]).value_counts().to_dict() if cat_mask.any() else {}
        )
        # brand facet counts respect everything except the chosen brand
        brand_mask = facet_mask & ((cats == category) if category else True)
        brand_counts = pd.Series(brands[brand_mask]).value_counts()
        brand_facets = brand_counts.head(20).to_dict()

        # final result mask applies the chosen category + brand too
        result_mask = facet_mask.copy()
        if category:
            result_mask &= cats == category
        if brand:
            result_mask &= brands == brand
        idx = np.flatnonzero(result_mask)

        if idx.size == 0:
            return {"total": 0, "page": page, "page_size": page_size,
                    "results": [], "facets": {"categories": category_facets,
                                              "brands": brand_facets},
                    "suggestion": self._did_you_mean(query)}

        # ordering
        has_query = bool(query.strip())
        if sort == "price_asc":
            ordered = idx[np.argsort(price[idx], kind="stable")]
        elif sort == "price_desc":
            ordered = idx[np.argsort(-price[idx], kind="stable")]
        elif has_query:
            kw_rank = idx[np.argsort(-kw[idx])][:400]
            sm_rank = idx[np.argsort(-sm[idx])][:400]
            fused = rrf([kw_rank, sm_rank])
            ordered = np.array(sorted(fused, key=fused.get, reverse=True))
        else:  # browse: cheapest-first is a sensible default
            ordered = idx[np.argsort(price[idx], kind="stable")]

        total = len(ordered)
        start = (page - 1) * page_size
        page_idx = ordered[start:start + page_size]

        kw_present = self.bm25.content_presence(query) if has_query else None

        def badge(i):
            if not has_query:
                return None
            kw_hit = bool(kw_present[i])               # shares a content word
            sm_hit = sm[i] >= self.SEM_THRESHOLD       # close in meaning
            return "both" if kw_hit and sm_hit else "keyword" if kw_hit else "semantic"

        results = [self._row_to_dict(int(i), badge(int(i))) for i in page_idx]

        return {
            "total": int(total), "page": page, "page_size": page_size,
            "results": results,
            "facets": {"categories": category_facets, "brands": brand_facets},
            "suggestion": None,
        }

    def get_product(self, product_id: int):
        hit = self.df[self.df["product_id"] == product_id]
        if hit.empty:
            return None
        return self._row_to_dict(int(hit.index[0]))

    def suggest(self, prefix: str, limit: int = 8):
        """Substring-on-name autocomplete so partial words ('blueto', 'headph')
        complete. Complete tokens are additionally ranked by BM25 so a full-word
        query like 'wireless head' surfaces the most relevant names first."""
        p = prefix.strip().lower()
        if len(p) < 2:
            return []
        hits = np.flatnonzero(self._name_lower.str.contains(p, regex=False).values)
        if hits.size == 0:
            return []
        scores = self.bm25.score(p)                 # 0 for a partial last token
        order = hits[np.argsort(-scores[hits], kind="stable")]
        out, seen = [], set()
        for i in order:
            name = self.df.iloc[int(i)]["name"]
            key = name.lower()
            if key not in seen:
                seen.add(key)
                out.append(name)
            if len(out) >= limit:
                break
        return out

    def _did_you_mean(self, query: str):
        """Cheap recovery for zero-result queries: drop the rarest token and see
        if the remaining terms match anything."""
        toks = self.bm25.vectorizer.build_analyzer()(query)
        if len(toks) < 2:
            return None
        vocab = self.bm25.vectorizer.vocabulary_
        known = [t for t in toks if t in vocab]
        if known and len(known) < len(toks):
            return " ".join(known)
        return None


_engine: HybridSearch | None = None


def get_engine() -> HybridSearch:
    global _engine
    if _engine is None:
        _engine = HybridSearch()
    return _engine


# --------------------------------------------------------------------------- #
# PRODUCTION SWAP: real embeddings instead of LSA.
# Install sentence-transformers, then replace SemanticIndex above with this.
# --------------------------------------------------------------------------- #
#
# from sentence_transformers import SentenceTransformer
#
# class SemanticIndex:
#     def __init__(self, model_name="BAAI/bge-small-en-v1.5"):
#         self.model = SentenceTransformer(model_name)
#
#     def fit(self, corpus):
#         self.doc_vecs = self.model.encode(
#             corpus, normalize_embeddings=True, show_progress_bar=True
#         ).astype("float32")
#         return self
#
#     def score(self, query):
#         q = self.model.encode([query], normalize_embeddings=True).astype("float32")
#         return (self.doc_vecs @ q.T).ravel()
