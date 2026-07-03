"""
FastAPI backend for the hybrid-search storefront.

Run (after `python ingest.py`):
    uvicorn main:app --reload --port 8000

Interactive API docs: http://localhost:8000/docs
"""

from __future__ import annotations
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import auth
from search import get_engine

DB_PATH = Path(__file__).parent / "shop.db"


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not DB_PATH.exists():
        raise RuntimeError("shop.db not found -- run `python ingest.py` first.")
    auth.init_auth_db()           # create the users table if it doesn't exist
    get_engine()  # build indices at startup so the first request is fast
    yield


app = FastAPI(title="Hybrid Shop API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000",
                   "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# --------------------------------------------------------------------------- #
# Authentication
# --------------------------------------------------------------------------- #
class Credentials(BaseModel):
    email: str
    password: str


def current_user(authorization: str | None = Header(default=None)) -> dict:
    """Dependency: resolve the logged-in user from a Bearer token, or 401."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    data = auth.verify_token(authorization.split(" ", 1)[1])
    if not data:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    user = auth.get_user_by_id(data["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return user


@app.post("/api/auth/signup")
def signup(body: Credentials):
    try:
        user = auth.create_user(body.email, body.password)
    except auth.AuthError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"token": auth.create_token(user["id"], user["email"]), "user": user}


@app.post("/api/auth/login")
def login(body: Credentials):
    try:
        user = auth.authenticate_user(body.email, body.password)
    except auth.AuthError as e:
        raise HTTPException(status_code=401, detail=str(e))
    return {"token": auth.create_token(user["id"], user["email"]), "user": user}


@app.get("/api/auth/me")
def me(user: dict = Depends(current_user)):
    return user


@app.get("/api/search")
def search(
    q: str = Query("", description="Search query; empty = browse all"),
    category: str | None = None,
    brand: str | None = None,
    price_min: float | None = Query(None, ge=0),
    price_max: float | None = Query(None, ge=0),
    sort: str = Query("relevance", pattern="^(relevance|price_asc|price_desc)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=60),
):
    return get_engine().search(
        query=q, category=category, brand=brand,
        price_min=price_min, price_max=price_max,
        sort=sort, page=page, page_size=page_size,
    )


@app.get("/api/suggest")
def suggest(q: str = Query("", min_length=0)):
    return {"suggestions": get_engine().suggest(q)}


@app.get("/api/products/{product_id}")
def product(product_id: int):
    p = get_engine().get_product(product_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return p


@app.get("/api/categories")
def categories():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT name, product_count FROM categories ORDER BY product_count DESC"
    ).fetchall()
    conn.close()
    return [{"name": n, "product_count": c} for n, c in rows]
