import { useEffect } from "react";
import { ProductImage } from "./ProductCard";

export default function ProductModal({ product, onClose, onAdd }) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", onKey); document.body.style.overflow = ""; };
  }, [onClose]);

  if (!product) return null;

  return (
    <div className="scrim" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" aria-label={product.name}>
        <button className="close" onClick={onClose} aria-label="Close">×</button>
        <div className="m-img"><ProductImage src={product.image_url} alt={product.name} /></div>
        <div className="m-body">
          <div className="brand">{product.brand}</div>
          <h2>{product.name}</h2>
          <div className="m-cat">{product.category} › {product.subcategory}</div>
          <p className="m-desc">{product.description}</p>
          <div className="m-price">${product.price.toFixed(2)}</div>
          <button className="m-add" onClick={() => onAdd(product)}>Add to cart</button>
        </div>
      </div>
    </div>
  );
}
