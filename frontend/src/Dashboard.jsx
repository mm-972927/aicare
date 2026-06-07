// src/Dashboard.jsx
import { useState, useEffect } from "react";
import { api } from "./api";

const CARD_STYLE = {
  background: "#0f0f16",
  border: "1px solid #1e1e2e",
  borderRadius: 10,
  padding: "20px 24px",
};

const STATUS_COLOR = { open: "#f59e0b", matched: "#3b82f6", fulfilled: "#22c55e", escalated: "#ef4444" };

function StatCard({ label, value, sub, accent }) {
  return (
    <div style={{ ...CARD_STYLE, borderTop: `2px solid ${accent || "#c1121f"}` }}>
      <div style={{ fontSize: 28, fontWeight: 600, fontFamily: "'Syne', sans-serif", color: accent || "#f0ede8" }}>
        {value ?? "—"}
      </div>
      <div style={{ fontSize: 13, color: "#888", marginTop: 4 }}>{label}</div>
      {sub && <div style={{ fontSize: 11, color: "#b0b8c1", marginTop: 6 }}>{sub}</div>}
    </div>
  );
}

export default function Dashboard() {
  const [requests, setRequests] = useState({ total: 0, active: 0, critical: 0, emergency: 0, fulfilled: 0 });
  const [donors, setDonors] = useState({ total: 0, active: 0, eligible_now: 0 });
  const [notifications, setNotifications] = useState({ sent: 0, confirmed: 0, declined: 0 });
  const [bloodStats, setBloodStats] = useState([]);
  const [criticalRequests, setCriticalRequests] = useState([]);

  useEffect(() => {
    // Collect operational data streams from metrics engine
    api.dashboard().then((data) => {
      if (data) {
        setRequests(data.requests || requests);
        setDonors(data.donors || donors);
        setNotifications(data.notifications || notifications);
        setCriticalRequests(data.critical_requests || []);
      }
    }).catch(err => console.error("Metrics engine offline:", err));

    api.bloodGroupStats().then((data) => {
      if (data) setBloodStats(data);
    }).catch(err => console.error("Blood group tracking failure:", err));
  }, []);

  const totalResponses = notifications.confirmed + notifications.declined;
  const responseRate = notifications.sent > 0 ? Math.round((totalResponses / notifications.sent) * 100) : 0;

  // Calculate clean vector properties for the Ring Pie Plot
  const totalNotifs = notifications.sent || 1;
  const confPct = (notifications.confirmed / totalNotifs) * 100;
  const declPct = (notifications.declined / totalNotifs) * 100;
  const pendPct = 100 - confPct - declPct;

  // Math variables for parsing circle dasharrays
  const radius = 50;
  const circ = 2 * Math.PI * radius;
  const strokeConf = (confPct / 100) * circ;
  const strokeDecl = (declPct / 100) * circ;
  const strokePend = (pendPct / 100) * circ;

  return (
    <div>
      {/* Dashboard Top Header Block */}
      <div style={{ marginBottom: 24 }}>
        <h2 style={{ fontFamily: "'Syne', sans-serif", fontSize: 24, fontWeight: 800, letterSpacing: "-.02em" }}>
            Live Operational Intelligence Dashboard
        </h2>
        <div style={{ fontSize: 11, color: "#b0b8c1", marginTop: 4 }}>
          Auto-refreshes every 30s · System Time: {new Date().toLocaleTimeString()}
        </div>
      </div>

      {/* Numerical Stats Grid Layout */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16, marginBottom: 20 }}>
        <StatCard label="Active Requests" value={requests.active} accent="#f59e0b" />
        <StatCard label="Critical / Escalated" value={requests.critical} accent="#ef4444" sub={`${requests.emergency} emergency`} />
        <StatCard label="Donors Notified" value={notifications.sent} accent="#3b82f6" sub={`${notifications.confirmed} confirmed`} />
        <StatCard label="Response Rate" value={`${responseRate}%`} accent="#22c55e" sub={`${donors.eligible_now} eligible now`} />
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16, marginBottom: 24 }}>
        <StatCard label="Total Donors" value={donors.total} sub={`${donors.active} active`} accent="#888" />
        <StatCard label="Fulfilled" value={requests.fulfilled} accent="#22c55e" />
        <StatCard label="Declined" value={notifications.declined} accent="#ef4444" />
        <StatCard label="Total Requests" value={requests.total} accent="#b0b8c1" />
      </div>

      {/* NEW CHARTS VISUALIZATION LAYER ROW */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 340px", gap: 20, marginBottom: 24 }}>
        
        {/* CHART A: Responsive Bar Chart Vector (Eligible Donor Volumes) */}
        <div style={CARD_STYLE}>
          <div style={{ fontSize: 11, color: "#888", fontWeight: 600, textTransform: "uppercase", letterSpacing: ".06em", marginBottom: 16 }}>
            Eligible Backup Donors Volume via Blood Group
          </div>
          
          {bloodStats.length > 0 ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 8 }}>
              {(() => {
                const maxCount = Math.max(...bloodStats.map(d => d.eligible_donors), 1);
                return bloodStats.map((item) => {
                  const percentWidth = (item.eligible_donors / maxCount) * 100;
                  return (
                    <div key={item.blood_group} style={{ display: "flex", alignItems: "center", gap: 12 }}>
                      <div style={{ width: 100, fontSize: 12, fontWeight: 600, color: "#aaa" }}>
                        {item.blood_group}
                      </div>
                      <div style={{ flex: 1, background: "#13131a", height: 16, borderRadius: 4, overflow: "hidden", border: "1px solid #1a1a24" }}>
                        <div style={{ 
                          width: `${percentWidth}%`, 
                          height: "100%", 
                          background: "linear-gradient(90deg, #9b1c1c, #c1121f)",
                          borderRadius: 3,
                          transition: "width 0.5s ease"
                        }} />
                      </div>
                      <div style={{ width: 30, fontSize: 12, fontWeight: 700, color: "#c1121f", textAlign: "right" }}>
                        {item.eligible_donors}
                      </div>
                    </div>
                  );
                });
              })()}
            </div>
          ) : (
            <div style={{ padding: "40px 0", textAlign: "center", color: "#b0b8c1", fontSize: 13 }}>
              No donor distribution matrix logs processed yet.
            </div>
          )}
        </div>

        {/* CHART B: Pure SVG Vector Pie/Donut Chart Plot (Notification Stream State) */}
        <div style={CARD_STYLE}>
          <div style={{ fontSize: 11, color: "#888", fontWeight: 600, textTransform: "uppercase", letterSpacing: ".06em", marginBottom: 14 }}>
            Notification Cycle Allocation
          </div>
          
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", height: "calc(100% - 30px)" }}>
            <svg width="140" height="140" viewBox="0 0 140 140" style={{ transform: "rotate(-90deg)" }}>
              {/* Fallback Empty Base ring tracker */}
              <circle cx="70" cy="70" r={radius} fill="transparent" stroke="#13131a" strokeWidth="16" />
              
              {/* Confirmed Segment - Green */}
              {notifications.confirmed > 0 && (
                <circle cx="70" cy="70" r={radius} fill="transparent" stroke="#22c55e" strokeWidth="16"
                  strokeDasharray={`${strokeConf} ${circ}`} strokeDashoffset={0} />
              )}
              
              {/* Declined Segment - Red */}
              {notifications.declined > 0 && (
                <circle cx="70" cy="70" r={radius} fill="transparent" stroke="#ef4444" strokeWidth="16"
                  strokeDasharray={`${strokeDecl} ${circ}`} strokeDashoffset={-strokeConf} />
              )}
              
              {/* Pending Segment - Orange/Amber */}
              {pendPct > 0 && (
                <circle cx="70" cy="70" r={radius} fill="transparent" stroke="#f59e0b" strokeWidth="16"
                  strokeDasharray={`${strokePend} ${circ}`} strokeDashoffset={-(strokeConf + strokeDecl)} />
              )}
            </svg>

            {/* Custom Interactive Color-Coded Map Labels */}
            <div style={{ display: "flex", width: "100%", justifyContent: "space-between", marginTop: 16, fontSize: 11, borderTop: "1px solid #1e1e2e", paddingTop: 12 }}>
              <div style={{ textAlign: "center" }}>
                <div style={{ color: "#22c55e", fontWeight: 700 }}>{notifications.confirmed}</div>
                <div style={{ color: "#b0b8c1", fontSize: 10 }}>Confirmed</div>
              </div>
              <div style={{ textAlign: "center" }}>
                <div style={{ color: "#f59e0b", fontWeight: 700 }}>{notifications.sent - totalResponses > 0 ? notifications.sent - totalResponses : 0}</div>
                <div style={{ color: "#b0b8c1", fontSize: 10 }}>Pending</div>
              </div>
              <div style={{ textAlign: "center" }}>
                <div style={{ color: "#ef4444", fontWeight: 700 }}>{notifications.declined}</div>
                <div style={{ color: "#b0b8c1", fontSize: 10 }}>Declined</div>
              </div>
            </div>
          </div>
        </div>

      </div>

      {/* CRITICAL ACTIONS MONITOR WORK LIST */}
      <div style={CARD_STYLE}>
        <div style={{ fontSize: 11, color: "#888", fontWeight: 600, textTransform: "uppercase", letterSpacing: ".06em", marginBottom: 14 }}>
          Live Critical Emergency Requests Tracker ({criticalRequests.length})
        </div>

        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", textAlign: "left", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ color: "#b0b8c1", fontSize: 12, borderBottom: "1px solid #1e1e2e" }}>
                <th style={{ paddingBottom: 10, fontWeight: 500 }}>Request ID</th>
                <th style={{ paddingBottom: 10, fontWeight: 500 }}>Target Type</th>
                <th style={{ paddingBottom: 10, fontWeight: 500 }}>Medical Center Base</th>
                <th style={{ paddingBottom: 10, fontWeight: 500 }}>Units Needed</th>
                <th style={{ paddingBottom: 10, fontWeight: 500, textAlign: "right" }}>System State</th>
              </tr>
            </thead>
            <tbody>
              {criticalRequests.map((req) => (
                <tr key={req.id} style={{ borderBottom: "1px solid #13131a", fontSize: 13 }}>
                  <td style={{ padding: "12px 0", color: "#b0b8c1" }}>#{req.id}</td>
                  <td>
                    <span style={{ background: "rgba(193,18,31,.15)", color: "#c1121f", padding: "2px 6px", borderRadius: 4, fontWeight: 600, fontSize: 11 }}>
                      {req.blood_group}
                    </span>
                  </td>
                  <td style={{ color: "#aaa" }}>{req.hospital || "Not Configured"}</td>
                  <td style={{ color: "#aaa" }}>{req.units_required} Units</td>
                  <td style={{ textAlign: "right" }}>
                    <span style={{ color: STATUS_COLOR[req.status] || "#f59e0b", fontWeight: 700, fontSize: 11, textTransform: "uppercase" }}>
                      ● {req.status}
                    </span>
                  </td>
                </tr>
              ))}
              {criticalRequests.length === 0 && (
                <tr>
                  <td colSpan={5} style={{ textAlign: "center", color: "#b0b8c1", padding: "24px 0", fontSize: 12 }}>
                    🟢 Zero critical alerts on monitoring grid nodes.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}