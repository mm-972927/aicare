import { useState, useEffect } from "react";
import { api } from "./api";

const CARD = { background: "#0f0f16", border: "1px solid #1e1e2e", borderRadius: 10, padding: "20px 24px" };
const BLOOD_GROUPS = ["", "A Positive","A Negative","B Positive","B Negative","O Positive","O Negative","AB Positive","AB Negative"];

function computeRiskFactor(donor) {
  // Distance Risk: further = higher risk (0–100, normalized against 200km max)
  const maxKm = 200;
  const distRisk = Math.min(100, ((donor.distance_km || 50) / maxKm) * 100);

  // Response History Risk: high calls-to-donations ratio = high risk
  const ratio = donor.calls_to_donations_ratio || 0;
  const respRisk = Math.min(100, (ratio / 20) * 100);

  // Scarcity Match Risk: rare blood groups carry higher risk weight
  const rareGroups = ["O Negative", "AB Negative", "B Negative"];
  const scarcityRisk = rareGroups.includes(donor.blood_group) ? 80 : 20;

  const raw = (distRisk * 0.35) + (respRisk * 0.35) + (scarcityRisk * 0.30);
  return Math.min(100, Math.max(0, Math.round(raw)));
}

function RiskBar({ score }) {
  const color = score >= 70 ? "#ef4444" : score >= 40 ? "#f59e0b" : "#22c55e";
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
      <div style={{ flex: 1, height: 4, background: "#1e1e2e", borderRadius: 2, overflow: "hidden" }}>
        <div style={{ width: `${score}%`, height: "100%", background: color, borderRadius: 2, transition: "width .4s" }} />
      </div>
      <span style={{ fontSize: 11, color, width: 28, textAlign: "right", fontWeight: 600 }}>{Math.round(score)}</span>
    </div>
  );
}

function NotifDrawer({ donor, onClose }) {
  const [logs, setLogs] = useState([]);
  useEffect(() => {
    api.getDonorNotifications(donor.id).then(setLogs).catch(() => setLogs([]));
  }, [donor.id]);

  const RESP_COLOR = { YES: "#22c55e", NO: "#ef4444", LATER: "#f59e0b", "CALL ME": "#3b82f6" };

  return (
    <div style={{ ...CARD, borderTop: "2px solid #f59e0b" }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <div>
          <div style={{ fontSize: 12, color: "#888", letterSpacing: ".06em", textTransform: "uppercase" }}>Notification History</div>
          <div style={{ fontSize: 13, color: "#aaa", marginTop: 2 }}>{donor.name || donor.id.slice(0, 14) + "…"}</div>
        </div>
        <button onClick={onClose} style={{ background: "none", border: "1px solid #1e1e2e", color: "#b0b8c1", borderRadius: 6, padding: "5px 10px", cursor: "pointer", fontSize: 12 }}>✕</button>
      </div>

      {logs.length === 0 && <div style={{ color: "#333", fontSize: 13, textAlign: "center", padding: 24 }}>No notifications sent yet</div>}

      <div style={{ display: "flex", flexDirection: "column", gap: 8, maxHeight: 400, overflowY: "auto" }}>
        {logs.map((l) => (
          <div key={l.id} style={{ background: "#13131a", borderRadius: 6, padding: "10px 12px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
              <span style={{ fontSize: 11, background: l.template === "urgent" ? "rgba(239,68,68,.15)" : "rgba(59,130,246,.15)", color: l.template === "urgent" ? "#ef4444" : "#3b82f6", padding: "2px 7px", borderRadius: 4 }}>
                {l.template}
              </span>
              {l.response && (
                <span style={{ fontSize: 11, color: RESP_COLOR[l.response] || "#888", fontWeight: 600 }}>
                  ● {l.response}
                </span>
              )}
            </div>
            <div style={{ fontSize: 12, color: "#666", lineHeight: 1.5 }}>{l.message?.slice(0, 120)}…</div>
            <div style={{ fontSize: 10, color: "#444", marginTop: 6 }}>
              Sent {l.sent_at ? new Date(l.sent_at).toLocaleString() : "—"}
              {l.responded_at && ` · Replied ${new Date(l.responded_at).toLocaleString()}`}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Donors() {
  const [donors, setDonors] = useState([]);
  const [total, setTotal] = useState(0);
  const [intelligence, setIntelligence] = useState(null);
  const [selected, setSelected] = useState(null);
  const [bgFilter, setBgFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [view, setView] = useState("all"); // all | flagged

  const load = async () => {
    const params = {};
    if (bgFilter) params.blood_group = bgFilter;
    if (statusFilter) params.status = statusFilter;
    const data = await api.listDonors(params).catch(() => ({ donors: [], total: 0 }));
    setDonors(data.donors || []);
    setTotal(data.total || 0);
    const intel = await api.donorIntelligence().catch(() => null);
    setIntelligence(intel);
  };

  useEffect(() => { load(); }, [bgFilter, statusFilter]);

  const displayDonors = view === "flagged" ? (intelligence?.flagged || []) : donors;

  return (
    <div>
      <h1 style={{ fontFamily: "'Syne', sans-serif", fontSize: 26, fontWeight: 800, letterSpacing: "-.03em", marginBottom: 24 }}>
        Donors
      </h1>

      {/* Intelligence cards */}
      {intelligence && (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 14, marginBottom: 20 }}>
          <div style={{ ...CARD, borderTop: "2px solid #22c55e" }}>
            <div style={{ fontSize: 22, fontWeight: 700, fontFamily: "'Syne', sans-serif", color: "#22c55e" }}>
              {intelligence.top?.length || 0}
            </div>
            <div style={{ fontSize: 12, color: "#888", marginTop: 4 }}>Low Risk Donors</div>
            <div style={{ fontSize: 11, color: "#b0b8c1", marginTop: 4 }}>Risk factor ≤ 30</div>
          </div>
          <div style={{ ...CARD, borderTop: "2px solid #ef4444" }}>
            <div style={{ fontSize: 22, fontWeight: 700, fontFamily: "'Syne', sans-serif", color: "#ef4444" }}>
              {intelligence.flagged?.length || 0}
            </div>
            <div style={{ fontSize: 12, color: "#888", marginTop: 4 }}>Flagged Donors</div>
            <div style={{ fontSize: 11, color: "#b0b8c1", marginTop: 4 }}>Ratio &gt; 10 calls per donation</div>
          </div>
          <div style={{ ...CARD, borderTop: "2px solid #888" }}>
            <div style={{ fontSize: 22, fontWeight: 700, fontFamily: "'Syne', sans-serif" }}>{total}</div>
            <div style={{ fontSize: 12, color: "#888", marginTop: 4 }}>Total Donors</div>
          </div>
        </div>
      )}

      <div style={{ display: "grid", gridTemplateColumns: selected ? "1fr 1fr" : "1fr", gap: 20 }}>
        <div style={CARD}>
          {/* Filters */}
          <div style={{ display: "flex", gap: 10, marginBottom: 16, flexWrap: "wrap" }}>
            <select value={bgFilter} onChange={(e) => setBgFilter(e.target.value)} style={{ background: "#13131a", border: "1px solid #1e1e2e", borderRadius: 6, padding: "6px 10px", color: bgFilter ? "#f0ede8" : "#b0b8c1", fontSize: 12, fontFamily: "'DM Sans', sans-serif", cursor: "pointer" }}>
              {BLOOD_GROUPS.map((g) => <option key={g} value={g}>{g || "All Blood Groups"}</option>)}
            </select>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} style={{ background: "#13131a", border: "1px solid #1e1e2e", borderRadius: 6, padding: "6px 10px", color: statusFilter ? "#f0ede8" : "#b0b8c1", fontSize: 12, fontFamily: "'DM Sans', sans-serif", cursor: "pointer" }}>
              <option value="">All Status</option>
              <option value="Active">Active</option>
              <option value="Inactive">Inactive</option>
            </select>
            <div style={{ marginLeft: "auto", display: "flex", gap: 6 }}>
              {["all", "flagged"].map((v) => (
                <button key={v} onClick={() => setView(v)} style={{
                  background: view === v ? "rgba(193,18,31,.2)" : "none", border: "1px solid",
                  borderColor: view === v ? "#c1121f" : "#1e1e2e", color: view === v ? "#f0ede8" : "#b0b8c1",
                  borderRadius: 5, padding: "5px 12px", cursor: "pointer", fontSize: 11, fontFamily: "'DM Sans', sans-serif",
                }}>{v}</button>
              ))}
            </div>
          </div>

          {/* Table */}
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead>
              <tr style={{ color: "#b0b8c1" }}>
                {["Donor", "Blood", "Type", "Donations", "Ratio", "Risk_Score", "Status"].map((h) => (
                  <th key={h} style={{ textAlign: "left", paddingBottom: 10, fontWeight: 500, borderBottom: "1px solid #1e1e2e", paddingRight: 12 }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {displayDonors.slice(0, 50).map((d) => (
                <tr key={d.id || d.donor_id} onClick={() => setSelected(selected?.id === (d.id || d.donor_id) ? null : { ...d, id: d.id || d.donor_id })}
                  style={{ borderBottom: "1px solid #13131a", cursor: "pointer", background: selected?.id === (d.id || d.donor_id) ? "rgba(59,130,246,.05)" : "transparent" }}>
                  <td style={{ padding: "9px 0" }}>
                    <div style={{ fontSize: 13 }}>{d.name || (d.id || d.donor_id || "").slice(0, 10) + "…"}</div>
                  </td>
                  <td><span style={{ background: "rgba(193,18,31,.12)", color: "#c1121f", padding: "2px 6px", borderRadius: 4, fontSize: 11, fontWeight: 600 }}>{d.blood_group}</span></td>
                  <td style={{ color: "#666", fontSize: 11 }}>{d.donor_type || d.active_status || "—"}</td>
                  <td style={{ color: "#aaa" }}>{d.donations_till_date ?? "—"}</td>
                  <td style={{ color: (d.calls_to_donations_ratio || 0) > 5 ? "#ef4444" : "#aaa" }}>
                    {d.calls_to_donations_ratio?.toFixed(1) ?? "—"}
                  </td>
                  <td style={{ minWidth: 100 }}>
                    {/* <ReliabilityBar score={d.reliability_score || 50} /> */}
                    <RiskBar score={computeRiskFactor(d)} />
                  </td>
                  <td>
                    <span style={{ fontSize: 11, color: d.user_donation_active_status === "Active" || d.active_status === "Active" ? "#22c55e" : "#ef4444" }}>
                      ● {d.user_donation_active_status || d.active_status || "—"}
                    </span>
                  </td>
                </tr>
              ))}
              {displayDonors.length === 0 && (
                <tr><td colSpan={7} style={{ textAlign: "center", color: "#333", padding: 32 }}>No donors found</td></tr>
              )}
            </tbody>
          </table>
        </div>

        {selected && <NotifDrawer donor={selected} onClose={() => setSelected(null)} />}
      </div>
    </div>
  );
}
