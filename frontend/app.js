// ---- Config ----
// In production this is injected via Nginx env-substitution.
// In Docker Compose the BACKEND_URL env var is set; Nginx rewrites /api/ to the backend.
const API = '/api/v1';

// ---- Helpers ----
function setMsg(id, text, type) {
  const el = document.getElementById(id);
  el.textContent = text;
  el.className = 'form-message ' + type;
}

function getToken() { return localStorage.getItem('auth_token'); }
function setToken(t) { localStorage.setItem('auth_token', t); }

// ---- Tab switch ----
function switchTab(tab) {
  ['login','signup'].forEach(t => {
    document.getElementById('tab-'+t).classList.toggle('active', t === tab);
    document.getElementById('form-'+t).classList.toggle('active', t === tab);
  });
}

// ---- Auth: Login ----
async function handleLogin() {
  const username = document.getElementById('login-username').value.trim();
  const password = document.getElementById('login-password').value;
  if (!username || !password) { setMsg('login-message','Please fill in all fields.','error'); return; }

  setMsg('login-message','Authenticating…','pending');
  try {
    const res = await fetch(`${API}/auth/login/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });
    const data = await res.json();
    if (res.ok) {
      setToken(data.token);
      setMsg('login-message', `✅ Welcome back, ${username}! Token stored.`, 'success');
    } else {
      setMsg('login-message', data.detail || data.non_field_errors?.[0] || 'Login failed.', 'error');
    }
  } catch(e) {
    setMsg('login-message', '⚠️ Network error – backend unreachable.', 'error');
  }
}

// ---- Auth: Signup ----
async function handleSignup() {
  const username = document.getElementById('signup-username').value.trim();
  const email    = document.getElementById('signup-email').value.trim();
  const password = document.getElementById('signup-password').value;
  if (!username || !email || !password) { setMsg('signup-message','Please fill in all fields.','error'); return; }

  setMsg('signup-message','Creating account…','pending');
  try {
    const res = await fetch(`${API}/auth/signup/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, email, password })
    });
    const data = await res.json();
    if (res.ok) {
      setMsg('signup-message', '✅ Account created! You can now log in.', 'success');
      setTimeout(() => switchTab('login'), 1500);
    } else {
      const errMsg = Object.values(data).flat().join(' ');
      setMsg('signup-message', errMsg || 'Signup failed.', 'error');
    }
  } catch(e) {
    setMsg('signup-message', '⚠️ Network error – backend unreachable.', 'error');
  }
}

// ---- Service modal (stub) ----
function openService(name) {
  const token = getToken();
  if (!token) {
    alert(`Please log in first to access the ${name} service.`);
    document.getElementById('auth-section').scrollIntoView({ behavior: 'smooth' });
    return;
  }
  alert(`✅ Launching ${name} service portal… (stub — extend with real form flow)`);
}

// ---- Load simulation ----
// Fires N concurrent requests to the CPU-intensive /api/v1/compute/ endpoint.
// Designed to demonstrate HPA scale-out: watch kubectl get hpa -w in a separate terminal.
let loadRunning = false;

async function simulateLoad() {
  if (loadRunning) return;
  loadRunning = true;
  const btn = document.getElementById('load-btn');
  btn.disabled = true;
  btn.textContent = '⏳ Blasting backend CPUs…';

  const resultsEl = document.getElementById('load-results');
  const CONCURRENT = 8;   // 8 parallel requests per wave
  const WAVES      = 5;   // 5 waves = 40 total requests

  for (let wave = 1; wave <= WAVES; wave++) {
    addResult(resultsEl, `pending`, `🌊 Wave ${wave}/${WAVES} — firing ${CONCURRENT} concurrent CPU-load requests…`);

    const promises = Array.from({ length: CONCURRENT }, (_, i) => fireCompute(wave, i+1));
    const results  = await Promise.allSettled(promises);

    const ok  = results.filter(r => r.status === 'fulfilled' && r.value.ok).length;
    const err = CONCURRENT - ok;
    addResult(resultsEl, ok > err ? 'success' : 'error',
      `  Wave ${wave} done — ✅ ${ok} succeeded / ❌ ${err} failed`);
  }

  addResult(resultsEl, 'success', `🏁 All waves complete. Check HPA: kubectl get hpa -w`);
  btn.disabled = false;
  btn.textContent = '🚀 Simulate High Traffic Load';
  loadRunning = false;
}

async function fireCompute(wave, idx) {
  const start = Date.now();
  const headers = { 'Content-Type': 'application/json' };
  const token = getToken();
  if (token) headers['Authorization'] = `Token ${token}`;

  try {
    const res = await fetch(`${API}/compute/`, {
      method: 'POST',
      headers,
      body: JSON.stringify({ iterations: 5000000 })
    });
    const ms = Date.now() - start;
    const data = await res.json();
    
    addResult(document.getElementById('load-results'),
      res.ok ? 'success' : 'error',
      `  W${wave}-R${idx}: ${res.status} | ${ms}ms | result=${data.result ?? data.detail ?? 'err'}`);
    
    // Explicitly pass the ok status back to Promise.allSettled checking
    return { ok: res.ok, status: res.status };
  } catch (e) {
    const ms = Date.now() - start;
    addResult(document.getElementById('load-results'), 'error', `  W${wave}-R${idx}: Network Failed | ${ms}ms`);
    return { ok: false, status: 'Network Error' };
  }
} // <-- FIXED: Added missing closing bracket here

function addResult(container, cls, text) {
  const div = document.createElement('div');
  div.className = `result-item ${cls}`;
  div.textContent = `[${new Date().toLocaleTimeString()}] ${text}`;
  container.prepend(div);
  // Keep at most 30 entries
  while (container.children.length > 30) container.removeChild(container.lastChild);
}

function clearLoadResults() {
  document.getElementById('load-results').innerHTML = '';
}
