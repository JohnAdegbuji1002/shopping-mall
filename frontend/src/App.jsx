import { useState, useEffect, useCallback, useRef } from "react";
import { api, token } from "./api";
import SearchBar from "./components/SearchBar";
import Filters from "./components/Filters";
import ProductCard from "./components/ProductCard";
import ProductModal from "./components/ProductModal";
import CartDrawer from "./components/CartDrawer";
import AuthModal from "./components/AuthModal";

const PAGE_SIZE = 24;
const EMPTY_FILTERS = { category: null, brand: null, price_min: null, price_max: null };

export default function App() {
  const [query, setQuery] = useState("");
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [sort, setSort] = useState("relevance");

  const [data, setData] = useState({ total: 0, results: [], facets: { categories: {}, brands: {} }, suggestion: null });
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [categories, setCategories] = useState([]);

  const [cart, setCart] = useState([]);
  const [cartOpen, setCartOpen] = useState(false);
  const [selected, setSelected] = useState(null);
  const [toast, setToast] = useState(null);
  const toastTimer = useRef(null);

  const [user, setUser] = useState(null);
  const [authOpen, setAuthOpen] = useState(false);

  const active = filters.category || filters.brand || filters.price_min != null || filters.price_max != null;
  const browsing = query === "" && !active;

  useEffect(() => { api.categories().then(setCategories).catch(() => {}); }, []);

  // restore session on load if a token is stored
  useEffect(() => {
    if (token.get()) api.me().then(setUser).catch(() => token.clear());
  }, []);

  const runSearch = useCallback(async (pg, append) => {
    setLoading(true);
    try {
      const res = await api.search({ q: query, ...filters, sort, page: pg, page_size: PAGE_SIZE });
      setData((prev) => append ? { ...res, results: [...prev.results, ...res.results] } : res);
    } catch {
      setData({ total: 0, results: [], facets: { categories: {}, brands: {} }, suggestion: null });
    } finally { setLoading(false); }
  }, [query, filters, sort]);

  // refetch from page 1 whenever the query, filters, or sort change
  useEffect(() => { if (!browsing) { setPage(1); runSearch(1, false); } }, [query, filters, sort, browsing, runSearch]);

  const flash = (msg) => {
    setToast(msg);
    clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToast(null), 2200);
  };

  const submitQuery = (q) => { setSelected(null); setFilters(EMPTY_FILTERS); setQuery(q); };
  const patchFilters = (patch) => setFilters((f) => ({ ...f, ...patch }));

  const addToCart = (p) => {
    setCart((c) => {
      const found = c.find((x) => x.product_id === p.product_id);
      if (found) return c.map((x) => x.product_id === p.product_id ? { ...x, qty: x.qty + 1 } : x);
      return [...c, { ...p, qty: 1 }];
    });
    flash(`Added — ${p.name.slice(0, 38)}${p.name.length > 38 ? "…" : ""}`);
  };
  const setQty = (id, qty) =>
    setCart((c) => qty <= 0 ? c.filter((x) => x.product_id !== id) : c.map((x) => x.product_id === id ? { ...x, qty } : x));

  const cartCount = cart.reduce((s, x) => s + x.qty, 0);

  const loadMore = () => { const next = page + 1; setPage(next); runSearch(next, true); };

  const onAuth = (tok, u) => {
    token.set(tok);
    setUser(u);
    setAuthOpen(false);
    flash(`Signed in as ${u.email}`);
  };
  const signOut = () => { token.clear(); setUser(null); flash("Signed out"); };

  return (
    <>
      <header className="hdr">
        <div className="wordmark" onClick={() => { submitQuery(""); window.scrollTo(0, 0); }}>
          Ampere<span>.</span>
        </div>
        <div className="hdr-search">
          <SearchBar value={query} onSubmit={submitQuery} />
        </div>
        <button className="cart-btn" onClick={() => setCartOpen(true)}>
          Cart {cartCount > 0 && <span className="cart-count">{cartCount}</span>}
        </button>
        {user ? (
          <div className="account">
            <span className="account-email" title={user.email}>{user.email}</span>
            <button className="account-btn" onClick={signOut}>Sign out</button>
          </div>
        ) : (
          <button className="account-btn primary" onClick={() => setAuthOpen(true)}>Sign in</button>
        )}
      </header>

      {browsing ? (
        <section className="hero">
          <div className="eyebrow">Hybrid search · {categories.reduce((s, c) => s + c.product_count, 0).toLocaleString()} products</div>
          <h1>Find it by name<br />or by <em>idea</em>.</h1>
          <p>Search the exact model, or describe what you need in plain words — keyword and meaning, fused into one ranking.</p>
          <SearchBar value="" onSubmit={submitQuery} big autoFocus />
          <div className="chips">
            {categories.slice(0, 8).map((c) => (
              <button key={c.name} className="chip" onClick={() => patchFilters({ category: c.name })}>
                {c.name}<span className="n">{c.product_count}</span>
              </button>
            ))}
          </div>
        </section>
      ) : (
        <main className="results">
          <div className="toolbar">
            <h2>
              {query ? <>Results for “{query}”</> : filters.category || "Browsing"}
              <span className="count">{data.total.toLocaleString()} items</span>
            </h2>
            <select className="sortsel" value={sort} onChange={(e) => setSort(e.target.value)}>
              <option value="relevance">Sort: Relevance</option>
              <option value="price_asc">Price: low to high</option>
              <option value="price_desc">Price: high to low</option>
            </select>
          </div>

          <div className="results-layout">
            <Filters facets={data.facets} active={filters} onChange={patchFilters} />

            <div>
              {loading && data.results.length === 0 ? (
                <div className="grid">
                  {Array.from({ length: 8 }).map((_, i) => (
                    <div className="card sk" key={i}>
                      <div className="card-img" />
                      <div className="card-body">
                        <div className="bar short" />
                        <div className="bar" /><div className="bar" />
                        <div className="foot"><div className="bar price" /></div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : data.results.length === 0 ? (
                <div className="empty">
                  <h3>Nothing matched that</h3>
                  <p>No products fit “{query}” with the current filters.</p>
                  {data.suggestion && (
                    <div className="dym">
                      Did you mean <button onClick={() => submitQuery(data.suggestion)}>{data.suggestion}</button>?
                    </div>
                  )}
                  <div className="dym"><button onClick={() => { setFilters(EMPTY_FILTERS); }}>Clear filters</button></div>
                </div>
              ) : (
                <>
                  <div className="grid">
                    {data.results.map((p) => (
                      <ProductCard key={p.product_id} product={p} onOpen={setSelected} onAdd={addToCart} />
                    ))}
                  </div>
                  {data.results.length < data.total && (
                    <div style={{ textAlign: "center", marginTop: 32 }}>
                      <button className="price-apply" style={{ width: "auto", padding: "11px 28px" }}
                        onClick={loadMore} disabled={loading}>
                        {loading ? "Loading…" : `Load more (${data.total - data.results.length} left)`}
                      </button>
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        </main>
      )}

      {selected && <ProductModal product={selected} onClose={() => setSelected(null)} onAdd={(p) => { addToCart(p); }} />}
      {cartOpen && (
        <CartDrawer items={cart} onClose={() => setCartOpen(false)} onQty={setQty}
          onCheckout={() => flash("Checkout is a demo stub — wire your payment provider here.")} />
      )}
      {authOpen && <AuthModal onClose={() => setAuthOpen(false)} onAuth={onAuth} />}
      {toast && <div className="toast">{toast}</div>}
    </>
  );
}
