/* Demo seed data for the static FoodDelivery SaaS demo (localStorage, this browser only). */

const LS_KEY = "foodsaas_demo_v2";

const SEED = {
  users: [
    { username: "admin_lb", password: "DemoPass123!", role: "admin", tenant: "Lahore Bites" },
    { username: "rest_lb", password: "DemoPass123!", role: "restaurant", tenant: "Lahore Bites" },
    { username: "rider_lb", password: "DemoPass123!", role: "rider", tenant: "Lahore Bites" },
    { username: "cust_lb", password: "DemoPass123!", role: "customer", tenant: "Lahore Bites" },
  ],
  restaurants: [
    { id: 1, name: "Lahore Karahi House", cuisine: "Pakistani", address: "Gulberg III, Lahore", fee: 100 },
    { id: 2, name: "Cheezious", cuisine: "Pizza", address: "Johar Town, Lahore", fee: 120 },
    { id: 3, name: "Bundu Khan", cuisine: "BBQ", address: "MM Alam Road, Lahore", fee: 90 },
  ],
  menuItems: [
    { id: 1, restaurantId: 1, name: "Chicken Karahi (Half)", price: 1450 },
    { id: 2, restaurantId: 1, name: "Garlic Naan", price: 80 },
    { id: 3, restaurantId: 1, name: "Mutton Karahi (Half)", price: 2400 },
    { id: 4, restaurantId: 2, name: "Chicken Fajita Pizza (Medium)", price: 1250 },
    { id: 5, restaurantId: 2, name: "Creamy Tikka Pizza (Large)", price: 1800 },
    { id: 6, restaurantId: 2, name: "Garlic Bread", price: 320 },
    { id: 7, restaurantId: 3, name: "Chicken Tikka Boti", price: 690 },
    { id: 8, restaurantId: 3, name: "Seekh Kabab (4 pcs)", price: 750 },
    { id: 9, restaurantId: 3, name: "Mutton Chops", price: 1250 },
  ],
  orders: [
    { id: 101, customer: "Sara Customer", restaurantId: 1, restaurant: "Lahore Karahi House", status: "placed", total: 1550, items: "1x Chicken Karahi (Half), 1x Garlic Naan" },
    { id: 102, customer: "Bilal Ahmed", restaurantId: 2, restaurant: "Cheezious", status: "delivered", total: 2400, items: "2x Chicken Fajita Pizza (Medium)" },
  ],
};

function loadDB() {
  try {
    const raw = localStorage.getItem(LS_KEY);
    if (raw) return JSON.parse(raw);
  } catch (e) { /* corrupted storage: reseed below */ }
  const copy = JSON.parse(JSON.stringify(SEED));
  localStorage.setItem(LS_KEY, JSON.stringify(copy));
  return copy;
}
function saveDB(db) { localStorage.setItem(LS_KEY, JSON.stringify(db)); }
function resetDB() { localStorage.removeItem(LS_KEY); }