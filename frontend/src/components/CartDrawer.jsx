import { useEffect } from "react";
import { ProductImage } from "./ProductCard";

export default function CartDrawer({ items, onClose, onQty, onCheckout }) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  const subtotal = items.reduce((s, it) => s + it.price * it.qty, 0);

  return (
    <>
      <div className="drawer-scrim" onClick={onClose} />
      <div className="drawer" role="dialog" aria-label="Cart">
        <div className="drawer-head">
          <h2>Your cart</h2>
          <button onClick={onClose} aria-label="Close cart">×</button>
        </div>

        {items.length === 0 ? (
          <div className="cart-empty">Your cart is empty.<br />Find something worth plugging in.</div>
        ) : (
          <>
            <div className="drawer-items">
              {items.map((it) => (
                <div className="line-item" key={it.product_id}>
                  <div className="li-img"><ProductImage src={it.image_url} alt={it.name} /></div>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div className="li-name">{it.name}</div>
                    <div className="li-price">${it.price.toFixed(2)}</div>
                  </div>
                  <div className="qty">
                    <button onClick={() => onQty(it.product_id, it.qty - 1)} aria-label="Decrease">−</button>
                    <span>{it.qty}</span>
                    <button onClick={() => onQty(it.product_id, it.qty + 1)} aria-label="Increase">+</button>
                  </div>
                </div>
              ))}
            </div>
            <div className="drawer-foot">
              <div className="row">
                <span className="lbl">Subtotal</span>
                <span className="tot">${subtotal.toFixed(2)}</span>
              </div>
              <button className="checkout" onClick={onCheckout}>Checkout</button>
            </div>
          </>
        )}
      </div>
    </>
  );
}
