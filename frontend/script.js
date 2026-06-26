"use strict";

// ── CONFIG ───────────────────────────────────────────────────
const REFRESH_INTERVAL = 60;
const API_URL          = "http://localhost:3001/rate";
// ─────────────────────────────────────────────────────────────

// DOM elements
const rateDisplay    = document.getElementById("rate-display");
const subtitleRate   = document.getElementById("subtitle-rate");
const rateBadge      = document.getElementById("rate-badge");
const lastUpdated    = document.getElementById("last-updated");
const lastUpdatedAbs = document.getElementById("last-updated-abs");
const staleBanner    = document.getElementById("stale-banner");
const staleMessage   = document.getElementById("stale-message");
const errorBanner    = document.getElementById("error-banner");
const errorMessage   = document.getElementById("error-message");
const timerSeconds   = document.getElementById("timer-seconds");
const timerRing      = document.getElementById("timer-ring");
const refreshBtn     = document.getElementById("refresh-btn");
const usdInput       = document.getElementById("usd-input");
const iqdOutput      = document.getElementById("iqd-output");
const convHint       = document.getElementById("conv-hint");

// State
let currentRate   = null;
let lastTimestamp = null;
let countdownVal  = REFRESH_INTERVAL;
let countdownTimer, refreshTimer;

const RING_CIRC = 2 * Math.PI * 18; // ≈ 113.1


// ═══════ CONVERTER ═══════
function runConverter() {
  const usd = parseFloat(usdInput.value);

  if (!currentRate) {
    iqdOutput.value = "";
    convHint.textContent = "⏳ Waiting for live rate...";
    convHint.className   = "conv-hint";
    return;
  }

  if (usdInput.value === "" || isNaN(usd) || usd < 0) {
    convHint.textContent = `Rate: 1 USD = ${currentRate.toLocaleString("en-US")} IQD`;
    iqdOutput.value = "";
    convHint.className   = "conv-hint";
    return;
  }

  const iqd = Math.round(usd * currentRate);
  iqdOutput.value = iqd.toLocaleString("en-US");

  convHint.textContent =
    `$${usd.toLocaleString("en-US")} = ${iqd.toLocaleString("en-US")} IQD`;
  convHint.className = "conv-hint has-result";
}

usdInput.addEventListener("input", runConverter);


// ═══════ RATE DISPLAY ═══════
function showRate(newRate) {
  const from = currentRate !== null ? currentRate : newRate - 5;

  if (from === newRate) {
    rateDisplay.textContent = newRate.toLocaleString("en-US");
    return;
  }

  const start = performance.now();
  const diff  = newRate - from;

  (function step(now) {
    const t = Math.min((now - start) / 900, 1);
    const eased = 1 - Math.pow(1 - t, 3); // ease-out cubic
    rateDisplay.textContent = Math.round(from + diff * eased).toLocaleString("en-US");
    if (t < 1) requestAnimationFrame(step);
    else {
      rateDisplay.textContent = newRate.toLocaleString("en-US");
      rateDisplay.classList.add("just-updated");
      setTimeout(() => rateDisplay.classList.remove("just-updated"), 700);
    }
  })(start);
}


// ═══════ BANNERS ═══════
function showBanner(el, msgEl, visible, msg) {
  el.hidden = !visible;
  if (visible && msg) msgEl.textContent = msg;
}

function setBadge(label, color) {
  rateBadge.textContent = label;
  rateBadge.style.setProperty("--badge-color", color || "var(--accent-glow)");
}


// ═══════ COUNTDOWN TIMER ═══════
function startCountdown() {
  clearInterval(countdownTimer);
  countdownVal = REFRESH_INTERVAL;
  tickTimer();
  countdownTimer = setInterval(tickTimer, 1000);
}

function tickTimer() {
  timerSeconds.textContent = countdownVal;
  const frac = countdownVal / REFRESH_INTERVAL;
  timerRing.style.strokeDashoffset = RING_CIRC * (1 - frac);
  timerRing.style.stroke = countdownVal <= 10
    ? "var(--accent-amber)" : "var(--accent-blue)";
  if (countdownVal > 0) countdownVal--;
}


// ═══════ FETCH RATE ═══════
async function fetchRate() {
  refreshBtn.disabled = true;
  refreshBtn.classList.add("spinning");

  try {
    const res = await fetch(API_URL, { cache: "no-store" });

    if (res.status === 503) {
      showBanner(staleBanner, staleMessage, true,
        "⏳ Waiting for rate data...");
      showBanner(errorBanner, errorMessage, false);
      setBadge("WAITING", "var(--accent-amber)");
      runConverter();
      return;
    }

    const data = await res.json();

    if (!res.ok) {
      showBanner(errorBanner, errorMessage, true,
        data.error || "Server error");
      setBadge("ERROR", "var(--accent-red)");
      return;
    }

    showBanner(errorBanner, errorMessage, false);

    if (data.rate) {
      showRate(data.rate);
      currentRate = data.rate;
      subtitleRate.textContent = data.rate.toLocaleString("en-US");
      runConverter();
    }

    if (data.timestamp) {
      lastTimestamp = data.timestamp;
      lastUpdated.textContent    = timeAgo(data.timestamp);
      lastUpdatedAbs.textContent = formatTime(data.timestamp);
    }

    if (data.stale) {
      const ago = data.age_hours ? `${data.age_hours.toFixed(1)}h ago` : "a while ago";
      showBanner(staleBanner, staleMessage, true,
        `Rate may be outdated — last update ${ago}`);
      setBadge("STALE", "var(--accent-amber)");
    } else {
      showBanner(staleBanner, staleMessage, false);
      setBadge("LIVE");
    }

  } catch {
    showBanner(errorBanner, errorMessage, true,
      "Cannot reach server — is api_server.py running?");
    setBadge("OFFLINE", "var(--accent-red)");
  } finally {
    refreshBtn.disabled = false;
    refreshBtn.classList.remove("spinning");
  }
}


// ═══════ HELPERS ═══════
function timeAgo(iso) {
  const s = Math.floor((Date.now() - new Date(iso)) / 1000);
  if (s < 60)  return `${s}s ago`;
  if (s < 3600) return `${Math.floor(s/60)}m ago`;
  if (s < 86400) return `${Math.floor(s/3600)}h ago`;
  return `${Math.floor(s/86400)}d ago`;
}

function formatTime(iso) {
  return new Date(iso).toLocaleString("en-US", {
    month: "short", day: "numeric",
    hour: "2-digit", minute: "2-digit"
  });
}

setInterval(() => {
  if (lastTimestamp) lastUpdated.textContent = timeAgo(lastTimestamp);
}, 30_000);


// ═══════ AUTO-REFRESH ═══════
function startAutoRefresh() {
  clearInterval(refreshTimer);
  refreshTimer = setInterval(async () => {
    await fetchRate();
    startCountdown();
  }, REFRESH_INTERVAL * 1000);
}

refreshBtn.addEventListener("click", async () => {
  clearInterval(refreshTimer);
  await fetchRate();
  startCountdown();
  startAutoRefresh();
});


// ═══════ 3D TILT ═══════
document.querySelectorAll("[data-tilt]").forEach(el => {
  el.addEventListener("mousemove", (e) => {
    const rect = el.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width;
    const y = (e.clientY - rect.top) / rect.height;
    const rotateX = (y - 0.5) * -12;
    const rotateY = (x - 0.5) * 12;
    el.style.transform = `perspective(800px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) scale3d(1.02, 1.02, 1.02)`;
  });

  el.addEventListener("mouseleave", () => {
    el.style.transform = "";
  });
});


// ═══════ INIT ═══════
(async () => {
  await fetchRate();
  startCountdown();
  startAutoRefresh
();
})();
