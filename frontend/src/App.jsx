import { useState } from "react";
import Dashboard from "./Dashboard";
import Requests from "./Requests";
import Patients from "./Patients";
import Donors from "./Donors";
import Emergency from "./Emergency";
import BridgeMatrix from "./BridgeMatrix";

const TABS = ["Dashboard", "Requests", "Patients", "Donors", "Emergency","Bridge Matrix"];

export default function App() {
  const [tab, setTab] = useState("Dashboard");

  return (
    <div style={{ fontFamily: "'DM Sans', sans-serif", minHeight: "100vh", background: "#f8fafc", color: "#1a202c" }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=Syne:wght@700;800&display=swap');
        * { box-sizing: border-box; margin: 0; padding: 0; }
        ::-webkit-scrollbar { width: 4px; } ::-webkit-scrollbar-track { background: #0a0a0f; }
        ::-webkit-scrollbar-thumb { background: #c1121f; border-radius: 2px; }
        .tab-btn { background: none; border: none; cursor: pointer; font-family: 'DM Sans', sans-serif; font-size: 13px; letter-spacing: .04em; padding: 8px 16px; border-radius: 6px; transition: all .2s; color: #888; }
        .tab-btn:hover { color: #f0ede8; background: rgba(193,18,31,.1); }
        .tab-btn.active { color: #f0ede8; background: rgba(193,18,31,.2); border-left: 2px solid #c1121f; }
        .pulse { animation: pulse 2s ease-in-out infinite; }
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.4} }
      `}</style>

      {/* Sidebar */}
      <div style={{ position: "fixed", left: 0, top: 0, bottom: 0, width: 200, background: "#1a202c", borderRight: "1px solid #2d3748", display: "flex", flexDirection: "column", padding: "24px 12px", zIndex: 100 }}>
        <div style={{ padding: "0 4px 28px" }}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontSize: 18, fontWeight: 800, color: "#c1121f", letterSpacing: "-.02em" }}>
            🩸 Blood
          </div>
          <div style={{ fontFamily: "'Syne', sans-serif", fontSize: 18, fontWeight: 800, letterSpacing: "-.02em" }}>
            Warriors
          </div>
          <div style={{ fontSize: 10, color: "#555", marginTop: 4, letterSpacing: ".08em", textTransform: "uppercase" }}>Admin Console</div>
        </div>

        {TABS.map((t) => (
          <button key={t} className={`tab-btn${tab === t ? " active" : ""}`} onClick={() => setTab(t)}
            style={{ textAlign: "left", marginBottom: 4, display: "flex", alignItems: "center", gap: 8 }}>
            {t === "Emergency" && <span className="pulse" style={{ width: 6, height: 6, borderRadius: "50%", background: "#c1121f", display: "inline-block" }} />}
            {t}
          </button>
        ))}

        <div style={{ marginTop: "auto", fontSize: 11, color: "#333", padding: "0 4px" }}>
          API: {import.meta.env.VITE_API_URL || "localhost:8000"}
        </div>
      </div>

      {/* Main content */}
      <div style={{ marginLeft: 200, padding: "28px 32px", minHeight: "100vh" }}>
        {tab === "Dashboard" && <Dashboard />}
        {tab === "Requests" && <Requests />}
        {tab === "Patients" && <Patients />}
        {tab === "Donors" && <Donors />}
        {tab === "Emergency" && <Emergency />}
        {tab === "Bridge Matrix" && <BridgeMatrix />}
      </div>
    </div>
  );
}
