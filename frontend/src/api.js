const BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

async function j(path, opts) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok && res.status >= 500) throw new Error(`API error ${res.status}`);
  return res.json();
}

export const api = {
  accounts: () => j("/api/accounts"),
  symbols: () => j("/api/symbols"),
  alerts: () => j("/api/alerts"),
  checkRisk: (order) =>
    j("/api/risk/check", { method: "POST", body: JSON.stringify(order) }),
  submitOrder: (order) =>
    j("/api/orders", { method: "POST", body: JSON.stringify(order) }),
};
