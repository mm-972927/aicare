// src/BridgeMatrix.jsx
import { useState, useEffect } from "react";
import { api } from "./api";

const CARD = { background: "#0f0f16", border: "1px solid #1e1e2e", borderRadius: 10, padding: "20px 24px" };
const INNER_TILE = { background: "#13131a", border: "1px solid #191924", borderRadius: 8, padding: "14px 18px", cursor: "pointer", transition: "all 0.2s" };

export default function BridgeMatrix() {
  const [patients, setPatients] = useState([]);
  const [activePatient, setActivePatient] = useState(null);
  const [bridgeData, setBridgeData] = useState([]);
  const [loadingBridge, setLoadingBridge] = useState(false);

  // Load patient register on initial layout render
  useEffect(() => {
    api.listPatients()
      .then((data) => {
        setPatients(data || []);
        if (data && data.length > 0) {
          handleSelectPatient(data[0]);
        }
      })
      .catch((err) => console.error("Error loading registry roster:", err));
  }, []);

  const handleSelectPatient = async (patient) => {
    setActivePatient(patient);
    setLoadingBridge(true);
    try {
      const roster = await api.getBridge(patient.id);
      setBridgeData(roster || []);
    } catch (e) {
      setBridgeData([]);
    } finally {
      setLoadingBridge(false);
    }
  };

  // Helper method to analyze active 4-month cycle status variables
  const calculateCycleTimeline = (patient) => {
    if (!patient.expected_next_transfusion_date) return { label: "Cycle Pending Initialization", pct: 0, color: "#888" };
    
    const nextDate = new Date(patient.expected_next_transfusion_date);
    const today = new Date();
    const diffTime = nextDate - today;
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    
    if (diffDays < 0) {
      return { label: `🚨 Transfusion Overdue by ${Math.abs(diffDays)} Days`, pct: 100, color: "#ef4444" };
    } else if (diffDays <= 7) {
      return { label: `⚡ Critical Window: Transfusion in ${diffDays} Days`, pct: 85, color: "#f59e0b" };
    }
    return { label: `✔ Stable: Next Transfusion in ${diffDays} Days`, pct: 40, color: "#22c55e" };
  };

  return (
    <div>
      {/* Header section */}
      <div style={{ marginBottom: 24 }}>
        <h2 style={{ fontFamily: "'Syne', sans-serif", fontSize: 24, fontWeight: 800, letterSpacing: "-.02em" }}>
          🛡 Patient Bridge Matrix Tracker
        </h2>
        <div style={{ fontSize: 12, color: "#555", marginTop: 4 }}>
          Live verification of 4-month cycles mapping continuous support donors.
        </div>
      </div>

      {/* Two Column Dashboard Grid Split */}
      <div style={{ display: "grid", gridTemplateColumns: "280px 1fr", gap: 24, alignItems: "start" }}>
        
        {/* LEFT PANEL: Patient Selection Register */}
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div style={{ ...CARD, padding: "16px" }}>
            <div style={{ fontSize: 11, color: "#888", fontWeight: 600, textTransform: "uppercase", letterSpacing: ".06em", marginBottom: 14 }}>
              Thalassemia Register ({patients.length})
            </div>
            
            <div style={{ display: "flex", flexDirection: "column", gap: 10, maxHeight: "70vh", overflowY: "auto" }}>
              {patients.map((p) => {
                const isSelected = activePatient?.id === p.id;
                return (
                  <div key={p.id} onClick={() => handleSelectPatient(p)}
                    style={{
                      ...INNER_TILE,
                      borderColor: isSelected ? "#c1121f" : "#191924",
                      background: isSelected ? "#1c1214" : "#13131a",
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <span style={{ fontWeight: 600, color: isSelected ? "#f0ede8" : "#888", fontSize: 13 }}>
                        ID: {p.id.slice(0, 8)}...
                      </span>
                      <span style={{ background: "rgba(193,18,31,.15)", color: "#c1121f", padding: "1px 6px", borderRadius: 4, fontSize: 10, fontWeight: 700 }}>
                        {p.blood_group}
                      </span>
                    </div>
                    <div style={{ fontSize: 11, color: "#555", marginTop: 6 }}>
                      Every {p.frequency_in_days || 21} Days
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* RIGHT PANEL: Selected Patient Live Details Sheet */}
        <div style={{ display: "flex", flexDirection: "column", gap: 24, minWidth: 0 }}>
          {activePatient ? (
            <>
              {/* Dynamic Cycle Pipeline State Header */}
              <div style={CARD}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 16 }}>
                  <div>
                    <span style={{ fontSize: 10, background: "#1e1e2e", padding: "3px 8px", borderRadius: 4, color: "#aaa", textTransform: "uppercase" }}>
                      Active Matrix Context Node
                    </span>
                    <h3 style={{ 
                        fontFamily: "'Syne', sans-serif", 
                        fontSize: 10, 
                        fontWeight: 800, 
                        marginTop: 6, 
                        color: "#f0ede8",
                        wordBreak: "break-all",   // Forces long string hashes to wrap onto the next line
                        whiteSpace: "normal",     // Explicitly allows wrapping behavior
                        lineHeight: "1.3"
                        }}>
                        Patient Context: <span style={{ color: "#aaa", fontSize: 10 }}>#{activePatient.id}</span>
                    </h3>
                  </div>
                  <div style={{ textAlign: "right" }}>
                    <div style={{ fontSize: 11, color: "#555" }}>Target Blood Type</div>
                    <div style={{ fontSize: 18, fontWeight: 700, color: "#c1121f" }}>{activePatient.blood_group}</div>
                  </div>
                </div>

                {/* Progress cycle bar component layout */}
                {(() => {
                  const status = calculateCycleTimeline(activePatient);
                  return (
                    <div style={{ background: "#13131a", borderRadius: 8, padding: 14, border: "1px solid #1e1e2e" }}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, marginBottom: 6 }}>
                        <span style={{ color: "#aaa" }}>Current 4-Month Stream Timeline State:</span>
                        <span style={{ color: status.color, fontWeight: 600 }}>{status.label}</span>
                      </div>
                      <div style={{ width: "100%", height: 6, background: "#0a0a0f", borderRadius: 3, overflow: "hidden" }}>
                        <div style={{ width: `\${status.pct}%`, height: "100%", background: status.color, transition: "width 0.3s" }} />
                      </div>
                    </div>
                  );
                })()}
              </div>

              {/* Connected 8-10 Bridge Donors Details Table */}
              <div style={CARD}>
                <div style={{ fontSize: 11, color: "#888", fontWeight: 600, textTransform: "uppercase", letterSpacing: ".06em", marginBottom: 14 }}>
                  Mapped 8–10 Safety Net Bridge Donors Pool
                </div>

                {loadingBridge ? (
                  <div style={{ textAlign: "center", color: "#555", padding: "40px 0", fontSize: 13 }}>
                    Executing distance & reliability verification matrix...
                  </div>
                ) : bridgeData.length > 0 ? (
                  /* overflowX: "auto" wrapper prevents the table columns from breaking out of bounds */
                  <div style={{ width: "100%", overflowX: "auto" }}>
                    <table style={{ width: "100%", textAlign: "left", borderCollapse: "collapse" }}>
                      <thead>
                        <tr style={{ color: "#555", fontSize: 12, borderBottom: "1px solid #1e1e2e" }}>
                          <th style={{ paddingBottom: 12, fontWeight: 500, width: "70px" }}>Rank</th>
                          <th style={{ paddingBottom: 12, fontWeight: 500 }}>Donor Reference ID</th>
                          <th style={{ paddingBottom: 12, fontWeight: 500, width: "110px" }}>Blood Group</th>
                          <th style={{ paddingBottom: 12, fontWeight: 500, textAlign: "right", width: "130px" }}>Match Score</th>
                          <th style={{ paddingBottom: 12, fontWeight: 500, textAlign: "right", width: "150px" }}>Willingness Status</th>
                        </tr>
                      </thead>
                      <tbody>
                        {bridgeData.map((slot) => {
                          // Normalize parsing status parameters safely
                          const rawStatus = (slot.consent_status || "pending").toLowerCase();
                          
                          let badgeColor = "#f59e0b"; // fallback for pending/later
                          if (rawStatus === "yes" || rawStatus === "confirmed") badgeColor = "#22c55e";
                          if (rawStatus === "no") badgeColor = "#ef4444";

                          return (
                            <tr key={slot.id || slot.donor_id} style={{ borderBottom: "1px solid #13131a", fontSize: 13 }}>
                              <td style={{ padding: "14px 0", fontWeight: 700, color: "#c1121f" }}>
                                #{slot.priority_rank || "—"}
                              </td>
                              <td style={{ color: "#aaa", fontFamily: "monospace", letterSpacing: "0.01em" }}>
                                {slot.donor_id || "Unknown Code"}
                              </td>
                              <td>
                                <span style={{ background: "rgba(193,18,31,.12)", color: "#c1121f", padding: "2px 6px", borderRadius: 4, fontSize: 11, fontWeight: 600 }}>
                                  {activePatient.blood_group}
                                </span>
                              </td>
                              <td style={{ textAlign: "right", color: "#22c55e", fontWeight: 600 }}>
                                {slot.score ? `${Number(slot.score).toFixed(1)}%` : "0.0%"}
                              </td>
                              <td style={{ textAlign: "right" }}>
                                <span style={{ color: badgeColor, fontSize: 12, textTransform: "uppercase", fontWeight: 700 }}>
                                  ● {rawStatus}
                                </span>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div style={{ background: "#13131a", borderRadius: 8, padding: 24, textAlign: "center", border: "1px solid #1e1e2e" }}>
                    <div style={{ color: "#aaa", fontSize: 13, marginBottom: 8 }}>No pre-mapped 4-month bridge infrastructure detected.</div>
                    <div style={{ fontSize: 11, color: "#555" }}>Go to the main Patients tab to run the automated mapping sequence for this record.</div>
                  </div>
                )}
              </div>
            </>
          ) : (
            <div style={{ ...CARD, textAlign: "center", padding: 48, color: "#555", fontSize: 14 }}>
              Select a Thalassemia tracking point from the left register panel view.
            </div>
          )}
        </div>

      </div>
    </div>
  );
}