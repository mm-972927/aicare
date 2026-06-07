const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

const get = (path) => fetch(`${BASE}${path}`).then((r) => r.json());
const post = (path, body) =>
  fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }).then((r) => r.json());
const patch = (path, body) =>
  fetch(`${BASE}${path}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }).then((r) => r.json());

export const api = {
  // Admin
  dashboard: () => get("/admin/dashboard"),
  bloodGroupStats: () => get("/admin/blood-group-stats"),
  donorIntelligence: () => get("/admin/donor-intelligence"),
  escalate: (id) => post(`/admin/escalate/${id}`, {}),

  // Requests
  listRequests: (status, emergency) => {
    const p = new URLSearchParams();
    if (status) p.set("status", status);
    if (emergency != null) p.set("is_emergency", emergency);
    return get(`/requests?${p}`);
  },
  createRequest: (data) => post("/requests/", data),
  updateRequestStatus: (id, status) => patch(`/requests/${id}/status?status=${status}`, {}),

  // Patients
  listPatients: () => get("/patients/"),
  getPatient: (id) => get(`/patients/${id}`),
  getBridge: (id) => get(`/patients/${id}/bridge`),
  buildBridge: (id) => post(`/patients/${id}/build-bridge`, {}),

  // Donors
  listDonors: (params = {}) => {
    const p = new URLSearchParams(params);
    return get(`/donors/?${p}`);
  },
  getDonorNotifications: (id) => get(`/donors/${id}/notifications`),

  // Notifications
  recordResponse: (logId, response) =>
    post(`/notifications/${logId}/respond?response=${response}`, {}),
  triggerCycle: () => post("/notifications/trigger-cycle", {}),
};
