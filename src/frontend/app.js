// Flight Schedule Management System - frontend logic (calls the REST API)
const API = "/api";
let token = null;

const STATUS_COLORS = {
  Scheduled: "secondary", Boarding: "info", Delayed: "warning",
  Cancelled: "danger", Departed: "primary", Arrived: "success",
};

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(API + path, { ...options, headers });
  const body = await res.json();
  return { ok: res.ok, status: res.status, body };
}

async function login() {
  const { ok, body } = await api("/auth/login", {
    method: "POST",
    body: JSON.stringify({
      username: document.getElementById("username").value,
      password: document.getElementById("password").value,
    }),
  });
  const msg = document.getElementById("loginMsg");
  if (!ok) { msg.className = "small mt-2 text-danger"; msg.textContent = body.error; return; }
  token = body.token;
  document.getElementById("who").textContent = `Logged in as ${body.role}`;
  msg.className = "small mt-2 text-success"; msg.textContent = "Login successful";
}

document.getElementById("flightForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const data = Object.fromEntries(new FormData(e.target));
  const { ok, body } = await api("/flights", { method: "POST", body: JSON.stringify(data) });
  const box = document.getElementById("formMsg");
  if (ok) {
    box.innerHTML = `<div class="alert alert-success">${body.message}</div>`;
    e.target.reset();
    loadFlights();
  } else {
    const list = (body.conflicts || []).map((c) => `<li>${c}</li>`).join("");
    box.innerHTML = `<div class="alert alert-danger"><b>${body.error}</b><ul class="mb-0">${list}</ul></div>`;
  }
});

async function setStatus(id, status) {
  const { ok, body } = await api(`/flights/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) });
  if (!ok) alert(body.error);
  loadFlights();
}

async function loadFlights() {
  const q = document.getElementById("search").value.trim();
  const { body } = await api("/flights" + (q ? `?flight_no=${encodeURIComponent(q)}` : ""));
  document.getElementById("flights").innerHTML = body.map((f) => `
    <tr>
      <td><b>${f.flight_no}</b> ${f.priority ? '<span class="badge bg-danger">Priority</span>' : ""}</td>
      <td>${f.origin} → ${f.destination}</td>
      <td>${f.departure.replace("T", " ")}</td>
      <td>${f.arrival.replace("T", " ")}</td>
      <td>${f.aircraft}</td>
      <td>${f.gate || "-"}</td>
      <td><span class="badge bg-${STATUS_COLORS[f.status]}">${f.status}</span></td>
      <td>
        <select class="form-select form-select-sm" onchange="setStatus(${f.id}, this.value)">
          <option>Change status…</option>
          ${Object.keys(STATUS_COLORS).map((s) => `<option>${s}</option>`).join("")}
        </select>
      </td>
    </tr>`).join("");
}

loadFlights();
