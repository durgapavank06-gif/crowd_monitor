// ---------------------------------------------------------------------------
// Clock & Uptime
// ---------------------------------------------------------------------------
let startTime = Date.now();
function updateClock() {
  document.getElementById('clock').textContent = new Date().toLocaleTimeString('en-GB');
  const s = Math.floor((Date.now() - startTime) / 1000);
  document.getElementById('uptime').textContent =
    `${String(Math.floor(s / 3600)).padStart(2, '0')}:${String(Math.floor((s % 3600) / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}
setInterval(updateClock, 1000); updateClock();

// ---------------------------------------------------------------------------
// Chart
// ---------------------------------------------------------------------------
const ctx = document.getElementById('crowdChart').getContext('2d');
const chart = new Chart(ctx, {
  type: 'line',
  data: { labels: [], datasets: [{ label: 'People', data: [], borderColor: '#00c8ff', backgroundColor: 'rgba(0,200,255,0.06)', borderWidth: 2, pointRadius: 2, tension: 0.4, fill: true }] },
  options: {
    responsive: true, maintainAspectRatio: false, animation: false,
    plugins: { legend: { display: false } },
    scales: {
      x: { ticks: { color: '#4b5e78', font: { size: 9 }, maxTicksLimit: 6 }, grid: { color: 'rgba(255,255,255,0.04)' } },
      y: { ticks: { color: '#4b5e78', font: { size: 9 } }, grid: { color: 'rgba(255,255,255,0.04)' }, beginAtZero: true }
    }
  }
});

// ---------------------------------------------------------------------------
// Source switching
// ---------------------------------------------------------------------------
let currentSource = 'webcam';
function switchSource(src) {
  currentSource = src;
  document.getElementById('tabWebcam').classList.toggle('active', src === 'webcam');
  document.getElementById('tabVideo').classList.toggle('active', src === 'video');
  document.getElementById('uploadZone').style.display = src === 'video' ? 'flex' : 'none';
  if (src === 'webcam') {
    fetch('/switch_source', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ source: 'webcam' }) });
    document.getElementById('sourceBadge').textContent = '📷 WEBCAM';
    addLog('Switched to webcam', 'info-log');
  }
}

function updateFileName(input) {
  const name = input.files[0]?.name || 'Choose video file...';
  document.getElementById('fileLabel').textContent = '📁 ' + name;
}

async function uploadVideo() {
  const file = document.getElementById('videoFile').files[0];
  if (!file) { alert('Please select a video file first!'); return; }
  const status = document.getElementById('uploadStatus');
  status.style.color = 'var(--accent)';
  status.textContent = '⏳ Uploading...';
  const formData = new FormData();
  formData.append('video', file);
  try {
    const res = await fetch('/upload_video', { method: 'POST', body: formData });
    const data = await res.json();
    if (data.status === 'success') {
      status.style.color = 'var(--safe)';
      status.textContent = '✅ Analyzing: ' + data.filename;
      document.getElementById('sourceBadge').textContent = '🎬 VIDEO';
      document.getElementById('chartBadge').textContent = 'VIDEO';
      addLog('Video uploaded: ' + data.filename, 'safe-log');
    } else {
      status.style.color = 'var(--danger)';
      status.textContent = '❌ Error: ' + data.error;
    }
  } catch (e) {
    status.style.color = 'var(--danger)';
    status.textContent = '❌ Upload failed';
  }
}

// ---------------------------------------------------------------------------
// Heatmap
// ---------------------------------------------------------------------------
let heatmapOn = false;
async function toggleHeatmap() {
  const res = await fetch('/toggle_heatmap');
  const data = await res.json();
  heatmapOn = data.heatmap;
  document.getElementById('heatmapBtn').classList.toggle('active', heatmapOn);
  document.getElementById('heatmapBtn').textContent = heatmapOn ? '🌡 HEATMAP: ON' : '🌡 TOGGLE HEATMAP';
  addLog(heatmapOn ? 'Heatmap enabled' : 'Heatmap disabled', 'info-log');
}

// ---------------------------------------------------------------------------
// Threshold
// ---------------------------------------------------------------------------
async function updateThreshold() {
  const safe = parseInt(document.getElementById('safeInput').value);
  const mod = parseInt(document.getElementById('modInput').value);
  if (mod <= safe) { alert('Moderate must be greater than Safe!'); return; }
  await fetch('/set_threshold', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ safe, moderate: mod }) });
  document.getElementById('safeLabel').textContent = `SAFE ≤${safe}`;
  document.getElementById('modLabel').textContent = `MOD ≤${mod}`;
  addLog(`Thresholds → Safe:${safe} Mod:${mod}`, 'info-log');
}

// ---------------------------------------------------------------------------
// Export
// ---------------------------------------------------------------------------
function exportReport() { window.location.href = '/export_report'; addLog('Excel report downloaded', 'safe-log'); }

// ---------------------------------------------------------------------------
// Event Log
// ---------------------------------------------------------------------------
function addLog(msg, cls) {
  const list = document.getElementById('logList');
  const li = document.createElement('li'); li.className = cls;
  const t = document.createElement('span'); t.className = 'log-time'; t.textContent = new Date().toLocaleTimeString('en-GB');
  const m = document.createElement('span'); m.className = 'log-msg'; m.textContent = msg;
  li.appendChild(t); li.appendChild(m); list.prepend(li);
  if (list.children.length > 40) list.removeChild(list.lastChild);
}

// ---------------------------------------------------------------------------
// Alarm
// ---------------------------------------------------------------------------
let beepInterval = null;
const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
function playBeep() {
  const o = audioCtx.createOscillator(), g = audioCtx.createGain();
  o.connect(g); g.connect(audioCtx.destination);
  o.frequency.value = 880; o.type = 'square';
  g.gain.setValueAtTime(0.2, audioCtx.currentTime);
  g.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.4);
  o.start(); o.stop(audioCtx.currentTime + 0.4);
}
function manageAlarm(on) {
  if (on && !beepInterval) { beepInterval = setInterval(playBeep, 1200); playBeep(); }
  else if (!on && beepInterval) { clearInterval(beepInterval); beepInterval = null; }
}

// ---------------------------------------------------------------------------
// Polling
// ---------------------------------------------------------------------------
let lastRisk = '', totalAlerts = 0;

function riskClass(risk) {
  return { SAFE: 'safe', MODERATE: 'moderate', HIGH: 'high', CRITICAL: 'critical' }[risk] || 'safe';
}
function riskColor(risk) {
  return { SAFE: 'var(--safe)', MODERATE: 'var(--moderate)', HIGH: 'var(--high)', CRITICAL: 'var(--danger)' }[risk] || 'var(--safe)';
}
function riskIcon(risk) {
  return { SAFE: '🟢', MODERATE: '🟡', HIGH: '🟠', CRITICAL: '🔴' }[risk] || '🟢';
}
function isAlertLevel(risk) {
  return risk === 'HIGH' || risk === 'CRITICAL';
}

async function fetchStats() {
  try {
    const data = await (await fetch('/stats')).json();
    const { count, risk, risk_score, density, surge, chaos } = data;

    // Count ring
    document.getElementById('countNum').textContent = count;
    const ring = document.getElementById('countRing');
    ring.className = 'count-ring ' + riskClass(risk) + '-ring';
    document.getElementById('countNum').style.color = riskColor(risk);

    // Risk badge
    const badge = document.getElementById('riskBadge');
    badge.className = 'risk-badge ' + riskClass(risk);
    document.getElementById('riskIcon').textContent = riskIcon(risk);
    document.getElementById('riskText').textContent = risk;

    // Density meter (now driven by risk_score 0-1)
    const fill = document.getElementById('meterFill');
    fill.style.width = Math.min(risk_score * 100, 100) + '%';
    fill.style.background = riskColor(risk);

    // Factor bars
    setFactorBar('densityBar', density);
    setFactorBar('surgeBar', surge);
    setFactorBar('chaosBar', chaos);
    if (document.getElementById('riskScoreVal')) {
      document.getElementById('riskScoreVal').textContent = (risk_score * 100).toFixed(0) + '%';
    }

    // Alert overlay / banner
    document.getElementById('alertOverlay').classList.toggle('show', isAlertLevel(risk));
    document.getElementById('alertBanner').classList.toggle('show', isAlertLevel(risk));
    manageAlarm(isAlertLevel(risk));

    // Log
    if (risk !== lastRisk) {
      const cls = { SAFE: 'safe-log', MODERATE: 'mod-log', HIGH: 'alert-log', CRITICAL: 'alert-log' }[risk] || 'info-log';
      addLog(`Status → ${risk} (${count} people, score ${(risk_score * 100).toFixed(0)}%)`, cls);
      if (isAlertLevel(risk)) { totalAlerts++; document.getElementById('totalAlerts').textContent = totalAlerts; }
      lastRisk = risk;
    }
  } catch (e) { }
}

function setFactorBar(id, value) {
  const el = document.getElementById(id);
  if (!el) return;
  const pct = Math.min(value * 100, 100);
  el.style.width = pct + '%';
  if (pct < 30) el.style.background = 'var(--safe)';
  else if (pct < 60) el.style.background = 'var(--moderate)';
  else if (pct < 80) el.style.background = 'var(--high)';
  else el.style.background = 'var(--danger)';
}

async function fetchHistory() {
  try {
    const data = await (await fetch('/history')).json();
    chart.data.labels = data.map(d => d.time);
    chart.data.datasets[0].data = data.map(d => d.count);
    chart.update();
  } catch (e) { }
}

setInterval(fetchStats, 800);
setInterval(fetchHistory, 2000);
fetchStats(); fetchHistory();
addLog('System initialized · CAM-01 active', 'info-log');

