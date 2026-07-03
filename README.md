# Ampere — hybrid-search storefront

A shopping site for a 5,000-product electronics catalog, with **hybrid search**
(keyword BM25 + semantic, fused with Reciprocal Rank Fusion) and structured
filtering, faceting, autocomplete, and a cart.

- **Frontend** — React + Vite (hand-rolled design system, no UI framework)
- **Backend** — FastAPI
- **Database** — SQLite
- **Search** — BM25 + LSA fused with RRF; runs fully offline, no API keys

Each product card shows a badge for *how* it was found — `keyword`, `semantic`,
or `both` — so you can see the two retrieval paths at work.

---

## Prerequisites

- Python 3.10+
- Node.js 18+

## 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python ingest.py            # builds shop.db from data/products_catalog.csv
uvicorn main:app --reload --port 8000
```

The API is now on `http://localhost:8000` (interactive docs at `/docs`).
Building the search indices at startup takes a couple of seconds.

## 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` to the backend on port 8000,
so no CORS setup is needed in development.

---

## What to try

- **Exact match:** search a model or brand — keyword (BM25) leads. Badge: `keyword` / `both`.
- **Describe it:** `waterproof speaker for the shower`, `something to keep drinks cold` — semantic leads. Badge: `semantic`.
- **Filters:** category and brand show **live counts** that update with the query; price range narrows results.
- **Autocomplete:** start typing (`blueto`, `headph`) for suggestions.
- **Sort:** relevance, price low→high, price high→low.

---

## Project layout

```
hybrid-shop/
├── backend/
│   ├── data/                 catalog CSVs
│   ├── ingest.py             CSV -> SQLite (run once)
│   ├── search.py             BM25 + LSA + RRF engine, filters, facets, suggest
│   ├── main.py               FastAPI app + endpoints + CORS
│   └── requirements.txt
└── frontend/
    ├── index.html
    ├── src/
    │   ├── App.jsx           state, data fetching, hero/results views
    │   ├── api.js            backend client
    │   ├── index.css         design system
    │   └── components/       SearchBar, Filters, ProductCard, ProductModal, CartDrawer
    ├── package.json
    └── vite.config.js
```

## API

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/search` | `q, category, brand, price_min, price_max, sort, page, page_size` → results + facets |
| GET | `/api/suggest?q=` | autocomplete suggestions |
| GET | `/api/products/{id}` | product detail |
| GET | `/api/categories` | category list with counts |
| POST | `/api/auth/signup` | `{email, password}` → `{token, user}` |
| POST | `/api/auth/login` | `{email, password}` → `{token, user}` |
| GET | `/api/auth/me` | current user (send `Authorization: Bearer <token>`) |

## Accounts

Sign up / sign in from the header. Accounts are stored in a **separate**
`auth.db` (created automatically on first run), so re-running `ingest.py` — which
rebuilds the product database — never affects users. Passwords are hashed with
PBKDF2-HMAC-SHA256 and a per-user salt; sessions use HMAC-signed tokens kept in
the browser's local storage. The whole auth layer is standard-library only — no
extra pip installs.

For production, set an `AUTH_SECRET` environment variable (the default is a
development placeholder) and consider a vetted library such as `passlib` for
hashing and `PyJWT` for tokens.

---

## Notes for production

- **Real embeddings.** The semantic path uses LSA (TF-IDF → SVD) so the project
  runs with zero setup. To improve quality — e.g. so *"kitchen vent"* returns
  range hoods — replace the `SemanticIndex` class in `search.py` with an
  embedding model. A `sentence-transformers` drop-in is included, commented, at
  the bottom of that file. **Nothing else changes** — BM25, filters, facets, and
  RRF are untouched.
- **Typo tolerance.** Misspellings (`labtop`) are currently dropped. Add a fuzzy
  pass on the keyword side or a curated synonym list for domain terms.
- **Scale.** In-memory indices are fine to ~100k products. Beyond that, move the
  vectors to a vector database (pgvector, Qdrant, Elasticsearch kNN) and keep the
  same RRF fusion.
- **Checkout** is a demo stub — wire it to a real payment provider.
