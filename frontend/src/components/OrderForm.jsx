import React, { useState } from "react";

const box = { border: "1px solid #ddd", borderRadius: 8, padding: 16, marginBottom: 16 };
const row = { display: "flex", gap: 12, marginBottom: 10 };
const field = { display: "flex", flexDirection: "column", flex: 1, fontSize: 13 };
const input = { padding: "6px 8px", border: "1px solid #ccc", borderRadius: 4 };
const btn = { padding: "8px 14px", border: "none", borderRadius: 6, cursor: "pointer",
              color: "#fff", fontWeight: 600 };

export default function OrderForm({ accounts, symbols, onSubmit }) {
  const [form, setForm] = useState({
    account_id: "", symbol: "", side: "BUY", quantity: 100,
    order_type: "LIMIT", limit_price: "",
  });

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const build = () => ({
    account_id: form.account_id || (accounts[0] && accounts[0].id),
    symbol: form.symbol || (symbols[0] && symbols[0].symbol),
    side: form.side,
    quantity: Number(form.quantity),
    order_type: form.order_type,
    limit_price: form.order_type === "MARKET" || !form.limit_price
      ? null : Number(form.limit_price),
  });

  return (
    <div style={box}>
      <h3 style={{ marginTop: 0 }}>New Order</h3>
      <div style={row}>
        <label style={field}>Account
          <select style={input} value={form.account_id} onChange={set("account_id")}>
            {accounts.map((a) => (
              <option key={a.id} value={a.id}>{a.id} — {a.display_name}</option>
            ))}
          </select>
        </label>
        <label style={field}>Symbol
          <select style={input} value={form.symbol} onChange={set("symbol")}>
            {symbols.map((s) => (
              <option key={s.symbol} value={s.symbol}>
                {s.symbol}{s.is_restricted ? " ⛔" : ""}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div style={row}>
        <label style={field}>Side
          <select style={input} value={form.side} onChange={set("side")}>
            <option>BUY</option><option>SELL</option>
          </select>
        </label>
        <label style={field}>Qty
          <input style={input} type="number" value={form.quantity} onChange={set("quantity")} />
        </label>
        <label style={field}>Type
          <select style={input} value={form.order_type} onChange={set("order_type")}>
            <option>LIMIT</option><option>MARKET</option>
          </select>
        </label>
        <label style={field}>Limit Px
          <input style={input} type="number" value={form.limit_price}
                 disabled={form.order_type === "MARKET"} onChange={set("limit_price")} />
        </label>
      </div>
      <div style={{ display: "flex", gap: 10 }}>
        <button style={{ ...btn, background: "#3a506b" }}
                onClick={() => onSubmit(build(), true)}>Dry-run check</button>
        <button style={{ ...btn, background: "#16213e" }}
                onClick={() => onSubmit(build(), false)}>Submit order</button>
      </div>
    </div>
  );
}
