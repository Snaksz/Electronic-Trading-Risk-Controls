import React from "react";

const sevColor = { BLOCK: "#b00020", WARN: "#b8860b", INFO: "#1b7f4b" };

export default function AlertsPanel({ alerts, onRefresh }) {
  return (
    <div style={{ border: "1px solid #ddd", borderRadius: 8, padding: 16 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h3 style={{ margin: 0 }}>Surveillance Alerts</h3>
        <button onClick={onRefresh} style={{ cursor: "pointer" }}>↻ Refresh</button>
      </div>
      {alerts.length === 0 && <p style={{ color: "#888" }}>No alerts yet.</p>}
      <ul style={{ listStyle: "none", padding: 0, maxHeight: 520, overflowY: "auto" }}>
        {alerts.map((a) => (
          <li key={a.id} style={{ borderLeft: `4px solid ${sevColor[a.severity]}`,
                                   padding: "8px 10px", marginBottom: 8, background: "#fafafa" }}>
            <div style={{ fontSize: 12, color: "#666" }}>
              <span style={{ fontWeight: 700, color: sevColor[a.severity] }}>{a.severity}</span>
              {" · "}{a.phase}{" · "}{a.rule_code}{" · "}{a.account_id} {a.symbol}
            </div>
            <div style={{ fontSize: 13 }}>{a.message}</div>
          </li>
        ))}
      </ul>
    </div>
  );
}
