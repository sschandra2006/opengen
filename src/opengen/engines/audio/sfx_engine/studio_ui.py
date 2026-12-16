"""
Self-contained interactive web UI for the Universal AI Sound Effects Engine.
Served by FastAPI at GET /sfx-studio — requires zero external frontend dependencies.
"""

SFX_STUDIO_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ContentAI — Universal AI Sound Effects Studio</title>
<style>
  :root { --bg:#0b0f17; --card:#131a26; --border:#232f44; --accent:#38bdf8; --accent2:#a855f7; --text:#e2e8f0; --muted:#94a3b8; --ok:#22c55e; --warn:#f59e0b; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--text); }
  header { padding:16px 24px; border-bottom:1px solid var(--border); display:flex; align-items:center; justify-content:space-between; background:#0e1420; }
  header h1 { margin:0; font-size:18px; letter-spacing:.3px; }
  .badge { font-size:12px; padding:4px 10px; border-radius:999px; background:rgba(56,189,248,.14); color:var(--accent); border:1px solid rgba(56,189,248,.35); }
  main { display:grid; grid-template-columns:380px 1fr; gap:16px; padding:16px; max-width:1600px; margin:0 auto; }
  .panel { background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px; display:flex; flex-direction:column; gap:12px; }
  h2 { margin:0; font-size:14px; text-transform:uppercase; letter-spacing:.6px; color:var(--muted); }
  input, select, button { background:#0b101b; color:var(--text); border:1px solid var(--border); border-radius:6px; padding:7px 10px; font-size:13px; }
  button { cursor:pointer; background:#1b263b; font-weight:600; }
  button.primary { background:linear-gradient(135deg,#0284c7,#7c3aed); border:none; }
  button.danger { background:#7f1d1d; border-color:#991b1b; }
  .row { display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
  .asset-list { max-height:360px; overflow:auto; display:flex; flex-direction:column; gap:8px; }
  .asset-card { border:1px solid var(--border); border-radius:8px; padding:9px; background:#0e1420; display:flex; flex-direction:column; gap:6px; }
  .asset-card audio { width:100%; height:30px; }
  .tag { font-size:11px; padding:2px 6px; border-radius:4px; background:#1e293b; color:var(--muted); }
  .timeline-grid { display:flex; flex-direction:column; gap:8px; }
  .layer-row { border:1px solid var(--border); border-radius:8px; padding:8px 10px; background:#0e1420; }
  .layer-title { font-size:12px; font-weight:700; color:var(--accent); margin-bottom:6px; display:flex; justify-content:space-between; }
  .track-bar { position:relative; height:32px; background:#070a10; border-radius:6px; overflow:hidden; border:1px solid #1e293b; }
  .clip-pill { position:absolute; top:3px; height:24px; border-radius:4px; padding:0 6px; font-size:11px; line-height:24px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; cursor:pointer; background:rgba(56,189,248,.28); border:1px solid var(--accent); color:#fff; }
  .clip-pill.selected { background:rgba(168,85,247,.5); border-color:var(--accent2); }
  .compare-grid { display:grid; grid-template-columns:1fr 1fr; gap:12px; }
  video { width:100%; max-height:300px; background:#000; border-radius:8px; border:1px solid var(--border); }
  pre { background:#070a10; padding:10px; border-radius:8px; font-size:12px; overflow:auto; max-height:180px; border:1px solid var(--border); }
</style>
</head>
<body>
<header>
  <h1>Universal AI Sound Effects Studio</h1>
  <div class="row">
    <span class="badge" id="transitionBadge">Default Transition: loading...</span>
    <button onclick="bootstrapLib()">Refresh / Bootstrap Library</button>
  </div>
</header>
<main>
  <!-- LEFT: Library, Upload, Extraction & Transition Manager -->
  <section class="panel">
    <h2>1. SFX Library & Search</h2>
    <div class="row">
      <input id="searchQ" placeholder="Search keywords (impact, door, funny...)" style="flex:1" oninput="loadAssets()">
      <select id="catFilter" onchange="loadAssets()">
        <option value="">All Categories</option>
        <option>transitions</option><option>funny</option><option>cartoon</option>
        <option>impacts</option><option>footsteps</option><option>doors</option>
        <option>locks</option><option>notifications</option><option>digital</option>
        <option>suspense</option><option>reveal</option><option>magical</option>
        <option>objects</option><option>reactions</option><option>ambience</option>
      </select>
    </div>
    <div class="asset-list" id="assetList"></div>

    <h2>2. Upload & Extract SFX</h2>
    <div class="row">
      <input type="file" id="uploadFile" accept=".wav,.mp3,.ogg,.aac,.m4a" style="flex:1">
      <select id="uploadCat">
        <option value="cartoon">cartoon</option><option value="funny">funny</option>
        <option value="transitions">transitions</option><option value="impacts">impacts</option>
        <option value="footsteps">footsteps</option><option value="doors">doors</option>
        <option value="locks">locks</option><option value="notifications">notifications</option>
        <option value="digital">digital</option><option value="suspense">suspense</option>
        <option value="reveal">reveal</option><option value="objects">objects</option>
      </select>
      <button onclick="uploadSFX()">Upload SFX</button>
    </div>
    <div class="row">
      <input id="extractPath" placeholder="Compilation audio path (MP3/WAV) to auto-split" style="flex:1">
      <button onclick="extractCompilation()">Auto-Extract</button>
    </div>
    <div id="extractStatus" style="font-size:12px;color:var(--muted)"></div>
  </section>

  <!-- RIGHT: Video Processing, 6-Layer Timeline Editor, A/B Compare & QC -->
  <section class="panel">
    <h2>3. Video Sound Design & 6-Layer Timeline</h2>
    <div class="row">
      <input id="srcVideo" value="channels/channel_1_roblox/renders/dave_grandma_20261128_master.mp4" style="flex:2" placeholder="Source video MP4">
      <input id="storyboardPath" value="channels/channel_1_roblox/episodes/dave_grandma_20261128.json" style="flex:2" placeholder="Optional storyboard JSON">
      <input id="musicPath" value="storage/music/do i clench my fists - ultra slowed (best part only) - Accede.mp3" style="flex:1.5" placeholder="Optional BGM path">
      <button class="primary" onclick="processVideo()">Analyze & Enhance</button>
    </div>
    <div id="procStatus" style="font-size:12px;color:var(--ok)"></div>

    <div class="timeline-grid" id="timelineGrid"></div>

    <div class="row" id="editorBar" style="display:none;background:#0e1420;padding:10px;border-radius:8px;border:1px solid var(--border)">
      <span id="selLabel" style="font-size:12px;font-weight:700"></span>
      <label style="font-size:12px">Start (s): <input id="editStart" type="number" step="0.05" style="width:85px"></label>
      <label style="font-size:12px">Volume: <input id="editVol" type="number" step="0.05" min="0" max="1.5" style="width:75px"></label>
      <button onclick="savePlacement()">Update Clip</button>
      <button class="danger" onclick="deletePlacement()">Remove</button>
      <button class="primary" onclick="regenerateAudioOnly()">Regenerate Audio Only</button>
    </div>

    <h2>4. A/B Compare: Original vs Enhanced Audio</h2>
    <div class="compare-grid">
      <div><div style="font-size:12px;color:var(--muted);margin-bottom:4px">Original Video</div><video id="origVid" controls></video></div>
      <div><div style="font-size:12px;color:var(--muted);margin-bottom:4px">Enhanced Video</div><video id="enhVid" controls></video></div>
    </div>

    <h2>5. Audio Quality Control Report</h2>
    <pre id="qcReportBox">Run "Analyze & Enhance" or load a timeline to view QC metrics.</pre>
  </section>
</main>

<script>
let currentTimelinePath = null;
let currentOutVideo = null;
let currentDuration = 55.0;
let selectedPlacement = null;

async function api(url, opts={}) {
  const r = await fetch(url, opts);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

async function loadTransition() {
  const tr = await api('/api/v1/sfx/transition');
  document.getElementById('transitionBadge').textContent = `Default Transition: ${tr.default_asset_id}`;
}

async function bootstrapLib() {
  await api('/api/v1/sfx/bootstrap', {method:'POST'});
  await loadAssets();
  await loadTransition();
}

async function loadAssets() {
  const q = encodeURIComponent(document.getElementById('searchQ').value || '');
  const cat = encodeURIComponent(document.getElementById('catFilter').value || '');
  const data = await api(`/api/v1/sfx/assets?q=${q}&category=${cat}`);
  const box = document.getElementById('assetList');
  box.innerHTML = '';
  for (const a of data.assets) {
    const div = document.createElement('div');
    div.className = 'asset-card';
    div.innerHTML = `
      <div class="row" style="justify-content:space-between">
        <strong>${a.name}</strong>
        <span class="tag">${a.category} / ${a.mood} (${a.duration}s)</span>
      </div>
      <audio controls preload="none" src="/api/v1/sfx/assets/${encodeURIComponent(a.id)}/audio"></audio>
      <div class="row">
        <select onchange="recat('${a.id}', this.value)">
          ${['transitions','funny','cartoon','impacts','footsteps','doors','locks','notifications','digital','suspense','reveal','objects','ambience'].map(c => `<option ${c===a.category?'selected':''}>${c}</option>`).join('')}
        </select>
        <button onclick="setDefaultTr('${a.id}')">Set Default Transition</button>
      </div>`;
    box.appendChild(div);
  }
}

async function recat(id, category) {
  await api(`/api/v1/sfx/assets/${encodeURIComponent(id)}`, {
    method:'PATCH', headers:{'Content-Type':'application/json'}, body:JSON.stringify({category})
  });
}

async function setDefaultTr(asset_id) {
  await api('/api/v1/sfx/transition/default', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({asset_id})
  });
  await loadTransition();
}

async function uploadSFX() {
  const f = document.getElementById('uploadFile').files[0];
  if (!f) return alert('Choose an audio file first.');
  const fd = new FormData();
  fd.append('file', f);
  fd.append('category', document.getElementById('uploadCat').value);
  await api('/api/v1/sfx/upload', {method:'POST', body:fd});
  await loadAssets();
}

async function extractCompilation() {
  const path = document.getElementById('extractPath').value.trim();
  if (!path) return alert('Enter path to compilation audio file.');
  document.getElementById('extractStatus').textContent = 'Extracting...';
  const res = await api('/api/v1/sfx/extract', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({source_path:path})
  });
  document.getElementById('extractStatus').textContent = `Extracted ${res.count} clips and registered in catalog.`;
  await loadAssets();
}

async function processVideo() {
  const src = document.getElementById('srcVideo').value.trim();
  const sb = document.getElementById('storyboardPath').value.trim() || null;
  const bgm = document.getElementById('musicPath').value.trim() || null;
  document.getElementById('procStatus').textContent = 'Analyzing scenes, detecting actions, syncing 6 layers & running QC...';
  const res = await api('/api/v1/sfx/process', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({video_path:src, storyboard_path:sb, music_path:bgm})
  });
  currentTimelinePath = res.timeline_path;
  currentOutVideo = res.output_video;
  currentDuration = res.qc_report.duration_sec || 55.0;
  document.getElementById('procStatus').textContent = `Rendered ${res.output_video} (${res.qc_report.integrated_lufs} LUFS, TP ${res.qc_report.true_peak_db} dBFS)`;
  document.getElementById('origVid').src = `/api/v1/sfx/media?path=${encodeURIComponent(src)}`;
  document.getElementById('enhVid').src = `/api/v1/sfx/media?path=${encodeURIComponent(res.output_video)}&t=${Date.now()}`;
  document.getElementById('qcReportBox').textContent = JSON.stringify(res.qc_report, null, 2);
  renderTimeline(res.timeline);
}

function renderTimeline(layers) {
  const grid = document.getElementById('timelineGrid');
  grid.innerHTML = '';
  const order = ['dialogue','music','ambience','action_sfx','transition_sfx','comedic_dramatic_sfx'];
  for (const lname of order) {
    const clips = layers[lname] || [];
    const row = document.createElement('div');
    row.className = 'layer-row';
    row.innerHTML = `<div class="layer-title"><span>${lname.toUpperCase()}</span><span>${clips.length} clips</span></div><div class="track-bar"></div>`;
    const bar = row.querySelector('.track-bar');
    for (const c of clips) {
      const left = Math.max(0, (c.start_time / currentDuration) * 100);
      const width = Math.max(1.5, ((c.end_time - c.start_time) / currentDuration) * 100);
      const pill = document.createElement('div');
      pill.className = 'clip-pill' + (selectedPlacement && selectedPlacement.placement_id === c.placement_id ? ' selected' : '');
      pill.style.left = left + '%';
      pill.style.width = Math.min(100 - left, width) + '%';
      pill.title = `${c.asset_id} [${c.start_time}s - ${c.end_time}s] vol=${c.volume}`;
      pill.textContent = `${c.asset_id} (${c.start_time}s)`;
      pill.onclick = () => selectPlacement(c);
      bar.appendChild(pill);
    }
    grid.appendChild(row);
  }
}

function selectPlacement(c) {
  selectedPlacement = c;
  document.getElementById('editorBar').style.display = 'flex';
  document.getElementById('selLabel').textContent = `${c.placement_id} (${c.asset_id})`;
  document.getElementById('editStart').value = c.start_time;
  document.getElementById('editVol').value = c.volume;
}

async function savePlacement() {
  if (!selectedPlacement || !currentTimelinePath) return;
  const res = await api('/api/v1/sfx/timeline/placement', {
    method:'PATCH', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({
      timeline_path: currentTimelinePath,
      placement_id: selectedPlacement.placement_id,
      start_time: parseFloat(document.getElementById('editStart').value),
      volume: parseFloat(document.getElementById('editVol').value)
    })
  });
  renderTimeline(res.timeline);
}

async function deletePlacement() {
  if (!selectedPlacement || !currentTimelinePath) return;
  const res = await api('/api/v1/sfx/timeline/placement', {
    method:'DELETE', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({timeline_path:currentTimelinePath, placement_id:selectedPlacement.placement_id})
  });
  selectedPlacement = null;
  document.getElementById('editorBar').style.display = 'none';
  renderTimeline(res.timeline);
}

async function regenerateAudioOnly() {
  if (!currentTimelinePath) return;
  const src = document.getElementById('srcVideo').value.trim();
  document.getElementById('procStatus').textContent = 'Regenerating audio mix only...';
  const res = await api('/api/v1/sfx/regenerate', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({source_video_path:src, timeline_path:currentTimelinePath, output_video_path:currentOutVideo})
  });
  document.getElementById('enhVid').src = `/api/v1/sfx/media?path=${encodeURIComponent(res.output_video)}&t=${Date.now()}`;
  document.getElementById('qcReportBox').textContent = JSON.stringify(res.qc_report, null, 2);
  document.getElementById('procStatus').textContent = `Audio regenerated cleanly (${res.qc_report.integrated_lufs} LUFS).`;
}

loadAssets();
loadTransition();
</script>
</body>
</html>
"""
