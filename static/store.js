const readCart = () => {
  try { return JSON.parse(localStorage.getItem("netsecure-cart") || "{}"); }
  catch { return {}; }
};
const saveCart = cart => {
  localStorage.setItem("netsecure-cart", JSON.stringify(cart));
  updateCount();
};
function updateCount() {
  const badge = document.getElementById("cart-count");
  if (badge) badge.textContent = Object.values(readCart()).reduce((a,b) => a+b, 0);
}
let toastTimer;
function notify(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message; toast.style.display = "block";
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.style.display = "none", 2300);
}
function addItem(id) {
  const cart = readCart();
  cart[id] = (cart[id] || 0) + 1;
  saveCart(cart); notify("Added to cart");
}
async function renderCart() {
  const target = document.getElementById("cart-content");
  if (!target) return;
  const products = await (await fetch("/api/products")).json();
  const byId = Object.fromEntries(products.map(p => [p.id,p]));
  const draw = () => {
    const cart = readCart(); target.replaceChildren();
    let total = 0;
    for (const [id, qty] of Object.entries(cart)) {
      const p = byId[id]; if (!p) continue;
      total += p.price * qty;
      const row = document.createElement("div"); row.className = "cart-row";
      const label = document.createElement("span"); label.textContent = p.name + " · " + (p.price*qty).toFixed(2) + " EGP";
      const input = document.createElement("input"); input.type = "number"; input.min = 1; input.max = p.stock; input.value = qty;
      input.setAttribute("aria-label", "Quantity for " + p.name);
      input.onchange = () => { cart[id] = Math.max(1,Math.min(p.stock, Number(input.value)||1)); saveCart(cart); draw(); };
      const remove = document.createElement("button"); remove.textContent = "Remove";
      remove.onclick = () => { delete cart[id]; saveCart(cart); draw(); };
      row.append(label,input,remove); target.append(row);
    }
    const sum = document.createElement("h2"); sum.textContent = "Subtotal " + total.toFixed(2) + " EGP";
    target.append(sum);
    if (!Object.keys(cart).length) { const empty = document.createElement("p"); empty.textContent = "Your cart is empty."; target.prepend(empty); }
    document.getElementById("place-order").disabled = !Object.keys(cart).length;
  };
  draw();
  document.getElementById("checkout").onsubmit = async event => {
    event.preventDefault();
    const button = document.getElementById("place-order"); button.disabled = true;
    try {
      const response = await fetch("/api/orders", {method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({items:readCart(),name:document.getElementById("customer").value})});
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Order could not be placed.");
      saveCart({}); location.href = "/orders/" + result.id;
    } catch (error) { notify(error.message); button.disabled = false; }
  };
}
updateCount();
renderCart().catch(() => notify("Could not load the cart."));
