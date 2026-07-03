import { useState, useEffect } from "react";

export default function Filters({ facets, active, onChange }) {
  const { category, brand, price_min, price_max } = active;
  const [lo, setLo] = useState(price_min ?? "");
  const [hi, setHi] = useState(price_max ?? "");

  useEffect(() => { setLo(price_min ?? ""); setHi(price_max ?? ""); }, [price_min, price_max]);

  const cats = Object.entries(facets.categories || {});
  const brands = Object.entries(facets.brands || {});

  const applyPrice = () =>
    onChange({ price_min: lo === "" ? null : Number(lo), price_max: hi === "" ? null : Number(hi) });

  return (
    <aside className="filters">
      <div className="filter-group">
        <h3>Category</h3>
        {cats.length === 0 && <div className="facet" style={{ color: "var(--muted)" }}>No matches</div>}
        {cats.map(([name, n]) => (
          <button key={name} className={`facet ${category === name ? "active" : ""}`}
            onClick={() => onChange({ category: category === name ? null : name })}>
            <span>{name}</span><span className="n">{n}</span>
          </button>
        ))}
        {category && <button className="facet-clear" onClick={() => onChange({ category: null })}>Clear category</button>}
      </div>

      <div className="filter-group">
        <h3>Price</h3>
        <div className="price-row">
          <input inputMode="numeric" placeholder="Min" value={lo} onChange={(e) => setLo(e.target.value)} />
          <span>–</span>
          <input inputMode="numeric" placeholder="Max" value={hi} onChange={(e) => setHi(e.target.value)} />
        </div>
        <button className="price-apply" onClick={applyPrice}>Apply price</button>
      </div>

      {brands.length > 0 && (
        <div className="filter-group">
          <h3>Brand</h3>
          {brands.map(([name, n]) => (
            <button key={name} className={`facet ${brand === name ? "active" : ""}`}
              onClick={() => onChange({ brand: brand === name ? null : name })}>
              <span>{name}</span><span className="n">{n}</span>
            </button>
          ))}
          {brand && <button className="facet-clear" onClick={() => onChange({ brand: null })}>Clear brand</button>}
        </div>
      )}
    </aside>
  );
}
