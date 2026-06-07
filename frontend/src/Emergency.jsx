import { useState, useEffect } from "react";
import { api } from "./api";

const CARD = { background: "#0f0f16", border: "1px solid #1e1e2e", borderRadius: 10, padding: "20px 24px" };

function CriticalCard({ req, onEscalate, onFulfill }) {
  const age = req.created_at
    ? Math.floor((Date.now() - new Date(req.created_at)) / 3600000)
    : null;

  return (
    <div style={{
      background: "#0f0f16", borderRadius: 10, padding: "16px 18px",
      border: "1px solid rgba(239,68,68,.4)",
      boxShadow: "0 0 20px rgba(239,68,68,.06)",
      animation: "borderPulse 3s ease-in-out infinite",
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 12 }}>
        <div>
          <span style={{ fontSize: 10, color: "#ef4444", letterSpacing: ".08em", textTransform: "uppercase", fontWeight: 600 }}>
            {req.status === "escalated" ? "🔴 Escalated" : "🚨 Emergency"}
          </span>
          <div style={{ fontSize: 22, fontWeight: 800, fontFamily: "'Syne', sans-serif", color: "#c1121f", marginTop: 4 }}>
            {req.blood_group}
          </div>
        </div>
        <div style={{ textAlign: "right" }}>
          <div style={{ fontSize: 11, color: "#555" }}>Request #{req.id}</div>
          {age !== null && (
            <div style={{ fontSize: 12, color: age > 2 ? "#ef4444" : "#f59e0b", marginTop: 2 }}>
              {age}h ago
            </div>
          )}
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6, marginBottom: 14 }}>
        {[
          ["Hospital", req.hospital || "—"],
          ["Location", req.location || "—"],
          ["Units", req.units_required],
          ["Needed by", req.date_needed ? new Date(req.date_needed).toLocaleDateString() : "ASAP"],
        ].map(([k, v]) => (
          <div key={k} style={{ background: "#13131a", borderRadius: 6, padding: "7px 10px" }}>
            <div style={{ fontSize: 10, color: "#444", marginBottom: 2 }}>{k}</div>
            <div style={{ fontSize: 13, color: "#aaa" }}>{v}</div>
          </div>
        ))}
      </div>

      <div style={{ display: "flex", gap: 8 }}>
        <button onClick={() => onEscalate(req.id)} style={{
          flex: 1, background: "rgba(239,68,68,.15)", border: "1px solid #ef4444",
          color: "#ef4444", borderRadius: 6, padding: "8px", cursor: "pointer",
          fontSize: 12, fontFamily: "'DM Sans', sans-serif", fontWeight: 600,
        }}>
          Re-escalate
        </button>
        <button onClick={() => onFulfill(req.id)} style={{
          flex: 1, background: "rgba(34,197,94,.1)", border: "1px solid #22c55e",
          color: "#22c55e", borderRadius: 6, padding: "8px", cursor: "pointer",
          fontSize: 12, fontFamily: "'DM Sans', sans-serif", fontWeight: 600,
        }}>
          Mark Fulfilled
        </button>
      </div>
    </div>
  );
}

function BloodShortageAlert({ stats }) {
  const RARE = ["O Negative", "AB Negative", "B Negative"];
  const shortages = (stats || []).filter((s) => RARE.includes(s.blood_group) && s.eligible_donors < 5);
  if (!shortages.length) return null;
  return (
    <div style={{ ...CARD, borderTop: "2px solid #f59e0b", marginBottom: 20 }}>
      <div style={{ fontSize: 12, color: "#f59e0b", letterSpacing: ".06em", textTransform: "uppercase", marginBottom: 12, display: "flex", gap: 8, alignItems: "center" }}>
        <span style={{ width: 7, height: 7, borderRadius: "50%", background: "#f59e0b", display: "inline-block", animation: "pulse 1.5s infinite" }} />
        Rare Blood Shortage Warning
      </div>
      <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
        {shortages.map((s) => (
          <div key={s.blood_group} style={{ background: "rgba(245,158,11,.08)", border: "1px solid rgba(245,158,11,.3)", borderRadius: 8, padding: "10px 16px", textAlign: "center" }}>
            <div style={{ fontSize: 18, fontWeight: 800, fontFamily: "'Syne', sans-serif", color: "#f59e0b" }}>{s.blood_group}</div>
            <div style={{ fontSize: 11, color: "#888", marginTop: 2 }}>{s.eligible_donors} eligible donor{s.eligible_donors !== 1 ? "s" : ""}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Emergency() {
  const [critical, setCritical] = useState([]);
  const [emergency, setEmergency] = useState([]);
  const [bgStats, setBgStats] = useState([]);
  const [cycleStatus, setCycleStatus] = useState(null);
  const [triggeringCycle, setTriggeringCycle] = useState(false);
  const [lastRefresh, setLastRefresh] = useState(new Date());

  const load = async () => {
    const [dash, bg, em] = await Promise.all([
      api.dashboard().catch(() => null),
      api.bloodGroupStats().catch(() => []),
      api.listRequests("escalated").catch(() => []),
    ]);
    setCritical(dash?.critical_cases || []);
    setBgStats(bg || []);
    const emList = Array.isArray(em) ? em : [];
    const openEm = await api.listRequests(null, true).catch(() => []);
    const allEm = [...emList, ...(Array.isArray(openEm) ? openEm.filter((r) => r.status !== "escalated") : [])];
    const unique = allEm.filter((r, i, a) => a.findIndex((x) => x.id === r.id) === i);
    setEmergency(unique);
    setLastRefresh(new Date());
  };

  useEffect(() => {
    load();
    const t = setInterval(load, 20000);
    return () => clearInterval(t);
  }, []);

  const handleEscalate = async (id) => { await api.escalate(id); load(); };
  const handleFulfill = async (id) => { await api.updateRequestStatus(id, "fulfilled"); load(); };

  const triggerCycle = async () => {
    setTriggeringCycle(true);
    const res = await api.triggerCycle().catch((e) => ({ error: e.message }));
    setCycleStatus(res?.error ? `Error: ${res.error}` : `✓ Cycle triggered — ${new Date().toLocaleTimeString()}`);
    setTriggeringCycle(false);
  };

  const allCritical = emergency.filter((r) => r);

  return (
    <div>
      <style>{`
        @keyframes borderPulse {
          0%,100% { border-color: rgba(239,68,68,.4); }
          50% { border-color: rgba(239,68,68,.8); }
        }
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.3} }
      `}</style>

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontFamily: "'Syne', sans-serif", fontSize: 26, fontWeight: 800, letterSpacing: "-.03em" }}>
            Emergency Center
          </h1>
          <div style={{ fontSize: 12, color: "#555", marginTop: 4 }}>
            Auto-refreshes every 20s · {lastRefresh.toLocaleTimeString()}
          </div>
        </div>

        {/* Manual cycle trigger */}
        <div style={{ textAlign: "right" }}>
          <button onClick={triggerCycle} disabled={triggeringCycle} style={{
            background: triggeringCycle ? "#1e1e2e" : "rgba(193,18,31,.15)",
            border: "1px solid #c1121f", color: triggeringCycle ? "#555" : "#c1121f",
            borderRadius: 7, padding: "10px 18px", cursor: triggeringCycle ? "default" : "pointer",
            fontSize: 13, fontFamily: "'DM Sans', sans-serif", fontWeight: 600,
          }}>
            {triggeringCycle ? "Triggering…" : "🔁 Trigger Outreach Cycle"}
          </button>
          {cycleStatus && <div style={{ fontSize: 11, color: cycleStatus.startsWith("✓") ? "#22c55e" : "#ef4444", marginTop: 6 }}>{cycleStatus}</div>}
        </div>
      </div>

      {/* Shortage alerts */}
      <BloodShortageAlert stats={bgStats} />

      {/* Stats bar */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 14, marginBottom: 24 }}>
        {[
          ["Critical Cases", critical.length, "#ef4444"],
          ["All Emergency", allCritical.length, "#f59e0b"],
          ["Rare Group Shortages", bgStats.filter((s) => ["O Negative","AB Negative","B Negative"].includes(s.blood_group) && s.eligible_donors < 5).length, "#f59e0b"],
          ["Resolved Today", 0, "#22c55e"],
        ].map(([label, val, color]) => (
          <div key={label} style={{ ...CARD, borderTop: `2px solid ${color}` }}>
            <div style={{ fontSize: 28, fontWeight: 700, fontFamily: "'Syne', sans-serif", color }}>{val}</div>
            <div style={{ fontSize: 12, color: "#888", marginTop: 4 }}>{label}</div>
          </div>
        ))}
      </div>

      {/* Critical cards grid */}
      {allCritical.length === 0 ? (
        <div style={{ ...CARD, textAlign: "center", padding: 60 }}>
          <div style={{ fontSize: 32 }}>🟢</div>
          <div style={{ fontSize: 16, color: "#555", marginTop: 12, fontFamily: "'Syne', sans-serif" }}>No active emergencies</div>
          <div style={{ fontSize: 12, color: "#333", marginTop: 6 }}>All requests are being handled normally</div>
        </div>
      ) : (
        <div>
          <div style={{ fontSize: 12, color: "#888", letterSpacing: ".06em", textTransform: "uppercase", marginBottom: 14 }}>
            Active Critical Requests ({allCritical.length})
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))", gap: 16 }}>
            {allCritical.map((req) => (
              <CriticalCard key={req.id} req={req} onEscalate={handleEscalate} onFulfill={handleFulfill} />
            ))}
          </div>
        </div>
      )}

      {/* Escalation guide */}
      <div style={{ ...CARD, marginTop: 24 }}>
        <div style={{ fontSize: 12, color: "#888", letterSpacing: ".06em", textTransform: "uppercase", marginBottom: 14 }}>
          Manual Escalation Protocol
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12 }}>
          {[
            ["1", "10 min", "Reminder to top 5 donors", "#f59e0b"],
            ["2", "30 min", "Activate next donor in queue", "#f59e0b"],
            ["3", "1 hr", "Notify nearest volunteer", "#ef4444"],
            ["4", "2 hr", "NGO & rare donor network", "#ef4444"],
          ].map(([step, time, action, color]) => (
            <div key={step} style={{ background: "#13131a", borderRadius: 8, padding: "14px" }}>
              <div style={{ fontSize: 10, color: "#444", marginBottom: 6 }}>STEP {step} · {time}</div>
              <div style={{ fontSize: 13, color: color }}>{action}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
