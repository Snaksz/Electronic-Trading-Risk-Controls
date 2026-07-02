import React, { useEffect, useState } from "react";
import { api } from "./api.js";
import OrderForm from "./components/OrderForm.jsx";
import RiskResult from "./components/RiskResult.jsx";
import AlertsPanel from "./components/AlertsPanel.jsx";

const styles = {
  page: { fontFamily: "system-ui, sans-serif", maxWidth: 1100, margin: "0 auto",
          padding: 24, color: "#1a1a2e" },
  header: { borderBottom: "2px solid #16213e", paddingBottom: 12, marginBottom: 20 },
  grid: { display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24, alignItems: "start" },
};

export default function App() {
  const [accounts, setAccounts] = useState([]);
  const [symbols, setSymbols] = useState([]);
  const [decision, setDecision] = useState(null);
  const [alerts, setAlerts] = useState([]);

  const loadAlerts = () => api.alerts().then(setAlerts).catch(() => {});

  useEffect(() => {
    api.accounts().then(setAccounts).catch(() => {});
    api.symbols().then(setSymbols).catch(() => {});
    loadAlerts();
  }, []);

  const onSubmit = async (order, dryRun) => {
    const d = dryRun ? await api.checkRisk(order) : await api.submitOrder(order);
    setDecision(d);
    if (!dryRun) loadAlerts();
  };

  return (
    <div style={styles.page}>
      <header style={styles.header}>
        <h1 style={{ margin: 0 }}>Electronic Trading Risk Controls</h1>
        <p style={{ color: "#555", margin: "4px 0 0" }}>
          Pre-trade &amp; post-trade risk checks for retail equity orders
        </p>
      </header>

      <div style={styles.grid}>
        <div>
          <OrderForm accounts={accounts} symbols={symbols} onSubmit={onSubmit} />
          {decision && <RiskResult decision={decision} />}
        </div>
        <AlertsPanel alerts={alerts} onRefresh={loadAlerts} />
      </div>
    </div>
  );
}
