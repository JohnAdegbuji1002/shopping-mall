"""
Load the product catalog CSV into SQLite.

Creates two tables:
  products   -- one row per product, with a FTS-friendly `search_text` column
  categories -- the category list, with a live product count

Run once before starting the API:
    python ingest.py
"""

import sqlite3
from pathlib import Path
import pandas as pd

HERE = Path(__file__).parent
DATA = HERE / "data"
DB_PATH = HERE / "shop.db"


def build_search_text(df: pd.DataFrame) -> pd.Series:
    """One searchable string per product. Name and brand carry the most signal,
    so the name is repeated to give it extra weight; subcategory adds vocabulary
    (e.g. 'Range Hoods') the free-text description may not spell out."""
    brand = df["brand"].fillna("")
    return (
        df["name"].fillna("") + " "
        + df["name"].fillna("") + " "
        + brand + " "
        + df["subcategory"].fillna("") + " "
        + df["description"].fillna("")
    )


def main() -> None:
    products = pd.read_csv(DATA / "products_catalog.csv")
    products["brand"] = products["brand"].fillna("Unbranded")
    products["search_text"] = build_search_text(products)

    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)

    products.to_sql("products", conn, index=False)
    conn.execute("CREATE INDEX idx_products_category ON products(category)")
    conn.execute("CREATE INDEX idx_products_brand ON products(brand)")
    conn.execute("CREATE INDEX idx_products_price ON products(price)")

    # category table with live counts, ordered by how many products each holds
    conn.execute(
        """
        CREATE TABLE categories AS
        SELECT category AS name, COUNT(*) AS product_count
        FROM products GROUP BY category ORDER BY product_count DESC
        """
    )
    conn.commit()

    n = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    c = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    lo, hi = conn.execute("SELECT MIN(price), MAX(price) FROM products").fetchone()
    conn.close()
    print(f"Wrote {DB_PATH.name}: {n} products, {c} categories, price ${lo:.2f}-${hi:.2f}")


if __name__ == "__main__":
    main()
