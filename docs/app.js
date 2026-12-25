/* Kusina Kita — Shared UI Interactions (Navbar, Parallax, Cart Count, Reveal) */
(function () {
  const CART_KEY = "kk_cart";
  const SESSION_KEY = "kk_session";

  function getSession() {
    try {
      return JSON.parse(localStorage.getItem(SESSION_KEY) || "null");
    } catch (e) {
      return null;
    }
  }

  function getCartCount() {
    try {
      const cart = JSON.parse(localStorage.getItem(CART_KEY) || "{}");
      return Object.values(cart).reduce((sum, item) => sum + (Number(item.qty) || 0), 0);
    } catch (e) {
      return 0;
    }
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function updateCartBadge() {
    const count = getCartCount();
    document.querySelectorAll("[data-cart-count], #cartCount").forEach(el => {
      el.textContent = count;
    });
  }

  function renderNavAuth() {
    const container = document.getElementById("navAuth");
    if (!container) return;
    const session = getSession();
    if (session && session.username) {
      let html = `<li class="nav-item d-flex align-items-center"><span class="kk-user-chip">Hi, ${escapeHtml(session.username)}</span></li>`;
      html += `<li class="nav-item"><a class="nav-link" href="my-orders.html">My Orders</a></li>`;
      if (session.role === "admin") {
        html += `<li class="nav-item"><a class="nav-link text-warning" href="admin.html">Admin</a></li>`;
      }
      html += `<li class="nav-item"><a class="nav-link" href="#" id="kkLogoutLink">Logout</a></li>`;
      container.innerHTML = html;

      const logoutLink = document.getElementById("kkLogoutLink");
      if (logoutLink) {
        logoutLink.addEventListener("click", function (e) {
          e.preventDefault();
          localStorage.removeItem(SESSION_KEY);
          window.location.href = "index.html";
        });
      }
    } else {
      container.innerHTML =
        `<li class="nav-item"><a class="nav-link" href="login.html">Log in</a></li>` +
        `<li class="nav-item"><a class="nav-link" href="register.html">Register</a></li>`;
    }
  }

  // Island navbar scroll effect + back-to-top visibility
  function onScroll() {
    const y = window.scrollY || window.pageYOffset || 0;
    const island = document.querySelector(".kk-island-nav");
    if (island) {
      island.classList.toggle("scrolled", y > 40);
    }
    const topBtn = document.getElementById("backToTop");
    if (topBtn) {
      topBtn.style.display = y > 220 ? "flex" : "none";
      topBtn.style.alignItems = "center";
      topBtn.style.justifyContent = "center";
    }
  }

  // Smooth parallax background movement (respects reduced motion)
  function initParallax() {
    const layers = document.querySelectorAll("[data-parallax]");
    if (!layers.length) return;
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    let ticking = false;
    function update() {
      const vh = window.innerHeight || 800;
      layers.forEach(layer => {
        const parent = layer.parentElement;
        if (!parent) return;
        const rect = parent.getBoundingClientRect();
        if (rect.bottom < -120 || rect.top > vh + 120) return;
        const speed = parseFloat(layer.dataset.parallax) || 0.25;
        const offset = (rect.top + rect.height / 2 - vh / 2) * speed;
        layer.style.transform = `translate3d(0, ${offset.toFixed(1)}px, 0)`;
      });
      ticking = false;
    }

    window.addEventListener("scroll", () => {
      if (!ticking) {
        window.requestAnimationFrame(update);
        ticking = true;
      }
    }, { passive: true });
    window.addEventListener("resize", update, { passive: true });
    update();
  }

  // Reveal elements as they enter viewport
  function initReveal() {
    const items = document.querySelectorAll(".kk-reveal");
    if (!items.length) return;
    if (!("IntersectionObserver" in window)) {
      items.forEach(el => el.classList.add("is-visible"));
      return;
    }
    const io = new IntersectionObserver((entries, observer) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12 });
    items.forEach(el => io.observe(el));
  }

  // Dark mode toggle (persisted)
  function initDarkMode() {
    const btn = document.getElementById("darkModeToggle");
    if (!btn) return;
    if (localStorage.getItem("kk_dark") === "1") {
      document.body.classList.add("dark-mode");
      btn.textContent = "☀️ Light Mode";
    }
    btn.addEventListener("click", () => {
      const active = document.body.classList.toggle("dark-mode");
      localStorage.setItem("kk_dark", active ? "1" : "0");
      btn.textContent = active ? "☀️ Light Mode" : "🌙 Dark Mode";
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    renderNavAuth();
    updateCartBadge();
    initParallax();
    initReveal();
    initDarkMode();
    onScroll();

    const topBtn = document.getElementById("backToTop");
    if (topBtn) {
      topBtn.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
    }

    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("storage", () => {
      renderNavAuth();
      updateCartBadge();
    });
  });

  window.KusinaKita = {
    updateCartBadge,
    renderNavAuth,
    escapeHtml
  };
})();
