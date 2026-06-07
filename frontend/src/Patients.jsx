import { useState, useEffect } from "react";
import { api } from "./api";

const CARD = { background: "#0f0f16", border: "1px solid #1e1e2e", borderRadius: 10, padding: "20px 24px" };
const CONSENT_COLOR = { confirmed: "#22c55e", yes: "#22c55e", pending: "#f59e0b", no: "#ef4444", later: "#888" };

function BridgePanel({ patient, onClose }) {
  const [bridge, setBridge] = useState([]);
  const [building, setBuilding] = useState(false);

  useEffect(() => {
    api.getBridge(patient.id).then(setBridge).catch(() => setBridge([]));
  }, [patient.id]);

  const rebuild = async () => {
    setBuilding(true);
    const res = await api.buildBridge(patient.id).catch(() => null);
    if (res?.donors) setBridge(res.donors.map((d, i) => ({ rank: i + 1, ...d, consent_status: "pending" })));
    setBuilding(false);
  };

  return (
    <div style={{ ...CARD, borderTop: "2px solid #3b82f6", marginTop: 0 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
        <div>
          <div style={{ fontSize: 12, color: "#888", letterSpacing: ".06em", textTransform: "uppercase" }}>Donor Bridge</div>
          <div style={{ fontSize: 13, color: "#aaa", marginTop: 2 }}>
            Patient {patient.id.slice(0, 10)}… · <span style={{ color: "#c1121f" }}>{patient.blood_group}</span>
          </div>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button onClick={rebuild} disabled={building} style={{
            background: "rgba(59,130,246,.15)", border: "1px solid #3b82f6", color: "#3b82f6",
            borderRadius: 6, padding: "6px 14px", cursor: "pointer", fontSize: 12, fontFamily: "'DM Sans', sans-serif",
          }}>
            {building ? "Building…" : "Rebuild Bridge"}
          </button>
          <button onClick={onClose} style={{ background: "none", border: "1px solid #1e1e2e", color: "#b0b8c1", borderRadius: 6, padding: "6px 12px", cursor: "pointer", fontSize: 12 }}>✕</button>
        </div>
      </div>

      {bridge.length === 0 && (
        <div style={{ color: "#333", fontSize: 13, textAlign: "center", padding: 24 }}>
          No bridge mapped yet — click Rebuild Bridge
        </div>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {bridge.map((d, i) => {
          const consent = (d.consent_status || "pending").toLowerCase();
          const color = CONSENT_COLOR[consent] || "#888";
          return (
            <div key={d.donor_id || i} style={{ background: "#13131a", borderRadius: 7, padding: "10px 14px", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                <div style={{ width: 24, height: 24, borderRadius: "50%", background: i < 3 ? "rgba(193,18,31,.2)" : "#1e1e2e", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 11, color: i < 3 ? "#c1121f" : "#b0b8c1", fontWeight: 700 }}>
                  {d.rank || i + 1}
                </div>
                <div>
                  <div style={{ fontSize: 13 }}>{d.name || (d.donor_id || "").slice(0, 12) + "…"}</div>
                  <div style={{ fontSize: 11, color: "#b0b8c1" }}>{d.blood_group} · {d.distance_km ?? "—"} km</div>
                </div>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
                <div style={{ textAlign: "right" }}>
                  <div style={{ fontSize: 12, color: "#f0ede8", fontWeight: 600 }}>{d.score ?? d.final_score ?? "—"}</div>
                  <div style={{ fontSize: 10, color: "#b0b8c1" }}>score</div>
                </div>
                <div style={{ fontSize: 11, color, background: `${color}18`, padding: "3px 8px", borderRadius: 4 }}>
                  ● {consent}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Legend */}
      <div style={{ display: "flex", gap: 16, marginTop: 14, paddingTop: 14, borderTop: "1px solid #1e1e2e" }}>
        {[["#22c55e", "Confirmed"], ["#f59e0b", "Pending"], ["#ef4444", "Declined"], ["#888", "Later"]].map(([c, l]) => (
          <div key={l} style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 11, color: "#b0b8c1" }}>
            <span style={{ width: 6, height: 6, borderRadius: "50%", background: c, display: "inline-block" }} />{l}
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Patients() {
  const [patients, setPatients] = useState([]);
  const [selected, setSelected] = useState(null);
  const [search, setSearch] = useState("");

  useEffect(() => {
    api.listPatients().then((d) => setPatients(Array.isArray(d) ? d : [])).catch(() => {});
  }, []);

  const filtered = patients.filter((p) =>
    p.blood_group?.toLowerCase().includes(search.toLowerCase()) ||
    p.id?.toLowerCase().includes(search.toLowerCase())
  );

  const daysUntil = (dateStr) => {
    if (!dateStr) return null;
    const diff = Math.ceil((new Date(dateStr) - new Date()) / 86400000);
    return diff;
  };

  return (
    <div>
      <h1 style={{ fontFamily: "'Syne', sans-serif", fontSize: 26, fontWeight: 800, letterSpacing: "-.03em", marginBottom: 24 }}>
        Patients
      </h1>

      <div style={{ display: "grid", gridTemplateColumns: selected ? "1fr 1fr" : "1fr", gap: 20 }}>
        {/* Patient list */}
        <div style={CARD}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
            <div style={{ fontSize: 12, color: "#888", letterSpacing: ".06em", textTransform: "uppercase" }}>
              Active Patients ({filtered.length})
            </div>
            <input
              placeholder="Search blood group / ID…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{ background: "#13131a", border: "1px solid #1e1e2e", borderRadius: 6, padding: "6px 10px", color: "#f0ede8", fontSize: 12, fontFamily: "'DM Sans', sans-serif", outline: "none", width: 200 }}
            />
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 6, maxHeight: 520, overflowY: "auto" }}>
            {filtered.map((p) => {
              const days = daysUntil(p.expected_next_transfusion_date);
              const urgent = days !== null && days <= 5;
              const isSelected = selected?.id === p.id;
              return (
                <div key={p.id} onClick={() => setSelected(isSelected ? null : p)} style={{
                  background: isSelected ? "rgba(59,130,246,.08)" : "#13131a",
                  border: `1px solid ${isSelected ? "#3b82f6" : urgent ? "rgba(239,68,68,.3)" : "#1e1e2e"}`,
                  borderRadius: 7, padding: "12px 14px", cursor: "pointer",
                  display: "flex", justifyContent: "space-between", alignItems: "center",
                  transition: "all .15s",
                }}>
                  <div>
                    <div style={{ fontSize: 12, color: "#b0b8c1", marginBottom: 2 }}>{p.id.slice(0, 16)}…</div>
                    <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                      <span style={{ background: "rgba(193,18,31,.15)", color: "#c1121f", padding: "2px 7px", borderRadius: 4, fontWeight: 600, fontSize: 12 }}>{p.blood_group}</span>
                      <span style={{ fontSize: 11, color: "#b0b8c1" }}>Every {p.frequency_in_days}d · {p.quantity_required} unit</span>
                    </div>
                  </div>
                  <div style={{ textAlign: "right" }}>
                    {days !== null && (
                      <div style={{ fontSize: 12, color: urgent ? "#ef4444" : days <= 10 ? "#f59e0b" : "#22c55e", fontWeight: 600 }}>
                        {days < 0 ? `${Math.abs(days)}d overdue` : `in ${days}d`}
                      </div>
                    )}
                    <div style={{ fontSize: 10, color: "#b0b8c1" }}>next transfusion</div>
                  </div>
                </div>
              );
            })}
            {filtered.length === 0 && (
              <div style={{ color: "#333", textAlign: "center", padding: 32, fontSize: 13 }}>No patients found</div>
            )}
          </div>
        </div>

        {/* Bridge panel */}
        {selected && <BridgePanel patient={selected} onClose={() => setSelected(null)} />}
      </div>
    </div>
  );
}
