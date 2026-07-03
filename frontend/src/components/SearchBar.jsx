import { useState, useEffect, useRef } from "react";
import { api } from "../api";

function Glass() {
  return (
    <svg className="glass" width="18" height="18" viewBox="0 0 20 20" fill="none">
      <circle cx="9" cy="9" r="6" stroke="currentColor" strokeWidth="1.8" />
      <path d="M14 14l4 4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

export default function SearchBar({ value, onChange, onSubmit, big, autoFocus }) {
  const [text, setText] = useState(value ?? "");
  const [suggestions, setSuggestions] = useState([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const boxRef = useRef(null);

  useEffect(() => setText(value ?? ""), [value]);

  // debounced autocomplete
  useEffect(() => {
    if (text.trim().length < 2) { setSuggestions([]); return; }
    const t = setTimeout(async () => {
      try {
        const { suggestions } = await api.suggest(text);
        setSuggestions(suggestions);
      } catch { setSuggestions([]); }
    }, 140);
    return () => clearTimeout(t);
  }, [text]);

  useEffect(() => {
    const onClick = (e) => { if (!boxRef.current?.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  const submit = (q) => {
    setOpen(false);
    setActive(-1);
    onSubmit(q ?? text);
  };

  const onKey = (e) => {
    if (!open || suggestions.length === 0) {
      if (e.key === "Enter") submit();
      return;
    }
    if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, suggestions.length - 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, -1)); }
    else if (e.key === "Enter") { e.preventDefault(); submit(active >= 0 ? suggestions[active] : text); }
    else if (e.key === "Escape") { setOpen(false); setActive(-1); }
  };

  return (
    <div className={`searchbar ${big ? "big" : ""}`} ref={boxRef}>
      <Glass />
      <input
        value={text}
        autoFocus={autoFocus}
        placeholder={big ? "Try “waterproof speaker for the shower”…" : "Search products…"}
        onChange={(e) => { setText(e.target.value); setOpen(true); setActive(-1); onChange?.(e.target.value); }}
        onFocus={() => text.trim().length >= 2 && setOpen(true)}
        onKeyDown={onKey}
        aria-label="Search products"
      />
      {text && (
        <button className="clear" aria-label="Clear search" onMouseDown={(e) => e.preventDefault()}
          onClick={() => { setText(""); setSuggestions([]); onChange?.(""); submit(""); }}>×</button>
      )}
      {open && suggestions.length > 0 && (
        <div className="suggest" role="listbox">
          {suggestions.map((s, i) => (
            <button key={s} className={i === active ? "active" : ""} role="option" aria-selected={i === active}
              onMouseEnter={() => setActive(i)} onMouseDown={(e) => e.preventDefault()} onClick={() => submit(s)}>
              <Glass />
              <span>{s}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
