let STATE = { user: null, csrfToken: "", currentTab: null, cart: { restaurant_id: null, restaurant_name: "", items: [] } };

const REST_IMAGES = {
  "Butt Karahi": "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=600&q=80",
  "Cheezious": "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=600&q=80",
  "Haveli Restaurant": "https://images.unsplash.com/photo-1555939594-58d7cb561ad1?w=600&q=80",
  "Bundu Khan": "https://images.unsplash.com/photo-1544025162-d76694265947?w=600&q=80",
  "Savour Foods": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=600&q=80",
  "Johnny & Jugnu": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=600&q=80",
  "KFC Pakistan": "https://images.unsplash.com/photo-1626082927389-6cd097cdc6ec?w=600&q=80",
  "Monal Lahore": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=600&q=80",
  "Spice Bazaar": "https://images.unsplash.com/photo-1585937421612-70a008356fbe?w=600&q=80",
  "Howdy": "https://images.unsplash.com/photo-1550547660-d9450f859349?w=600&q=80",
  "Lahore Karahi House": "https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=600&q=80",
};
const DEFAULT_REST_IMG = "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=600&q=80";

const CUISINE_IMAGES = {
  "Biryani": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=600&q=80",
  "BBQ": "https://images.unsplash.com/photo-1555939594-58d7cb561ad1?w=600&q=80",
  "Seafood": "https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?w=600&q=80",
  "Pizza": "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=600&q=80",
  "Burgers": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=600&q=80",
  "Steaks": "https://images.unsplash.com/photo-1544025162-d76694265947?w=600&q=80",
  "Chinese": "https://images.unsplash.com/photo-1585032226651-759b368d7246?w=600&q=80",
  "Pan Asian": "https://images.unsplash.com/photo-1579871494447-9811cf80d66c?w=600&q=80",
  "Japanese": "https://images.unsplash.com/photo-1579584425555-c3ce17fd4351?w=600&q=80",
  "Italian": "https://images.unsplash.com/photo-1595295333158-4742f28fbd85?w=600&q=80",
  "French": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?w=600&q=80",
  "Mediterranean": "https://images.unsplash.com/photo-1540189549336-e6e99c3679fe?w=600&q=80",
  "Desserts": "https://images.unsplash.com/photo-1563805042-7684c019e1cb?w=600&q=80",
  "Bakery": "https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=600&q=80",
  "Cafe": "https://images.unsplash.com/photo-1509042239860-f550ce710b93?w=600&q=80",
  "Tea": "https://images.unsplash.com/photo-1564890369478-c89ca6d9cde9?w=600&q=80",
  "Fast Food": "https://images.unsplash.com/photo-1626082927389-6cd097cdc6ec?w=600&q=80",
  "Desi": "https://images.unsplash.com/photo-1585937421612-70a008356fbe?w=600&q=80",
  "Pakistani": "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=600&q=80",
};

function getRestImage(r) {
  if (r.logo) return r.logo;
  if (REST_IMAGES[r.name]) return REST_IMAGES[r.name];
  const c = r.cuisine_type || "";
  for (const [key, url] of Object.entries(CUISINE_IMAGES)) {
    if (c.toLowerCase().includes(key.toLowerCase())) return url;
  }
  return DEFAULT_REST_IMG;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function api(url, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (STATE.csrfToken && options.method && options.method !== "GET") {
    headers["X-CSRFToken"] = STATE.csrfToken;
  }
  const res = await fetch(url, { credentials: "same-origin", ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

const CREATE_FIELDS = {
  restaurants: [
    { name: "name", label: "Restaurant Name", required: true },
    { name: "cuisine_type", label: "Cuisine (e.g. Pakistani, Fast Food)" },
    { name: "phone", label: "Phone" },
    { name: "address", label: "Address" },
  ],
  menus: [
    { name: "restaurant_id", label: "Restaurant ID", type: "number", required: true },
    { name: "name", label: "Menu Name", required: true },
    { name: "description", label: "Description" },
  ],
  menu_items: [
    { name: "menu_id", label: "Menu ID", type: "number", required: true },
    { name: "name", label: "Item Name", required: true },
    { name: "price_pkr", label: "Price (PKR)", type: "number", required: true },
    { name: "description", label: "Description" },
  ],
  coupons: [
    { name: "code", label: "Coupon Code", required: true },
    { name: "discount_percent", label: "Discount %", type: "number", required: true },
    { name: "max_discount_pkr", label: "Max Discount (PKR)", type: "number" },
  ],
  riders: [
    { name: "user_id", label: "Rider User ID", type: "number", required: true },
    { name: "full_name", label: "Full Name", required: true },
    { name: "vehicle_type", label: "Vehicle (Bike/Car)" },
    { name: "vehicle_number", label: "Plate Number" },
  ],
  users: [
    { name: "username", label: "Username", required: true },
    { name: "password", label: "Password (8+ chars)", type: "password", required: true },
    { name: "email", label: "Email" },
    { name: "role", label: "Role (admin/restaurant/rider/customer)", required: true },
  ],
  addresses: [
    { name: "label", label: "Label (Home/Office)", required: true },
    { name: "street", label: "Street Address", required: true },
    { name: "city", label: "City", required: true },
  ],
  sub_payments: [
    { name: "method", label: "Method (jazzcash/easypaisa/card/bank_transfer)", required: true },
    { name: "reference_no", label: "Transaction Reference #" },
  ],
};

const ROLE_TABS = {
  super_admin: [
    { id: "tenants", label: "Tenants", url: "/api/tenants/" },
    { id: "plans", label: "Plans", url: "/api/plans/" },
    { id: "subscriptions", label: "Subscriptions", url: "/api/subscriptions/" },
    { id: "sub_payments", label: "Sub Payments", url: "/api/subscription-payments/" },
  ],
  admin: [
    { id: "dashboard", label: "Dashboard" },
    { id: "restaurants", label: "Restaurants", url: "/api/restaurants/", deletable: true },
    { id: "menus", label: "Menus", url: "/api/menus/", deletable: true },
    { id: "menu_items", label: "Menu Items", url: "/api/menu-items/", deletable: true },
    { id: "orders", label: "Orders", url: "/api/orders/" },
    { id: "kitchen", label: "Kitchen Queue", url: "/api/kitchen-queue/" },
    { id: "riders", label: "Riders", url: "/api/riders/", deletable: true },
    { id: "coupons", label: "Coupons", url: "/api/coupons/", deletable: true },
    { id: "payments", label: "Payments", url: "/api/payments/" },
    { id: "users", label: "Users & Roles", url: "/api/users/", deletable: true },
    { id: "audit", label: "Audit Log", url: "/api/audit-logs/" },
    { id: "sub_payments", label: "Subscription", url: "/api/subscription-payments/" },
  ],
  restaurant: [
    { id: "dashboard", label: "Dashboard" },
    { id: "restaurants", label: "Restaurants", url: "/api/restaurants/" },
    { id: "menus", label: "Menus", url: "/api/menus/" },
    { id: "menu_items", label: "Menu Items", url: "/api/menu-items/" },
    { id: "orders", label: "Orders", url: "/api/orders/" },
    { id: "kitchen", label: "Kitchen Queue", url: "/api/kitchen-queue/" },
  ],
  rider: [
    { id: "orders", label: "Deliveries", url: "/api/orders/" },
    { id: "tracking", label: "Live Tracking", url: "/api/live-tracking/" },
  ],
  customer: [
    { id: "restaurants", label: "Restaurants", url: "/api/restaurants/" },
    { id: "menu_items", label: "Menu Items", url: "/api/menu-items/" },
    { id: "orders", label: "My Orders", url: "/api/orders/" },
    { id: "addresses", label: "Addresses", url: "/api/addresses/", deletable: true },
  ],
};

async function init() {
  const me = await api("/api/auth/me/");
  STATE.csrfToken = me.csrfToken || "";
  if (me.authenticated) {
    STATE.user = me.user;
    showApp();
  } else {
    document.getElementById("auth-screen").classList.remove("hidden");
    document.getElementById("app-shell").classList.add("hidden");
    document.getElementById("user-bar").classList.add("hidden");
  }
}

function showApp() {
  document.getElementById("auth-screen").classList.add("hidden");
  document.getElementById("app-shell").classList.remove("hidden");
  document.getElementById("user-bar").classList.remove("hidden");
  document.getElementById("user-badge").textContent =
    `${STATE.user.username} (${STATE.user.role})` + (STATE.user.tenant_name ? ` • ${STATE.user.tenant_name}` : "");

  const nav = document.getElementById("nav-menu");
  const tabs = ROLE_TABS[STATE.user.role] || [];
  nav.innerHTML = tabs
    .map((t, idx) => `<button data-tab="${t.id}" class="${idx === 0 ? "active" : ""}">${escapeHtml(t.label)}</button>`)
    .join("");

  nav.querySelectorAll("button").forEach((btn) => {
    btn.addEventListener("click", () => {
      nav.querySelectorAll("button").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      loadTab(tabs.find((t) => t.id === btn.dataset.tab));
    });
  });
  if (tabs.length) loadTab(tabs[0]);
}

async function loadTab(tab, query = "") {
  STATE.currentTab = tab;
  const container = document.getElementById("screen-container");
  container.innerHTML = `<div class="card">Loading ${escapeHtml(tab.label)}...</div>`;
  try {
    if (tab.id === "dashboard") {
      const d = await api("/api/dashboard/");
      container.innerHTML = `
        <h2>${escapeHtml(d.tenant_name)} — Dashboard</h2>
        <div class="kpi-grid">
          <div class="kpi"><div>Restaurants</div><div class="val">${d.restaurants_count}</div></div>
          <div class="kpi"><div>Riders</div><div class="val">${d.riders_count}</div></div>
          <div class="kpi"><div>Total Orders</div><div class="val">${d.orders_total}</div></div>
          <div class="kpi"><div>Delivered</div><div class="val">${d.orders_delivered}</div></div>
          <div class="kpi"><div>Revenue (PKR)</div><div class="val">${escapeHtml(d.revenue_pkr)}</div></div>
        </div>`;
      return;
    }

    const sep = tab.url.includes("?") ? "&" : "?";
    const baseUrl = tab.id === "restaurants" ? `${tab.url}${sep}page_size=100` : tab.url;
    const url = query ? `${baseUrl}${baseUrl.includes("?") ? "&" : "?"}q=${encodeURIComponent(query)}` : baseUrl;
    const res = await api(url);
    const rows = res.results || [];

    if (tab.id === "restaurants" && STATE.user.role === "customer") {
      renderCustomerRestaurants(container, rows, query);
      return;
    }
    const fields = CREATE_FIELDS[tab.id];
    const canCreate = fields && !(tab.id === "restaurants" && STATE.user.role === "customer");

    const createHtml = canCreate
      ? `<details class="card"><summary style="cursor:pointer;font-weight:700;color:var(--pink);">+ Add ${escapeHtml(tab.label)}</summary>
          <form id="create-form" style="margin-top:12px;">
            ${fields.map((f) => `<label>${escapeHtml(f.label)} <input name="${f.name}" type="${f.type || "text"}" ${f.required ? "required" : ""}></label>`).join("")}
            <button type="submit" class="btn btn-primary">Save</button>
          </form>
        </details>`
      : "";

    const cols = rows.length ? Object.keys(rows[0]).slice(0, 6) : [];
    const tableHtml = rows.length
      ? `<table>
          <thead><tr>${cols.map((c) => `<th>${escapeHtml(c)}</th>`).join("")}<th>Actions</th></tr></thead>
          <tbody>
            ${rows
              .map(
                (r) => `<tr>
                  ${cols.map((c) => `<td>${escapeHtml(r[c])}</td>`).join("")}
                  <td>${renderRowActions(tab, r)}</td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>`
      : `<p class="muted">No records found.</p>`;

    container.innerHTML = `
      ${createHtml}
      <div class="card">
        <div class="toolbar" style="justify-content:space-between;align-items:center;">
          <h2 style="margin:0;">${escapeHtml(tab.label)}</h2>
          <div style="display:flex;gap:8px;">
            <input id="search-box" placeholder="Search..." value="${escapeHtml(query)}">
            <button id="btn-search" class="btn btn-outline">Search</button>
          </div>
        </div>
        ${tableHtml}
      </div>`;

    document.getElementById("btn-search").addEventListener("click", () => {
      loadTab(tab, document.getElementById("search-box").value);
    });

    const createForm = document.getElementById("create-form");
    if (createForm) {
      createForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const body = {};
        new FormData(createForm).forEach((v, k) => {
          if (v !== "") body[k] = v;
        });
        try {
          await api(tab.url, { method: "POST", body: JSON.stringify(body) });
          loadTab(tab);
        } catch (err) {
          alert(err.message);
        }
      });
    }
  } catch (err) {
    container.innerHTML = `<div class="alert">${escapeHtml(err.message)}</div>`;
  }
}

function renderRowActions(tab, r) {
  const btns = [];
  if (tab.id === "orders") {
    const nextMap = { placed: "accepted", accepted: "picked", picked: "delivered" };
    const next = nextMap[r.status];
    if (next && STATE.user.role !== "customer") {
      btns.push(`<button class="btn btn-primary" onclick="advanceOrder(${r.id}, '${next}')">Mark ${next}</button>`);
    }
    if (r.status !== "delivered" && r.status !== "cancelled") {
      btns.push(`<button class="btn btn-outline" onclick="cancelOrder(${r.id})">Cancel</button>`);
    }
  }
  if (tab.id === "sub_payments" && STATE.user.role === "super_admin" && r.status === "pending") {
    btns.push(`<button class="btn btn-primary" onclick="approveSubPayment(${r.id})">Approve</button>`);
  }
  if (tab.deletable) {
    btns.push(`<button class="btn btn-dark" onclick="deleteItem('${tab.url}', ${r.id})">Delete</button>`);
  }
  return btns.join(" ");
}

window.advanceOrder = async (id, status) => {
  try {
    await api(`/api/orders/${id}/advance/`, { method: "POST", body: JSON.stringify({ status }) });
    loadTab(STATE.currentTab);
  } catch (err) {
    alert(err.message);
  }
};

window.cancelOrder = async (id) => {
  const reason = prompt("Reason for cancelling order:");
  if (!reason) return;
  try {
    await api(`/api/orders/${id}/cancel/`, { method: "POST", body: JSON.stringify({ reason }) });
    loadTab(STATE.currentTab);
  } catch (err) {
    alert(err.message);
  }
};

window.approveSubPayment = async (id) => {
  try {
    await api(`/api/subscription-payments/${id}/approve/`, { method: "POST" });
    loadTab(STATE.currentTab);
  } catch (err) {
    alert(err.message);
  }
};

window.deleteItem = async (baseUrl, id) => {
  if (!confirm("Delete this item?")) return;
  try {
    await api(`${baseUrl}${id}/`, { method: "DELETE" });
    loadTab(STATE.currentTab);
  } catch (err) {
    alert(err.message);
  }
};

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("auth-error");
  errEl.classList.add("hidden");
  try {
    const data = await api("/api/auth/login/", {
      method: "POST",
      body: JSON.stringify({
        username: document.getElementById("login-username").value,
        password: document.getElementById("login-password").value,
      }),
    });
    STATE.user = data.user;
    await init();
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove("hidden");
  }
});

document.getElementById("customer-signup-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("auth-error");
  errEl.classList.add("hidden");
  try {
    await api("/api/auth/register-customer/", {
      method: "POST",
      body: JSON.stringify({
        tenant_slug: "lahore-bites",
        username: document.getElementById("cs-username").value,
        email: document.getElementById("cs-email").value,
        phone: document.getElementById("cs-phone").value,
        password: document.getElementById("cs-password").value,
      }),
    });
    await init();
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove("hidden");
  }
});

document.getElementById("tenant-signup-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("auth-error");
  errEl.classList.add("hidden");
  try {
    await api("/api/tenants/signup/", {
      method: "POST",
      body: JSON.stringify({
        business_name: document.getElementById("ts-name").value,
        username: document.getElementById("ts-username").value,
        email: document.getElementById("ts-email").value,
        password: document.getElementById("ts-password").value,
      }),
    });
    await init();
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove("hidden");
  }
});

document.getElementById("btn-logout").addEventListener("click", async () => {
  await api("/api/auth/logout/", { method: "POST" });
  STATE.user = null;
  await init();
});

init();

function renderCustomerRestaurants(container, rows, query = "") {
  const cards = rows
    .map((r) => {
      const img = getRestImage(r);
      return `
        <div class="rest-card" onclick="openRestaurant(${r.id}, '${escapeHtml(r.name)}', '${escapeHtml(r.cuisine_type)}')">
          <img src="${img}" alt="${escapeHtml(r.name)}">
          <div class="rest-card-body">
            <span class="badge">${escapeHtml(r.cuisine_type || "Food")}</span>
            <h3 class="rest-card-title">${escapeHtml(r.name)}</h3>
            <div class="muted" style="margin:0;font-size:12px;">${escapeHtml(r.address || "Lahore")}</div>
          </div>
        </div>`;
    })
    .join("");

  container.innerHTML = `
    <div class="toolbar" style="justify-content:space-between;align-items:center;">
      <h2 style="margin:0;">Restaurants Near You</h2>
      <div style="display:flex;gap:8px;">
        <input id="search-box" placeholder="Search restaurants..." value="${escapeHtml(query)}">
        <button id="btn-search" class="btn btn-outline">Search</button>
      </div>
    </div>
    <div class="rest-grid">${cards || "<p>No restaurants found.</p>"}</div>`;

  document.getElementById("btn-search").addEventListener("click", () => {
    loadTab(STATE.currentTab, document.getElementById("search-box").value);
  });
}

function getDealImage(deal, cuisine) {
  const text = `${deal.title} ${deal.description} ${cuisine || ""}`.toLowerCase();
  for (const [key, url] of Object.entries(CUISINE_IMAGES)) {
    if (text.includes(key.toLowerCase())) return url;
  }
  if (text.includes("karahi") || text.includes("nihari") || text.includes("haleem")) return CUISINE_IMAGES["Desi"];
  if (text.includes("kabab") || text.includes("platter") || text.includes("sajji") || text.includes("tikka")) return CUISINE_IMAGES["BBQ"];
  if (text.includes("cake") || text.includes("cheesecake") || text.includes("sweet")) return CUISINE_IMAGES["Bakery"];
  if (text.includes("coffee") || text.includes("latte")) return CUISINE_IMAGES["Cafe"];
  if (text.includes("fish") || text.includes("pomfret")) return CUISINE_IMAGES["Seafood"];
  if (text.includes("sushi") || text.includes("thai")) return CUISINE_IMAGES["Pan Asian"];
  return DEFAULT_REST_IMG;
}

window.openRestaurant = async (restId, restName, cuisine) => {
  const container = document.getElementById("screen-container");
  container.innerHTML = `<div class="card">Loading ${escapeHtml(restName)}...</div>`;
  try {
    const [dealsRes, itemsRes] = await Promise.all([
      api(`/api/deals/?restaurant_id=${restId}`),
      api(`/api/menu-items/?menu__restaurant_id=${restId}`),
    ]);
    const deals = dealsRes.results || [];
    const items = itemsRes.results || [];

    const dealsHtml = deals.length
      ? deals
          .map(
            (d) => `
          <div class="menu-item-card" style="padding:0;overflow:hidden;">
            <img src="${getDealImage(d, cuisine)}" alt="${escapeHtml(d.title)}" style="width:100%;height:130px;object-fit:cover;display:block;">
            <div style="padding:14px;">
              <span class="badge">HOT DEAL</span>
              <h4 style="margin:4px 0;">${escapeHtml(d.title)}</h4>
              <p class="muted" style="margin:0;font-size:12px;">${escapeHtml(d.description)}</p>
              <div class="price">PKR ${escapeHtml(d.price_pkr)}</div>
            </div>
          </div>`
          )
          .join("")
      : `<p class="muted">No active deals right now.</p>`;

    const itemsHtml = items.length
      ? items
          .map(
            (i) => `
          <div class="menu-item-card">
            <div>
              <h4 style="margin:0 0 4px;">${escapeHtml(i.name)}</h4>
              <p class="muted" style="margin:0;font-size:12px;">${escapeHtml(i.description || "Freshly prepared")}</p>
            </div>
            <div>
              <div class="price">PKR ${escapeHtml(i.price_pkr)}</div>
              <button class="btn btn-primary full" onclick="addToCart(${restId}, '${escapeHtml(restName)}', ${i.id}, '${escapeHtml(i.name)}', ${i.price_pkr})">+ Add to Cart</button>
            </div>
          </div>`
          )
          .join("")
      : `<p class="muted">No menu items yet.</p>`;

    container.innerHTML = `
      <button class="btn btn-outline" style="margin-bottom:14px;" onclick="loadTab(STATE.currentTab)">← Back to Restaurants</button>
      <div class="card">
        <span class="badge">${escapeHtml(cuisine || "Restaurant")}</span>
        <h2 style="margin:4px 0 0;">${escapeHtml(restName)}</h2>
      </div>
      <div id="cart-panel"></div>
      <h3>Deals</h3>
      <div class="menu-grid">${dealsHtml}</div>
      <h3>À La Carte Menu</h3>
      <div class="menu-grid">${itemsHtml}</div>`;
    renderCartPanel();
  } catch (err) {
    container.innerHTML = `<div class="alert">${escapeHtml(err.message)}</div>`;
  }
};

window.addToCart = (restId, restName, itemId, itemName, price) => {
  if (STATE.cart.restaurant_id && STATE.cart.restaurant_id !== restId) {
    STATE.cart = { restaurant_id: restId, restaurant_name: restName, items: [] };
  }
  STATE.cart.restaurant_id = restId;
  STATE.cart.restaurant_name = restName;
  const existing = STATE.cart.items.find((x) => x.menu_item_id === itemId);
  if (existing) existing.quantity += 1;
  else STATE.cart.items.push({ menu_item_id: itemId, name: itemName, price: Number(price), quantity: 1 });
  renderCartPanel();
};

function renderCartPanel() {
  const el = document.getElementById("cart-panel");
  if (!el) return;
  if (!STATE.cart.items.length) {
    el.innerHTML = "";
    return;
  }
  const subtotal = STATE.cart.items.reduce((s, i) => s + i.price * i.quantity, 0);
  el.innerHTML = `
    <div class="cart-bar">
      <h3 style="margin-top:0;color:var(--pink);">Your Cart — ${escapeHtml(STATE.cart.restaurant_name)}</h3>
      ${STATE.cart.items.map((i) => `<div>${i.quantity}x ${escapeHtml(i.name)} — <b>PKR ${i.price * i.quantity}</b></div>`).join("")}
      <div style="margin-top:10px;font-weight:700;">Subtotal: PKR ${subtotal} (+ PKR 100 delivery)</div>
      <div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap;">
        <input id="checkout-coupon" placeholder="Coupon code (e.g. WELCOME10)" style="max-width:220px;margin-top:0;">
        <button class="btn btn-primary" onclick="checkoutOrder()">Place Order (Checkout)</button>
        <button class="btn btn-dark" onclick="STATE.cart={restaurant_id:null,restaurant_name:'',items:[]};renderCartPanel();">Clear</button>
      </div>
    </div>`;
}

window.checkoutOrder = async () => {
  try {
    const coupon = (document.getElementById("checkout-coupon")?.value || "").trim();
    const res = await api("/api/orders/", {
      method: "POST",
      body: JSON.stringify({
        restaurant_id: STATE.cart.restaurant_id,
        coupon_code: coupon,
        items: STATE.cart.items.map((i) => ({ menu_item_id: i.menu_item_id, quantity: i.quantity })),
      }),
    });
    STATE.cart = { restaurant_id: null, restaurant_name: "", items: [] };
    alert(`Order #${res.item.id} placed! Total: PKR ${res.item.total_pkr}`);
    document.querySelector('[data-tab="orders"]')?.click();
  } catch (err) {
    alert(err.message);
  }
};
