// src/Requests.jsx
import { useState, useEffect } from "react";
import { api } from "./api";

const CARD = { background: "#0f0f16", border: "1px solid #1e1e2e", borderRadius: 10, padding: "20px 24px" };
const INPUT = {
  background: "#13131a", border: "1px solid #1e1e2e", borderRadius: 6, padding: "9px 12px",
  color: "#f0ede8", fontSize: 13, width: "100%", fontFamily: "'DM Sans', sans-serif", outline: "none",
};
const STATUS_COLOR = { open: "#f59e0b", matched: "#3b82f6", fulfilled: "#22c55e", escalated: "#ef4444" };
const BLOOD_GROUPS = ["A Positive","A Negative","B Positive","B Negative","O Positive","O Negative","AB Positive","AB Negative"];

const EMPTY = { 
  blood_group: "O Positive", hospital: "", location: "", pincode: "",
  latitude: "", longitude: "", units_required: 1, is_emergency: false, date_needed: "" 
};

export default function Requests() {
  const [requests, setRequests] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [filter, setFilter] = useState("all");

  // Geocoding & Confirmation states
  const [geoStatus, setGeoStatus] = useState(""); // loading, success, error
  const [isLocationConfirmed, setIsLocationConfirmed] = useState(null); // null, true, false

  const load = async () => {
  // Use simple matching quotes without the backslashes
  const status = filter === "all" ? undefined : filter; 
  const data = await api.listRequests(status).catch(() => []);
  setRequests(data || []);
  };

  useEffect(() => { load(); }, [filter]);

  // Automated Coordinate Pull Lookup Sequence
  const performGeocodeLookup = async (searchString) => {
    if (!searchString || searchString.trim().length < 3) return;
    setGeoStatus("Fetching coordinates...");
    try {
      const response = await fetch(
        `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(searchString)}&limit=1`
      );
      const data = await response.json();
      if (data && data.length > 0) {
        setForm(prev => ({
          ...prev,
          latitude: parseFloat(data[0].lat),
          longitude: parseFloat(data[0].lon)
        }));
        setGeoStatus("Coordinates found!");
        setIsLocationConfirmed(null); // Force re-verify choice box
      } else {
        setGeoStatus("Location not found. Please review or use Pincode fallback.");
      }
    } catch (error) {
      setGeoStatus("Geocoding lookup timed out.");
    }
  };

  // Trigger coordinate lookup when admin finishes typing context location description
  const handleLocationBlur = () => {
    if (form.location) {
      performGeocodeLookup(form.location);
    }
  };

  // Trigger lookup when fallback pincode is updated
  const handlePincodeBlur = () => {
    if (form.pincode) {
      performGeocodeLookup(`${form.pincode}, India`);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.latitude || !form.longitude) {
      alert("Please ensure valid latitude and longitude coordinates are pinned before processing.");
      return;
    }
    setLoading(true);
    const payload = {
      ...form,
      latitude: parseFloat(form.latitude),
      longitude: parseFloat(form.longitude),
      date_needed: form.date_needed ? new Date(form.date_needed).toISOString() : null
    };
    
    const res = await api.createRequest(payload).catch(() => null);
    setLoading(false);
    if (res) {
      setResult(res);
      setForm(EMPTY);
      setIsLocationConfirmed(null);
      setGeoStatus("");
      load();
    } else {
      alert("Failed to submit critical blood registry request.");
    }
  };

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <h2 style={{ fontFamily: "'Syne', sans-serif", fontSize: 24, fontWeight: 800, letterSpacing: "-.02em" }}>
          💉 Transfusion Requests Hub
        </h2>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24, alignItems: "start" }}>
        
        {/* CREATE REQUEST ENTRY PANEL */}
        <div style={CARD}>
          <h3 style={{ fontFamily: "'Syne', sans-serif", fontSize: 16, fontWeight: 700, marginBottom: 16 }}>
            Log New Emergency Dispatch Request
          </h3>
          
          <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div>
              <label style={{ fontSize: 11, color: "#888", display: "block", marginBottom: 6 }}>Target Blood Group Required</label>
              <select value={form.blood_group} onChange={e => setForm({...form, blood_group: e.target.value})} style={INPUT}>
                {BLOOD_GROUPS.map(g => <option key={g} value={g}>{g}</option>)}
              </select>
            </div>

            <div>
              <label style={{ fontSize: 11, color: "#888", display: "block", marginBottom: 6 }}>Medical Center / Hospital Destination</label>
              <input type="text" placeholder="e.g. Apollo Hospital Main Block" required
                value={form.hospital} onChange={e => setForm({...form, hospital: e.target.value})} style={INPUT} />
            </div>

            {/* LOCATION TARGET FIELD (Triggers automatic parsing on focus blur) */}
            <div>
              <label style={{ fontSize: 11, color: "#888", display: "block", marginBottom: 6 }}>
                City & State Target Location
              </label>
              <input type="text" placeholder="e.g. Hyderabad, Telangana" required
                value={form.location} 
                onChange={e => setForm({...form, location: e.target.value})} 
                onBlur={handleLocationBlur}
                style={INPUT} 
              />
              {geoStatus && (
                <div style={{ fontSize: 11, color: "#f59e0b", marginTop: 4, fontStyle: "italic" }}>
                  ℹ {geoStatus}
                </div>
              )}
            </div>

            {/* VISUAL MAP AND EXPLICIT CONFIRMATION CONDITIONAL BLOCK */}
            {/* VISUAL MAP AND EXPLICIT CONFIRMATION CONDITIONAL BLOCK */}
{form.latitude && form.longitude && (
  <div style={{ background: "#13131a", padding: 12, borderRadius: 8, border: "1px solid #1e1e2e" }}>
    <div style={{ fontSize: 11, color: "#888", marginBottom: 8, fontWeight: 600 }}>
      🗺 Visual Map Verification Anchor
    </div>
    
    {/* Corrected OpenStreetMap Embed URL Pattern with proper coordinate point markers */}
    <iframe
      title="Location Anchor Verification"
      width="100%"
      height="180"
      style={{ border: "1px solid #1e1e2e", borderRadius: 6, marginBottom: 12 }}
      src={`https://maps.google.com/maps?q=${form.latitude},${form.longitude}&z=14&output=embed`}
    />

    <div style={{ fontSize: 12, color: "#aaa", marginBottom: 8, display: "flex", justifyContent: "space-between" }}>
      <span>Lat: {Number(form.latitude).toFixed(4)} | Lon: {Number(form.longitude).toFixed(4)}</span>
      <span style={{ color: "#22c55e", fontWeight: 600 }}>Mapped Engine Active</span>
    </div>

    <div style={{ display: "flex", alignItems: "center", gap: 12, marginTop: 10, borderTop: "1px solid #1e1e2e", paddingTop: 10 }}>
      <span style={{ fontSize: 12, fontWeight: 600, color: "#f0ede8" }}>Is this map point correct?</span>
      <button type="button" onClick={() => setIsLocationConfirmed(true)}
        style={{
          background: isLocationConfirmed === true ? "#22c55e" : "#1a1a24",
          color: isLocationConfirmed === true ? "#000" : "#aaa",
          border: "none", padding: "4px 12px", borderRadius: 4, cursor: "pointer", fontSize: 11, fontWeight: 700
        }}>Yes</button>
      <button type="button" onClick={() => setIsLocationConfirmed(false)}
        style={{
          background: isLocationConfirmed === false ? "#ef4444" : "#1a1a24",
          color: isLocationConfirmed === false ? "#fff" : "#aaa",
          border: "none", padding: "4px 12px", borderRadius: 4, cursor: "pointer", fontSize: 11, fontWeight: 700
        }}>No</button>
         </div>
          </div>
          )}
            

            {/* FALLBACK PINCODE ENTRY BLOCK (Revealed explicitly on "No" choice interaction) */}
            {isLocationConfirmed === false && (
              <div style={{ background: "rgba(239,68,68,0.04)", padding: 14, borderRadius: 8, border: "1px solid rgba(239,68,68,0.2)" }}>
                <label style={{ fontSize: 11, color: "#ef4444", display: "block", marginBottom: 6, fontWeight: 600 }}>
                  ⚠️ Fallback Area Pincode Override
                </label>
                <input type="text" placeholder="Enter 6-Digit Pincode (e.g. 500001)" 
                  value={form.pincode} 
                  onChange={e => setForm({...form, pincode: e.target.value})}
                  onBlur={handlePincodeBlur}
                  style={{ ...INPUT, borderColor: "#ef4444" }} 
                />
                <span style={{ fontSize: 10, color: "#b0b8c1", display: "block", marginTop: 4 }}>
                  Tab out or click away from the pincode block to recalibrate tracking pins.
                </span>
              </div>
            )}

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
              <div>
                <label style={{ fontSize: 11, color: "#888", display: "block", marginBottom: 6 }}>Units Required</label>
                <input type="number" min="1" max="10" required
                  value={form.units_required} onChange={e => setForm({...form, units_required: parseInt(e.target.value)})} style={INPUT} />
              </div>
              <div>
                <label style={{ fontSize: 11, color: "#888", display: "block", marginBottom: 6 }}>Timeline Target Date</label>
                <input type="datetime-local" required
                  value={form.date_needed} onChange={e => setForm({...form, date_needed: e.target.value})} style={INPUT} />
              </div>
            </div>

            <div style={{ margin: "6px 0", display: "flex", alignItems: "center", gap: 8 }}>
              <input type="checkbox" id="emergency" checked={form.is_emergency}
                onChange={e => setForm({...form, is_emergency: e.target.checked})}
                style={{ width: 15, height: 15, accentColor: "#c1121f" }} />
              <label htmlFor="emergency" style={{ fontSize: 13, fontWeight: 600, color: "#ef4444", cursor: "pointer" }}>
                🚨 Flag as Emergency Broadcast Call
              </label>
            </div>

            <button type="submit" disabled={loading || isLocationConfirmed === false}
              style={{
                background: "#c1121f", color: "#f0ede8", border: "none", borderRadius: 6, padding: "12px",
                fontWeight: 700, cursor: (loading || isLocationConfirmed === false) ? "not-allowed" : "pointer", opacity: (loading || isLocationConfirmed === false) ? 0.5 : 1, transition: "background .2s"
              }}>
              {loading ? "Broadcasting matching channels..." : "Deploy Active Dispatch Ring"}
            </button>
          </form>

          {result && (
            <div style={{ marginTop: 16, background: "#13131a", padding: 12, borderRadius: 6, border: "1px solid #22c55e", fontSize: 12 }}>
              <div style={{ color: "#22c55e", fontWeight: 600, marginBottom: 4 }}>✓ Live Request Generated Successfully!</div>
              <div style={{ color: "#aaa" }}>Request reference record tracking code: #{result.id || result.request?.id}</div>
              <div style={{ color: "#b0b8c1", fontSize: 11, marginTop: 2 }}>{result.matched_donors?.length || 0} active cluster donors placed in target priority channels.</div>
            </div>
          )}
        </div>

        {/* RECENT DISPATCH REQUESTS INDEX MONITOR */}
        <div style={CARD}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
            <h3 style={{ fontFamily: "'Syne', sans-serif", fontSize: 16, fontWeight: 700 }}>Active Fleet Monitor</h3>
            <select value={filter} onChange={e => setFilter(e.target.value)}
              style={{ ...INPUT, width: "auto", padding: "4px 8px", height: "auto" }}>
              <option value="all">Display All Systems</option>
              <option value="open">Open Logs</option>
              <option value="matched">Matched Pools</option>
              <option value="fulfilled">Fulfilled Targets</option>
              <option value="escalated">Escalated Channels</option>
            </select>
          </div>

          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", textAlign: "left", borderCollapse: "collapse" }}>
              <thead>
                <tr style={{ color: "#b0b8c1", fontSize: 11, borderBottom: "1px solid #1e1e2e" }}>
                  <th style={{ paddingBottom: 10, fontWeight: 500 }}>ID</th>
                  <th style={{ paddingBottom: 10, fontWeight: 500 }}>Blood</th>
                  <th style={{ paddingBottom: 10, fontWeight: 500 }}>Medical Center</th>
                  <th style={{ paddingBottom: 10, fontWeight: 500 }}>Units</th>
                  <th style={{ paddingBottom: 10, fontWeight: 500 }}>Type</th>
                  <th style={{ paddingBottom: 10, fontWeight: 500, textAlign: "right" }}>Status</th>
                </tr>
              </thead>
              <tbody>
                {requests.slice(0, 15).map((r) => (
                  <tr key={r.id} style={{ borderBottom: "1px solid #13131a", fontSize: 12 }}>
                    <td style={{ padding: "12px 0", color: "#b0b8c1" }}>#{r.id}</td>
                    <td>
                      <span style={{ background: "rgba(193,18,31,.15)", color: "#c1121f", padding: "2px 6px", borderRadius: 4, fontWeight: 600, fontSize: 11 }}>
                        {r.blood_group}
                      </span>
                    </td>
                    <td style={{ color: "#aaa" }}>{r.hospital || "—"}</td>
                    <td style={{ color: "#aaa" }}>{r.units_required}</td>
                    <td>{r.is_emergency ? <span style={{ color: "#ef4444", fontWeight: 600 }}>🚨 High</span> : <span style={{ color: "#b0b8c1" }}>Routine</span>}</td>
                    <td style={{ textAlign: "right" }}>
                      <span style={{ color: STATUS_COLOR[r.status] || "#888", fontWeight: 700, fontSize: 11, textTransform: "uppercase" }}>
                        ● {r.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

      </div>
    </div>
  );
}