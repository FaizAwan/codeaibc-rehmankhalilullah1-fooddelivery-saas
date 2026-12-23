/* Static demo of FoodDelivery SaaS — data lives in localStorage (this browser only). */

let STATE = { user: null, tab: null, cart: { restaurantId: null, restaurantName: "", items: [] }, currentRestaurant: null };

function esc(str) {
  return String(str ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function toast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => t.classList.add("hidden"), 2600);
}

const TABS = {
  admin: ["dashboard", "restaurants", "orders", "users"],
  restaurant: ["dashboard", "orders"],
  rider: ["orders"],
  customer: ["restaurants", "orders"],
};
const TAB_LABELS = { dashboard: "Dashboard", restaurants: "Restaurants", orders: "Orders", users: "Users & Roles" };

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
  nav.innerHTML = tabs
    .map((t, i) => `<button type="button" data-tab="${t}" class="${i === 0 ? "active" : ""}">${esc(TAB_LABELS[t] || t)}</button>`)
    .join("");
  nav.querySelectorAll("button").forEach((btn) => {
    btn.addEventListener("click", () => {
      nav.querySelectorAll("button").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderTab(btn.dataset.tab);
    });
  });
  renderTab(tabs[0]);
}

function statusBadge(status) {
  const cls = status === "delivered" ? "badge-ok" : status === "cancelled" ? "badge-warn" : "";
  return `<span class="badge ${cls}">${esc(status)}</span>`;
}

function renderTab(tab) {
  STATE.tab = tab;
  const db = loadDB();
  const el = document.getElementById("screen-container");

  if (tab === "dashboard") {
    const delivered = db.orders.filter((o) => o.status === "delivered");
    const revenue = delivered.reduce((s, o) => s + o.total, 0);
    const active = db.orders.filter((o) => !["delivered", "cancelled"].includes(o.status)).length;
    el.innerHTML = `
      <h2>Dashboard — ${esc(STATE.user.tenant)}</h2>
      <div class="kpi-grid">
        <div class="kpi"><div>Restaurants</div><div class="val">${db.restaurants.length}</div></div>
        <div class="kpi"><div>Users</div><div class="val">${db.users.length}</div></div>
        <div class="kpi"><div>Total orders</div><div class="val">${db.orders.length}</div></div>
        <div class="kpi"><div>Active orders</div><div class="val">${active}</div></div>
        <div class="kpi"><div>Revenue (PKR)</div><div class="val">${revenue.toLocaleString()}</div></div>
      </div>
      <div class="card table-wrap">
        <h3>Recent orders</h3>
        <table>
          <thead><tr><th>ID</th><th>Customer</th><th>Restaurant</th><th>Status</th><th>Total (PKR)</th></tr></thead>
          <tbody>${db.orders.slice(0, 5).map((o) => `
            <tr><td>${o.id}</td><td>${esc(o.customer)}</td><td>${esc(o.restaurant)}</td><td>${statusBadge(o.status)}</td><td>${o.total.toLocaleString()}</td></tr>`).join("")}
          </tbody>
        </table>
      </div>
      <p class="muted">Demo data only — stored in this browser.</p>`;
    return;
  }

  if (tab === "restaurants") {
    if (STATE.user.role === "customer") { renderCustomerRestaurants(el, db, ""); return; }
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

  if (tab === "orders") { renderOrders(el, db); return; }

  if (tab === "users") {
    el.innerHTML = `
      <h2>Users and roles</h2>
      <div class="card table-wrap">
        <table>
          <thead><tr><th>Username</th><th>Role</th><th>Tenant</th></tr></thead>
          <tbody>${db.users.map((u) => `<tr><td>${esc(u.username)}</td><td>${esc(u.role)}</td><td>${esc(u.tenant)}</td></tr>`).join("")}</tbody>
        </table>
      </div>`;
  }
}

function renderOrders(el, db) {
  const next = { placed: "accepted", accepted: "picked", picked: "delivered" };
  let orders = db.orders;
  if (STATE.user.role === "customer") orders = orders.filter((o) => o.customer === STATE.user.displayName || o.customer === STATE.user.username);
  if (STATE.user.role === "restaurant") orders = orders.filter((o) => db.restaurants.some((r) => r.name === o.restaurant));

  el.innerHTML = `
    <h2>${STATE.user.role === "rider" ? "Deliveries" : STATE.user.role === "customer" ? "My Orders" : "Orders"}</h2>
    <div class="card table-wrap">
      ${orders.length ? `
      <table>
        <thead><tr><th>ID</th><th>Customer</th><th>Restaurant</th><th>Items</th><th>Status</th><th>Total (PKR)</th><th>Actions</th></tr></thead>
        <tbody>
          ${orders.map((o) => `
            <tr>
              <td>${o.id}</td><td>${esc(o.customer)}</td><td>${esc(o.restaurant)}</td>
              <td>${esc(o.items)}</td><td>${statusBadge(o.status)}</td><td>${o.total.toLocaleString()}</td>
              <td>
                ${next[o.status] && STATE.user.role !== "customer"
                  ? `<button type="button" class="btn btn-primary btn-small" data-advance="${o.id}">Mark ${next[o.status]}</button>` : ""}
                ${!["delivered", "cancelled"].includes(o.status)
                  ? `<button type="button" class="btn btn-outline btn-small" data-cancel="${o.id}">Cancel</button>` : "—"}
              </td>
            </tr>`).join("")}
        </tbody>
      </table>` : `<p class="muted">No orders yet.</p>`}
    </div>`;

  el.querySelectorAll("[data-advance]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const db2 = loadDB();
      const o = db2.orders.find((x) => x.id === Number(btn.dataset.advance));
      if (!o) return;
      o.status = next[o.status];
      saveDB(db2);
      toast(`Order #${o.id} marked ${o.status}`);
      renderTab("orders");
    });
  });
  el.querySelectorAll("[data-cancel]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const reason = prompt("Reason for cancelling this order:");
      if (!reason) return;
      const db2 = loadDB();
      const o = db2.orders.find((x) => x.id === Number(btn.dataset.cancel));
      if (!o) return;
      o.status = "cancelled";
      o.cancelReason = reason;
      saveDB(db2);
      toast(`Order #${o.id} cancelled`);
      renderTab("orders");
    });
  });
}

function renderCustomerRestaurants(el, db, query) {
  const q = (query || "").toLowerCase();
  const rows = db.restaurants.filter((r) => !q || r.name.toLowerCase().includes(q) || r.cuisine.toLowerCase().includes(q));
  el.innerHTML = `
    <div class="toolbar">
      <h2 style="margin:0;">Restaurants near you</h2>
      <div style="display:flex;gap:8px;">
        <input id="search-box" placeholder="Search restaurants..." value="${esc(query)}" aria-label="Search restaurants">
        <button id="btn-search" class="btn btn-outline" type="button">Search</button>
      </div>
    </div>
    <div class="rest-grid">
      ${rows.map((r) => `
        <div class="rest-card" data-rest="${r.id}" role="button" tabindex="0" aria-label="Open ${esc(r.name)}">
          <div class="rest-card-body">
            <span class="badge">${esc(r.cuisine)}</span>
            <h3 class="rest-card-title">${esc(r.name)}</h3>
            <p class="muted" style="margin:0">${esc(r.address)}</p>
          </div>
        </div>`).join("") || `<p class="muted">No restaurants found.</p>`}
    </div>`;

  document.getElementById("btn-search").addEventListener("click", () => {
    renderCustomerRestaurants(el, loadDB(), document.getElementById("search-box").value);
  });
  el.querySelectorAll("[data-rest]").forEach((card) => {
    const open = () => openRestaurant(Number(card.dataset.rest));
    card.addEventListener("click", open);
    card.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } });
  });
}

function openRestaurant(restId) {
  STATE.currentRestaurant = restId;
  const db = loadDB();
  const r = db.restaurants.find((x) => x.id === restId);
  if (!r) return;
  const items = db.menuItems.filter((m) => m.restaurantId === restId);
  const el = document.getElementById("screen-container");
  el.innerHTML = `
    <button class="btn btn-outline back-link" id="btn-back" type="button">← Back to restaurants</button>
    <div class="card">
      <span class="badge">${esc(r.cuisine)}</span>
      <h2 style="margin:4px 0 0;">${esc(r.name)}</h2>
      <p class="muted" style="margin:4px 0 0;">${esc(r.address)} — delivery fee PKR ${r.fee}</p>
    </div>
    <div id="cart-panel"></div>
    <div class="card">
      <h3 style="margin-top:0;">Menu</h3>
      ${items.map((m) => `
        <div class="menu-row">
          <div><b>${esc(m.name)}</b></div>
          <div style="display:flex;align-items:center;gap:12px;">
            <span class="price">PKR ${m.price.toLocaleString()}</span>
            <button type="button" class="btn btn-primary btn-small" data-add="${m.id}">Add to cart</button>
          </div>
        </div>`).join("")}
    </div>`;

  document.getElementById("btn-back").addEventListener("click", () => renderTab("restaurants"));
  el.querySelectorAll("[data-add]").forEach((btn) => {
    btn.addEventListener("click", () => addToCart(Number(btn.dataset.add)));
  });
  renderCartPanel();
}

function addToCart(itemId) {
  const db = loadDB();
  const m = db.menuItems.find((x) => x.id === itemId);
  if (!m) return;
  const r = db.restaurants.find((x) => x.id === m.restaurantId);
  if (STATE.cart.restaurantId && STATE.cart.restaurantId !== r.id) {
    STATE.cart = { restaurantId: r.id, restaurantName: r.name, items: [] };
  }
  STATE.cart.restaurantId = r.id;
  STATE.cart.restaurantName = r.name;
  const existing = STATE.cart.items.find((x) => x.id === itemId);
  if (existing) existing.qty += 1;
  else STATE.cart.items.push({ id: m.id, name: m.name, price: m.price, qty: 1 });
  toast(`${m.name} added to cart`);
  renderCartPanel();
}

function renderCartPanel() {
  const el = document.getElementById("cart-panel");
  if (!el) return;
  if (!STATE.cart.items.length) { el.innerHTML = ""; return; }
  const subtotal = STATE.cart.items.reduce((s, i) => s + i.price * i.qty, 0);
  const fee = loadDB().restaurants.find((r) => r.id === STATE.cart.restaurantId)?.fee || 100;
  el.innerHTML = `
    <div class="card cart-bar">
      <h3 style="margin-top:0;color:var(--primary-dark);">Your cart — ${esc(STATE.cart.restaurantName)}</h3>
      ${STATE.cart.items.map((i) => `<div>${i.qty}x ${esc(i.name)} — <b>PKR ${(i.price * i.qty).toLocaleString()}</b></div>`).join("")}
      <div style="margin-top:10px;font-weight:700;">Subtotal: PKR ${subtotal.toLocaleString()} + delivery PKR ${fee} = <span class="price">PKR ${(subtotal + fee).toLocaleString()}</span></div>
      <div style="display:flex;gap:8px;margin-top:12px;flex-wrap:wrap;">
        <button id="btn-checkout" class="btn btn-primary" type="button">Place order</button>
        <button id="btn-clear" class="btn btn-dark" type="button">Clear cart</button>
      </div>
    </div>`;

  document.getElementById("btn-checkout").addEventListener("click", checkout);
  document.getElementById("btn-clear").addEventListener("click", () => {
    STATE.cart = { restaurantId: null, restaurantName: "", items: [] };
    renderCartPanel();
  });
}

function checkout() {
  const db = loadDB();
  const subtotal = STATE.cart.items.reduce((s, i) => s + i.price * i.qty, 0);
  const fee = db.restaurants.find((r) => r.id === STATE.cart.restaurantId)?.fee || 100;
  const id = Math.max(100, ...db.orders.map((o) => o.id)) + 1;
  db.orders.unshift({
    id,
    customer: STATE.user.displayName || STATE.user.username,
    restaurantId: STATE.cart.restaurantId,
    restaurant: STATE.cart.restaurantName,
    status: "placed",
    total: subtotal + fee,
    items: STATE.cart.items.map((i) => `${i.qty}x ${i.name}`).join(", "),
  });
  saveDB(db);
  STATE.cart = { restaurantId: null, restaurantName: "", items: [] };
  toast(`Order #${id} placed!`);
  document.querySelector('[data-tab="orders"]')?.click();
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
  user.displayName = user.role === "customer" ? "Sara Customer" : user.username;
  STATE.user = user;
  showApp();
});

document.getElementById("btn-logout").addEventListener("click", () => {
  STATE.user = null;
  showAuth();
});

showAuth();