import React from "react";

const colors = {
  ACCEPTED: "#1b7f4b", HELD: "#b8860b", REJECTED: "#b00020",
  BLOCK: "#b00020", WARN: "#b8860b", INFO: "#1b7f4b",
};

export default function RiskResult({ decision }) {
  return (
    <div style={{ border: "1px solid #ddd", borderRadius: 8, padding: 16 }}>
      <h3 style={{ marginTop: 0 }}>
        Decision:{" "}
        <span style={{ color: colors[decision.decision] }}>{decision.decision}</span>
        <span style={{ color: "#888", fontWeight: 400, fontSize: 13 }}>
          {" "}({decision.order_id})
        </span>
      </h3>
      {decision.blocked_by?.length > 0 && (
        <p style={{ color: "#b00020" }}>Blocked by: {decision.blocked_by.join(", ")}</p>
      )}
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
        <thead>
          <tr style={{ textAlign: "left", borderBottom: "1px solid #eee" }}>
            <th>Rule</th><th>Result</th><th>Detail</th>
          </tr>
        </thead>
        <tbody>
          {decision.results.map((r, i) => (
            <tr key={i} style={{ borderBottom: "1px solid #f4f4f4" }}>
              <td style={{ padding: "4px 0", fontFamily: "monospace" }}>{r.rule_code}</td>
              <td style={{ color: colors[r.severity], fontWeight: 600 }}>
                {r.passed ? "PASS" : r.severity}
              </td>
              <td style={{ color: "#444" }}>{r.message}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
