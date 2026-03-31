/* FoodoraHub — script.js */

// ── Cart (localStorage) ────────────────────────────────────────────────────────
const Cart = {
  KEY: 'foodorahub_cart',

  get() {
    try { return JSON.parse(localStorage.getItem(this.KEY)) || {}; }
    catch { return {}; }
  },

  set(cart) {
    localStorage.setItem(this.KEY, JSON.stringify(cart));
    this.updateBadge();
  },

  add(foodId, foodName, price) {
    const cart = this.get();
    cart[foodId] = (cart[foodId] || 0) + 1;
    this.set(cart);
    this.showToast(`✓ ${foodName} added to cart`);
  },

  remove(foodId) {
    const cart = this.get();
    delete cart[foodId];
    this.set(cart);
  },

  update(foodId, qty) {
    const cart = this.get();
    if (qty <= 0) delete cart[foodId];
    else cart[foodId] = qty;
    this.set(cart);
  },

  total() {
    const cart = this.get();
    return Object.values(cart).reduce((a, b) => a + b, 0);
  },

  updateBadge() {
    const badges = document.querySelectorAll('.cart-badge');
    const count = this.total();
    badges.forEach(b => {
      b.textContent = count;
      b.style.display = count > 0 ? 'flex' : 'none';
    });
  },

  syncWithServer() {
    const cart = this.get();
    fetch('/cart/sync', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(cart)
    }).catch(() => {});
  },

  showToast(msg) {
    const el = document.createElement('div');
    el.className = 'flash success';
    el.innerHTML = `<span class="flash-icon">✓</span> ${msg}`;
    el.style.cssText = 'position:fixed;bottom:2rem;right:2rem;z-index:9999;animation:slideIn .3s ease;';
    document.body.appendChild(el);
    setTimeout(() => el.remove(), 2800);
  }
};

// ── Init ───────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  Cart.updateBadge();
  initFlashDismiss();
  initPage();
  initFlashAuto();
});

function initPage() {
  const page = document.body.dataset.page;
  if (page === 'menu') initMenuPage();
  if (page === 'cart') initCartPage();
  if (page === 'order-summary') initOrderSummary();
  if (page === 'vendor') initVendorPage();
  if (page === 'login') initLoginPage();
  if (page === 'admin') initAdminPage();
  initAddToCart();
}

// ── Flash messages ──────────────────────────────────────────────────────────────
function initFlashDismiss() {
  document.querySelectorAll('.flash').forEach(el => {
    el.addEventListener('click', () => el.remove());
  });
}
function initFlashAuto() {
  document.querySelectorAll('.flash').forEach(el => {
    setTimeout(() => el.style.opacity = '0', 4500);
    setTimeout(() => el.remove(), 5000);
  });
}

// ── Add to Cart buttons (menu page) ───────────────────────────────────────────
function initAddToCart() {
  document.querySelectorAll('.add-to-cart-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const foodId = btn.dataset.foodId;
      const foodName = btn.dataset.foodName;
      const price = parseFloat(btn.dataset.price);

      // Server-side cart via form POST (primary) + local badge update
      const form = document.createElement('form');
      form.method = 'POST';
      form.action = '/cart/add';
      form.innerHTML = `<input name="food_id" value="${foodId}">`;
      document.body.appendChild(form);

      // Update badge optimistically
      Cart.add(foodId, foodName, price);

      // Actually use fetch for smoother UX
      form.remove();
      fetch('/cart/add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: `food_id=${foodId}`
      }).then(r => r.json()).then(data => {
        if (data.count !== undefined) {
          document.querySelectorAll('.cart-badge').forEach(b => {
            b.textContent = data.count;
            b.style.display = 'flex';
          });
        }
      }).catch(() => {});

      // Visual feedback on button
      btn.textContent = '✓ Added!';
      btn.style.background = 'var(--green-dark)';
      setTimeout(() => {
        btn.textContent = '+ Add to Cart';
        btn.style.background = '';
      }, 1500);
    });
  });
}

// ── Menu Page ──────────────────────────────────────────────────────────────────
function initMenuPage() {
  // Category filter tabs
  const tabBtns = document.querySelectorAll('.tab-btn');
  const searchInput = document.getElementById('menuSearch');
  const foodCards = document.querySelectorAll('.food-card-wrap');

  function filterCards() {
    const activeTab = document.querySelector('.tab-btn.active');
    const cat = activeTab ? activeTab.dataset.cat : 'All';
    const search = searchInput ? searchInput.value.toLowerCase().trim() : '';

    let visibleCount = 0;
    foodCards.forEach(wrap => {
      const cardCat = wrap.dataset.category;
      const cardName = wrap.dataset.name.toLowerCase();
      const catMatch = cat === 'All' || cat === cardCat;
      const searchMatch = !search || cardName.includes(search);
      const show = catMatch && searchMatch;
      wrap.classList.toggle('hidden', !show);
      if (show) visibleCount++;
    });

    const empty = document.getElementById('menuEmpty');
    if (empty) empty.classList.toggle('hidden', visibleCount > 0);
  }

  tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      tabBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      filterCards();
    });
  });

  if (searchInput) {
    searchInput.addEventListener('input', filterCards);
  }
}

// ── Cart Page ──────────────────────────────────────────────────────────────────
function initCartPage() {
  // Payment tabs
  const tabs = document.querySelectorAll('.pay-tab');
  const panels = document.querySelectorAll('.pay-panel');
  const methodInput = document.getElementById('paymentMethod');

  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      tabs.forEach(t => t.classList.remove('active'));
      panels.forEach(p => p.classList.add('hidden'));
      tab.classList.add('active');
      const panel = document.getElementById(tab.dataset.panel);
      if (panel) panel.classList.remove('hidden');
      if (methodInput) methodInput.value = tab.dataset.method;
    });
  });

  // M-Pesa code uppercase
  const mpesaInput = document.getElementById('mpesaCode');
  if (mpesaInput) {
    mpesaInput.addEventListener('input', () => {
      mpesaInput.value = mpesaInput.value.toUpperCase().replace(/[^A-Z0-9]/g, '');
    });
  }
}

// ── Order Summary ──────────────────────────────────────────────────────────────
function initOrderSummary() {
  // Star rating widget
  document.querySelectorAll('.star-widget').forEach(widget => {
    const stars = widget.querySelectorAll('.s');
    const input = widget.parentElement.querySelector('input[name="stars"]');

    stars.forEach((star, idx) => {
      star.addEventListener('mouseenter', () => {
        stars.forEach((s, i) => s.classList.toggle('hover', i <= idx));
      });
      star.addEventListener('mouseleave', () => {
        stars.forEach(s => s.classList.remove('hover'));
        updateActive(input ? parseInt(input.value) || 0 : 0);
      });
      star.addEventListener('click', () => {
        if (input) input.value = idx + 1;
        updateActive(idx + 1);
      });
    });

    function updateActive(val) {
      stars.forEach((s, i) => s.classList.toggle('active', i < val));
    }
  });

  // Poll order status every 30s
  const orderIdEl = document.getElementById('orderId');
  if (orderIdEl) {
    const orderId = orderIdEl.value;
    setInterval(() => {
      fetch(`/api/order-status/${orderId}`)
        .then(r => r.json())
        .then(data => {
          if (data.status) updateStatusStepper(data.status);
        }).catch(() => {});
    }, 30000);
  }
}

function updateStatusStepper(status) {
  const steps = document.querySelectorAll('.step');
  const statusMap = { 'Pending': 0, 'Paid via M-Pesa': 1, 'Shipped': 2, 'Delivered': 3 };
  const current = statusMap[status] ?? 0;
  steps.forEach((step, i) => {
    step.classList.toggle('done', i < current);
    step.classList.toggle('active', i === current);
  });
}

// ── Vendor Page ────────────────────────────────────────────────────────────────
function initVendorPage() {
  // Image preview
  const imgInput = document.getElementById('foodImage');
  const preview = document.getElementById('imgPreview');
  const placeholder = document.getElementById('imgPlaceholder');

  if (imgInput && preview) {
    imgInput.addEventListener('change', () => {
      const file = imgInput.files[0];
      if (!file) return;
      if (file.size > 1024 * 1024) {
        alert('Image must be less than 1MB.');
        imgInput.value = '';
        return;
      }
      const reader = new FileReader();
      reader.onload = e => {
        preview.src = e.target.result;
        preview.style.display = 'block';
        if (placeholder) placeholder.style.display = 'none';
      };
      reader.readAsDataURL(file);
    });
  }

  // Edit food modal open
  document.querySelectorAll('.edit-food-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const data = JSON.parse(btn.dataset.food);
      document.getElementById('editFoodId').value = data.food_id;
      document.getElementById('editFoodName').value = data.name;
      document.getElementById('editFoodCategory').value = data.category;
      document.getElementById('editFoodPrice').value = data.price;
      document.getElementById('editFoodModal').classList.remove('hidden');
    });
  });
  document.getElementById('closeEditModal')?.addEventListener('click', () => {
    document.getElementById('editFoodModal').classList.add('hidden');
  });

  // Vendor dashboard tabs
  initTabSwitch('.vendor-tab', '.vendor-panel');
}

// ── Login page ─────────────────────────────────────────────────────────────────
function initLoginPage() {
  const tabs = document.querySelectorAll('.auth-tab');
  const loginForm = document.getElementById('loginForm');
  const registerForm = document.getElementById('registerForm');

  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      tabs.forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      const isRegister = tab.dataset.tab === 'register';
      loginForm?.classList.toggle('hidden', isRegister);
      registerForm?.classList.toggle('hidden', !isRegister);
    });
  });

  // Show/hide till number field for vendor
  const roleSelect = document.getElementById('registerRole');
  const tillGroup = document.getElementById('tillGroup');
  if (roleSelect && tillGroup) {
    roleSelect.addEventListener('change', () => {
      tillGroup.classList.toggle('hidden', roleSelect.value !== 'VENDOR');
    });
  }
}

// ── Admin page ─────────────────────────────────────────────────────────────────
function initAdminPage() {
  initTabSwitch('.admin-tab', '.admin-panel');

  // Order filter
  const filterSel = document.getElementById('orderFilter');
  if (filterSel) {
    filterSel.addEventListener('change', () => {
      const val = filterSel.value;
      document.querySelectorAll('.order-row').forEach(row => {
        row.classList.toggle('hidden', val !== 'All' && row.dataset.status !== val);
      });
    });
  }
}

// ── Generic tab switch ─────────────────────────────────────────────────────────
function initTabSwitch(tabSel, panelSel) {
  const tabs = document.querySelectorAll(tabSel);
  const panels = document.querySelectorAll(panelSel);
  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      tabs.forEach(t => t.classList.remove('active'));
      panels.forEach(p => p.classList.add('hidden'));
      tab.classList.add('active');
      const target = document.getElementById(tab.dataset.panel);
      if (target) target.classList.remove('hidden');
    });
  });
}

// ── Stars display helper ───────────────────────────────────────────────────────
function starsHtml(avg, count) {
  let html = '<span class="stars">';
  for (let i = 1; i <= 5; i++) {
    html += `<span class="${i <= Math.round(avg) ? 'filled' : ''}">★</span>`;
  }
  html += `</span><span class="stars-count">(${count})</span>`;
  return html;
}
