/* Static demo of FoodDelivery SaaS — data lives in localStorage (this browser only). */

const LS_KEY = "foodsaas_demo_v1";

const SEED = {
  users: [
    { username: "admin_lb", password: "DemoPass123!", role: "admin", tenant: "Lahore Bites" },
    { username: "rest_lb", password: "DemoPass123!", role: "restaurant", tenant: "Lahore Bites" },
    { username: "rider_lb", password: "DemoPass123!", role: "rider", tenant: "Lahore Bites" },
    { username: "cust_lb", password: "DemoPass123!", role: "customer", tenant: "Lahore Bites" },
  ],
  restaurants: [
    { id: 1, name: "Lahore Karahi House", cuisine: "Pakistani", address: "Gulberg III, Lahore" },
    { id: 2, name: "Cheezious", cuisine: "Pizza", address: "Johar Town, Lahore" },
    { id: 3, name: "Bundu Khan", cuisine: "BBQ", address: "MM Alam Road, Lahore" },
  ],
  orders: [
    { id: 101, customer: "Sara Customer", restaurant: "Lahore Karahi House", status: "placed", total: 1550 },
    { id: 102, customer: "Bilal Ahmed", restaurant: "Cheezious", status: "delivered", total: 2400 },
  ],
};

function loadDB() {
  try {
    const raw = localStorage.getItem(LS_KEY);
    if (raw) return JSON.parse(raw);
  } catch (e) { /* corrupted storage: reseed below */ }
  localStorage.setItem(LS_KEY, JSON.stringify(SEED));
  return SEED;
}
function saveDB(db) { localStorage.setItem(LS_KEY, JSON.stringify(db)); }

let STATE = { user: null, tab: null };

function esc(str) {
  return String(str ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

const TABS = {
  admin: ["dashboard", "restaurants", "orders", "users"],
  restaurant: ["dashboard", "restaurants", "orders"],
  rider: ["orders"],
  customer: ["restaurants", "orders"],
};

function showAuth() {
  document.getElementById("auth-screen").classList.remove("hidden");
  document.getElementById("app-shell").classList.add("hidden");
  document.getElementById("user-bar").classList.add("hidden");
}

function showApp() {
  document.getElementById("auth-screen").classList.add("hidden");
  document.getElementById("app-shell").classList.remove("hidden");
  document.getElementById("user-bar").classList.remove("hidden");
  document.getElementById("user-badge").textContent =
    `${STATE.user.username} (${STATE.user.role}) — ${STATE.user.tenant}`;

  const tabs = TABS[STATE.user.role] || ["dashboard"];
  const nav = document.getElementById("nav-menu");
  nav.innerHTML = tabs.map((t, i) => `<button type="button" data-tab="${t}" class="${i === 0 ? "active" : ""}">${esc(t)}</button>`).join("");
  nav.querySelectorAll("button").forEach((btn) => {
    btn.addEventListener("click", () => {
      nav.querySelectorAll("button").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderTab(btn.dataset.tab);
    });
  });
  renderTab(tabs[0]);
}

function renderTab(tab) {
  STATE.tab = tab;
  const db = loadDB();
  const el = document.getElementById("screen-container");

  if (tab === "dashboard") {
    const delivered = db.orders.filter((o) => o.status === "delivered");
    const revenue = delivered.reduce((s, o) => s + o.total, 0);
    el.innerHTML = `
      <h2>Dashboard — ${esc(STATE.user.tenant)}</h2>
      <div class="kpi-grid">
        <div class="kpi"><div>Restaurants</div><div class="val">${db.restaurants.length}</div></div>
        <div class="kpi"><div>Users</div><div class="val">${db.users.length}</div></div>
        <div class="kpi"><div>Total orders</div><div class="val">${db.orders.length}</div></div>
        <div class="kpi"><div>Revenue (PKR)</div><div class="val">${revenue.toLocaleString()}</div></div>
      </div>
      <p class="muted">Demo data only — stored in this browser.</p>`;
    return;
  }

  if (tab === "restaurants") {
    el.innerHTML = `
      <h2>Restaurants</h2>
      <div class="rest-grid">
        ${db.restaurants.map((r) => `
          <div class="rest-card">
            <div class="rest-card-body">
              <span class="badge">${esc(r.cuisine)}</span>
              <h3 class="rest-card-title">${esc(r.name)}</h3>
              <p class="muted" style="margin:0">${esc(r.address)}</p>
            </div>
          </div>`).join("")}
      </div>`;
    return;
  }

  if (tab === "orders") {
    const next = { placed: "accepted", accepted: "picked", picked: "delivered" };
    el.innerHTML = `
      <h2>Orders</h2>
      <div class="card table-wrap">
        <table>
          <thead><tr><th>ID</th><th>Customer</th><th>Restaurant</th><th>Status</th><th>Total (PKR)</th><th>Actions</th></tr></thead>
          <tbody>
            ${db.orders.map((o) => `
              <tr>
                <td>${o.id}</td><td>${esc(o.customer)}</td><td>${esc(o.restaurant)}</td>
                <td>${esc(o.status)}</td><td>${o.total.toLocaleString()}</td>
                <td>${next[o.status] && STATE.user.role !== "customer"
                  ? `<button type="button" class="btn btn-primary" data-advance="${o.id}">Mark ${next[o.status]}</button>` : "—"}</td>
              </tr>`).join("")}
          </tbody>
        </table>
      </div>`;
    el.querySelectorAll("[data-advance]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const db2 = loadDB();
        const o = db2.orders.find((x) => x.id === Number(btn.dataset.advance));
        if (!o) return;
        o.status = next[o.status];
        saveDB(db2);
        renderTab("orders");
      });
    });
    return;
  }

  if (tab === "users") {
    el.innerHTML = `
      <h2>Users and roles</h2>
      <div class="card table-wrap">
        <table>
          <thead><tr><th>Username</th><th>Role</th><th>Tenant</th></tr></thead>
          <tbody>
            ${db.users.map((u) => `<tr><td>${esc(u.username)}</td><td>${esc(u.role)}</td><td>${esc(u.tenant)}</td></tr>`).join("")}
          </tbody>
        </table>
      </div>`;
  }
}

document.getElementById("login-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const errEl = document.getElementById("auth-error");
  errEl.classList.add("hidden");
  const db = loadDB();
  const uname = document.getElementById("login-username").value.trim();
  const pass = document.getElementById("login-password").value;
  const user = db.users.find((u) => u.username === uname && u.password === pass);
  if (!user) {
    errEl.textContent = "Invalid username or password.";
    errEl.classList.remove("hidden");
    return;
  }
  STATE.user = user;
  showApp();
});

document.getElementById("btn-logout").addEventListener("click", () => {
  STATE.user = null;
  showAuth();
});

showAuth();