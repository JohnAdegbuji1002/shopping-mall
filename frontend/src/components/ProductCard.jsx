import { useState } from "react";

export function ProductImage({ src, alt }) {
  const [failed, setFailed] = useState(false);
  if (failed || !src) {
    return <div className="img-fallback">no image</div>;
  }
  return <img src={src} alt={alt} loading="lazy" onError={() => setFailed(true)} />;
}

const BADGE_LABEL = { keyword: "keyword", semantic: "semantic", both: "both" };

export default function ProductCard({ product, onOpen, onAdd }) {
  const m = product.matched_via;
  return (
    <article className="card" onClick={() => onOpen(product)}>
      {m && <span className={`badge ${m}`}>{BADGE_LABEL[m]}</span>}
      <div className="card-img">
        <ProductImage src={product.image_url} alt={product.name} />
      </div>
      <div className="card-body">
        <div className="brand">{product.brand}</div>
        <div className="name">{product.name}</div>
        <div className="foot">
          <span className="price">${product.price.toFixed(2)}</span>
          <button className="add" onClick={(e) => { e.stopPropagation(); onAdd(product); }}>Add</button>
        </div>
      </div>
    </article>
  );
}
