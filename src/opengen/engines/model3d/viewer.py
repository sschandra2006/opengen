"""
Orizine Print ATM — "ATM Anatomy" Interactive 3D Studio
(Digitalist In-World Callouts + PC Anatomy Multi-Scale Hierarchy + Three.js + Anime.js).
- NEVER isolates parts in a black void: unselected ATM stays as a 12% ghosted blueprint shell
  with crisp EdgesGeometry outlines, while the active subsystem stays 100% solid.
- Level 1: Full Orange & Black ATM (Small 10" Screen + 4x3 Keypad PIN -> A4 Flow)
- Level 2: Subsystem In-Context + Connected Wires + CSS2D 3D Leader Callouts
- Level 3: In-Place Micro-Dissection (Pi 5 Heatsink/NVMe, Printer Drum/Fuser, PTC Fins)
- Unified 0-100% Anatomy Teardown Scrubber + Digitalist Airflow & Thermal Physics Overlay.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path


class Viewer3DBuilder:
    """Generates the self-contained ATM Anatomy Three.js + Anime.js + CSS2D HTML studio."""

    @classmethod
    def build_html(
        cls,
        glb_path: Path,
        manifest_path: Path,
        output_html_path: Path,
        title: str = "Orizine Print ATM — 3D Anatomy & Wiring Studio",
        diagram_svg_path: Path | None = None,
    ) -> str:
        glb_b64 = base64.b64encode(glb_path.read_bytes()).decode("ascii")
        manifest_json = manifest_path.read_text(encoding="utf-8")
        diagram_svg = (
            diagram_svg_path.read_text(encoding="utf-8")
            if diagram_svg_path and diagram_svg_path.exists()
            else ""
        )
        html = cls._render_template(
            title=title,
            glb_b64=glb_b64,
            manifest_json=manifest_json,
            diagram_svg=diagram_svg,
        )
        output_html_path.parent.mkdir(parents=True, exist_ok=True)
        output_html_path.write_text(html, encoding="utf-8")
        return str(output_html_path)

    @staticmethod
    def _render_template(title: str, glb_b64: str, manifest_json: str, diagram_svg: str) -> str:
        safe_title = json.dumps(title)
        safe_diagram = json.dumps(diagram_svg)
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{title}</title>
<script src="https://cdn.jsdelivr.net/npm/animejs@3.2.2/lib/anime.min.js"></script>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{background:#080a0f;color:#f1f5f9;font-family:Inter,system-ui,-apple-system,sans-serif;overflow:hidden;height:100vh;display:grid;grid-template-columns:288px 1fr 365px}}
  @media (max-width: 1180px){{body{{grid-template-columns:245px 1fr 305px}}}}
  aside{{background:#0c1018;border-right:1px solid #1f2937;padding:11px;overflow-y:auto;display:flex;flex-direction:column;gap:9px}}
  aside.right{{border-right:none;border-left:1px solid #1f2937}}
  h1{{font-size:13px;font-weight:800;color:#fb923c;letter-spacing:.02em}}
  h2{{font-size:10.5px;text-transform:uppercase;letter-spacing:.08em;color:#9ca3af;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center}}
  .card{{background:#111827;border:1px solid #1f2937;border-radius:10px;padding:9px}}
  .grid2{{display:grid;grid-template-columns:1fr 1fr;gap:5px}}
  .grid3{{display:grid;grid-template-columns:repeat(3,1fr);gap:4px}}
  .tabs{{display:grid;grid-template-columns:repeat(3,1fr);gap:4px;background:#080a0f;padding:4px;border-radius:8px;border:1px solid #1f2937}}
  .tab-btn{{text-align:center;font-size:10.5px;padding:6px 4px;border:none;border-radius:6px;background:transparent;color:#9ca3af;cursor:pointer;font-weight:600}}
  .tab-btn.active{{background:#ea580c;color:#fff}}
  button{{background:#1f2937;color:#f3f4f6;border:1px solid #374151;border-radius:7px;padding:6px 7px;font-size:10.5px;cursor:pointer;text-align:left;transition:.15s}}
  button:hover,button.active{{background:#ea580c;border-color:#fb923c;color:#fff}}
  button.part-btn{{width:100%;display:flex;justify-content:space-between;align-items:center;padding:6px 8px;margin-bottom:4px;background:#0b0f17;border-color:#1f2937}}
  button.part-btn:hover,button.part-btn.active{{background:#7c2d12;border-color:#fb923c;color:#fff}}
  .kp-btn{{text-align:center;font-weight:700;font-size:12px;padding:6px 0}}
  .grp-title{{font-size:10px;font-weight:700;color:#fb923c;text-transform:uppercase;letter-spacing:.07em;margin:7px 0 4px}}
  label{{display:flex;justify-content:space-between;font-size:10.5px;color:#d1d5db;margin-bottom:3px}}
  input[type=range]{{width:100%;accent-color:#f97316}}
  select{{width:100%;background:#1f2937;color:#f3f4f6;border:1px solid #374151;border-radius:6px;padding:6px;font-size:11px}}
  #viewport{{position:relative;width:100%;height:100%;background:radial-gradient(circle at 50% 35%,#1a2230 0%,#080a0f 84%)}}
  #topBar{{position:absolute;top:12px;left:12px;right:12px;display:flex;justify-content:space-between;align-items:flex-start;pointer-events:none;z-index:10;gap:8px;flex-wrap:wrap}}
  .pill-bar{{pointer-events:auto;display:flex;gap:6px;flex-wrap:wrap;align-items:center;background:rgba(12,16,24,.90);border:1px solid #374151;border-radius:9px;padding:5px 8px;backdrop-filter:blur(6px)}}
  .chip{{font-size:10px;padding:3px 8px;border-radius:99px;border:1px solid #374151;background:#111827;color:#d1d5db;cursor:pointer}}
  .chip.active{{border-color:#fb923c;background:#c2410c;color:#fff}}
  .crumb{{font-size:10.5px;color:#9ca3af;cursor:pointer}}
  .crumb:hover{{color:#fb923c}}
  #bottomBar{{position:absolute;bottom:12px;left:12px;right:12px;display:flex;flex-direction:column;gap:6px;pointer-events:none;z-index:10}}
  .timeline-bar{{pointer-events:auto;display:flex;align-items:center;gap:10px;background:rgba(12,16,24,.92);border:1px solid #374151;border-radius:10px;padding:7px 12px;backdrop-filter:blur(6px)}}
  .badge{{display:inline-block;padding:2px 6px;border-radius:99px;font-size:9.5px;font-weight:700;background:#064e3b;color:#34d399}}
  .plain-box{{background:#0b0f17;border:1px solid #1f2937;border-left:3px solid #f97316;border-radius:7px;padding:8px;margin-bottom:7px;font-size:11px;line-height:1.45;color:#f3f4f6}}
  .conn-pill{{background:#0b0f17;border:1px solid #1f2937;border-left:3px solid #38bdf8;border-radius:6px;padding:6px 8px;margin-bottom:5px;font-size:10.5px;line-height:1.35}}
  .kv{{display:flex;justify-content:space-between;gap:8px;font-size:10.5px;padding:3.5px 0;border-bottom:1px solid #1f2937}}
  .kv span{{color:#9ca3af}}
  .kv b,.kv strong{{color:#f3f4f6;text-align:right}}
  .step-card{{border:1px solid #1f2937;background:#0b0f17;border-radius:7px;padding:7px;margin-bottom:6px;cursor:pointer}}
  .step-card.active{{border-color:#fb923c;background:#7c2d12}}
  .json-box{{background:#05070b;border:1px solid #1f2937;border-radius:6px;padding:7px;font-family:ui-monospace,monospace;font-size:10px;color:#fdba74;white-space:pre-wrap;word-break:break-word;max-height:130px;overflow-y:auto}}
  /* Digitalist Floating 3D Leader Callouts */
  .callout-tag{{display:flex;align-items:center;gap:5px;pointer-events:none;transform:translate(8px,-50%)}}
  .callout-dot{{width:7px;height:7px;border-radius:99px;background:#fb923c;border:1.5px solid #fff;box-shadow:0 0 8px #f97316}}
  .callout-line{{width:18px;height:1.5px;background:#fb923c}}
  .callout-pill{{background:rgba(10,14,22,0.92);border:1px solid #fb923c;color:#f8fafc;padding:2px 7px;border-radius:5px;font-size:10px;font-weight:600;white-space:nowrap;box-shadow:0 4px 12px rgba(0,0,0,0.5)}}
  .callout-pill.primary{{background:#c2410c;border-color:#fde047;color:#fff}}
  #diagramModal{{position:fixed;inset:24px;background:#090d16;border:1px solid #fb923c;border-radius:14px;z-index:30;display:none;flex-direction:column;box-shadow:0 24px 60px rgba(0,0,0,.75)}}
  #diagramModal.open{{display:flex}}
  #diagramBody{{flex:1;overflow:auto;padding:12px;display:flex;justify-content:center;align-items:center}}
  #diagramBody svg{{max-width:100%;height:auto}}
</style>
<script type="importmap">
{{
  "imports": {{
    "three": "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js",
    "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/"
  }}
}}
</script>
</head>
<body>
<aside>
  <div>
    <h1 id="titleEl"></h1>
    <div style="font-size:10.5px;color:#9ca3af;margin-top:3px">ATM Anatomy Twin · <span class="badge" id="hardBadge">PASS</span></div>
  </div>
  <div class="card">
    <h2>Interactive PIN Keypad → A4 Flow</h2>
    <div style="font-family:monospace;font-size:12px;background:#05070b;border:1px solid #374151;border-radius:6px;padding:5px 8px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center">
      <span id="pinDisplay" style="color:#fb923c;font-weight:700">PIN: _ _ _ _ _ _</span>
      <span id="pinStatus" style="font-size:10px;color:#9ca3af">READY</span>
    </div>
    <div class="grid3" id="keypadUi">
      <button class="kp-btn" data-k="1">1</button><button class="kp-btn" data-k="2">2</button><button class="kp-btn" data-k="3">3</button>
      <button class="kp-btn" data-k="4">4</button><button class="kp-btn" data-k="5">5</button><button class="kp-btn" data-k="6">6</button>
      <button class="kp-btn" data-k="7">7</button><button class="kp-btn" data-k="8">8</button><button class="kp-btn" data-k="9">9</button>
      <button class="kp-btn" data-k="CLR" style="color:#f87171">CLR</button><button class="kp-btn" data-k="0">0</button><button class="kp-btn" data-k="GO" style="background:#ea580c;color:#fff">GO</button>
    </div>
    <button id="demoPinBtn" style="width:100%;margin-top:6px;text-align:center;background:#c2410c;border-color:#fb923c;font-weight:700">▶ Demo PIN (482910) &amp; Show A4 Flow</button>
  </div>
  <div class="card">
    <h2>ATM Views <button id="diagOpenBtn" style="padding:3px 7px;font-size:10px;background:#1d4ed8;border-color:#60a5fa">Wiring Diagram</button></h2>
    <div class="grid2" id="camBtns"></div>
    <div style="margin-top:6px" class="grid2">
      <button id="projBtn">Proj: Perspective</button>
      <button id="resetAllBtn">Full ATM Reset</button>
    </div>
  </div>
  <div class="card">
    <h2>Animated Stories</h2>
    <div class="grid2" id="animBtns"></div>
    <div style="margin-top:5px" class="grid2">
      <button id="airflowBtn">🌬 Airflow &amp; Heat</button>
      <button id="xrayBtn">Shell: Solid</button>
    </div>
  </div>
  <div class="card">
    <h2>Paper Supply Tier</h2>
    <select id="tierSelect">
      <option value="custom_elevator">2,000+ Sheet Elevator + Flap #1</option>
      <option value="pf1100">2x Kyocera PF-1100 Drawers (750s)</option>
      <option value="stock">Stock Cassette 1 (250s)</option>
    </select>
  </div>
</aside>

<main id="viewport">
  <div id="topBar">
    <div class="pill-bar" id="breadcrumbBar">
      <span class="crumb" id="crumbRoot" style="color:#fb923c;font-weight:700">Full ATM Kiosk</span>
      <span id="crumbGroupWrap" style="display:none;color:#6b7280"> › <span class="crumb" id="crumbGroup"></span></span>
      <span id="crumbPartWrap" style="display:none;color:#6b7280"> › <span style="color:#f8fafc;font-weight:600" id="crumbPart"></span></span>
    </div>
    <div class="pill-bar" id="pathFilters" style="display:none">
      <span class="chip active" data-cat="all">All Wires</span>
      <span class="chip" data-cat="ac_power" style="border-color:#ef4444">16A Power</span>
      <span class="chip" data-cat="dc_power" style="border-color:#f59e0b">24V DC</span>
      <span class="chip" data-cat="data_serial" style="border-color:#38bdf8">Screen/USB</span>
      <span class="chip" data-cat="data_lan" style="border-color:#22c55e">LAN</span>
      <span class="chip" data-cat="sensor_io" style="border-color:#a855f7">Sensors</span>
      <span class="chip" data-cat="paper_path" style="border-color:#e2e8f0">Paper</span>
    </div>
    <div class="pill-bar">
      <span class="chip active" id="labelsToggleBtn">3D Callouts: On</span>
      <span class="chip" id="dissectToggleBtn">🔬 Micro-Dissect: Off</span>
    </div>
  </div>

  <div id="bottomBar">
    <div class="timeline-bar">
      <button id="autoDissectBtn" style="padding:5px 10px;background:#c2410c;border-color:#fb923c;font-weight:700;white-space:nowrap">▶ Auto Dissect</button>
      <div style="flex:1">
        <div style="display:flex;justify-content:space-between;font-size:10px;color:#d1d5db;margin-bottom:2px">
          <span>Anatomy Disassembly Timeline (Doors → Subsystems → Micro-Layers → Wiring)</span>
          <strong id="expVal" style="color:#fb923c">0%</strong>
        </div>
        <input id="expSlider" type="range" min="0" max="100" value="0"/>
      </div>
    </div>
  </div>
</main>

<aside class="right">
  <div class="tabs">
    <button class="tab-btn active" data-tab="parts">All Parts</button>
    <button class="tab-btn" data-tab="inspect">Part Anatomy</button>
    <button class="tab-btn" data-tab="test">Build &amp; Test</button>
  </div>

  <div id="tab-parts" class="tab-pane" style="display:flex;flex-direction:column;gap:4px">
    <div class="card">
      <h2>Click Any Part → Show In ATM Context</h2>
      <div id="partsButtons"></div>
    </div>
  </div>

  <div id="tab-inspect" class="tab-pane" style="display:none;flex-direction:column;gap:8px">
    <div class="card">
      <h2>Scale Level (In-Context Never Void)</h2>
      <div class="grid2">
        <button id="btnCtxGroup" class="active">In ATM Group (X-Ray)</button>
        <button id="btnCtxMicro">🔬 Dissect Layers</button>
      </div>
    </div>
    <div class="card">
      <h2>Plain-English Hardware Guide</h2>
      <div id="plainGuide" style="font-size:10.5px;color:#9ca3af">Click any part in "All Parts" or directly on the 3D ATM.</div>
    </div>
    <div class="card">
      <h2>Connections (Wires &amp; Mechanical Drive)</h2>
      <div id="partWires" style="font-size:10.5px;color:#9ca3af">Connections light up inside the ATM here.</div>
    </div>
    <div class="card">
      <h2>Exact 3D Position &amp; Size</h2>
      <div id="partCoords"></div>
    </div>
  </div>

  <div id="tab-test" class="tab-pane" style="display:none;flex-direction:column;gap:8px">
    <div class="card">
      <h2>Step-by-Step Build <button id="resetStepBtn" style="padding:2px 6px;font-size:9.5px">Show Full</button></h2>
      <div id="buildStepsList"></div>
    </div>
    <div class="card">
      <h2>Bench-Test Simulator</h2>
      <div class="grid2" id="benchBtns"></div>
      <div class="json-box" id="jsonLog" style="margin-top:6px"></div>
    </div>
  </div>
</aside>

<div id="diagramModal">
  <div style="display:flex;justify-content:space-between;align-items:center;padding:10px 16px;border-bottom:1px solid #1f2937">
    <strong style="font-size:13px;color:#fb923c">Orizine Print ATM — Wiring &amp; Zone Map (Click any box to highlight inside ATM)</strong>
    <button id="diagCloseBtn">Close</button>
  </div>
  <div id="diagramBody"></div>
</div>

<script type="module">
import * as THREE from 'three';
import {{ OrbitControls }} from 'three/addons/controls/OrbitControls.js';
import {{ GLTFLoader }} from 'three/addons/loaders/GLTFLoader.js';
import {{ CSS2DRenderer, CSS2DObject }} from 'three/addons/renderers/CSS2DRenderer.js';

const MANIFEST = {manifest_json};
const GLB_B64 = "{glb_b64}";
const DIAGRAM_SVG = {safe_diagram};
document.getElementById('titleEl').textContent = {safe_title};
document.getElementById('hardBadge').textContent = MANIFEST.hardness_validation?.passed ? 'HARDNESS PASS' : 'CHECK';
if (DIAGRAM_SVG) document.getElementById('diagramBody').innerHTML = DIAGRAM_SVG;

const vp = document.getElementById('viewport');
const renderer = new THREE.WebGLRenderer({{ antialias: true, preserveDrawingBuffer: true }});
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(vp.clientWidth, vp.clientHeight);
renderer.shadowMap.enabled = true;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.22;
vp.appendChild(renderer.domElement);

const labelRenderer = new CSS2DRenderer();
labelRenderer.setSize(vp.clientWidth, vp.clientHeight);
labelRenderer.domElement.style.position = 'absolute';
labelRenderer.domElement.style.top = '0px';
labelRenderer.domElement.style.left = '0px';
labelRenderer.domElement.style.pointerEvents = 'none';
labelRenderer.domElement.style.zIndex = '4';
vp.appendChild(labelRenderer.domElement);

const scene = new THREE.Scene();
const perspCam = new THREE.PerspectiveCamera(38, vp.clientWidth / vp.clientHeight, 0.02, 50);
let aspect = vp.clientWidth / vp.clientHeight;
const orthoCam = new THREE.OrthographicCamera(-1.05 * aspect, 1.05 * aspect, 1.05, -1.05, 0.02, 50);
let activeCam = perspCam;
let controls = new OrbitControls(activeCam, renderer.domElement);
controls.enableDamping = true;

scene.add(new THREE.HemisphereLight(0xf1f5f9, 0x1e293b, 0.95));
const keyLight = new THREE.DirectionalLight(0xffffff, 1.75);
keyLight.position.set(2.4, 3.6, 2.8);
scene.add(keyLight);
const rimLight = new THREE.DirectionalLight(0xfdba74, 0.95);
rimLight.position.set(-2.5, 2.2, -2.5);
scene.add(rimLight);
const backFill = new THREE.DirectionalLight(0xf1f5f9, 1.15);
backFill.position.set(0.0, 1.5, -3.0);
scene.add(backFill);
const frontFill = new THREE.DirectionalLight(0xffffff, 0.85);
frontFill.position.set(0.0, 1.3, 3.2);
scene.add(frontFill);
const interiorLight = new THREE.PointLight(0xffffff, 1.4, 3.5);
interiorLight.position.set(0.0, 0.9, 0.1);
scene.add(interiorLight);
scene.add(new THREE.GridHelper(3.0, 30, 0x374151, 0x1f2937));

const GROUP_LABELS = {{
  kiosk_ui: 'Outside Customer Face',
  input_elevator: 'Paper Lift & Anti-Jam Input',
  thermal_heater: 'Thermal Chamber & Safety',
  printer_core: 'Kyocera Printer Core',
  exit_diverter: 'Exit Rollers & Reject Diverter',
  rear_brains: 'Rear Compute & Motor Chips',
  power_cooling: 'Power, UPS & Cooling',
}};

let modelRoot = null;
let mixer = null;
let animActions = {{}};
let xrayMode = false;
let microDissectOn = false;
let showCallouts = true;
let showAirflow = false;
let currentSelectedId = null;
let currentActiveGroup = '';
let screenMeshMat = null;
let currentPin = '';
let flowStage = -1;
let timelineFrac = 0.0;
const basePositions = new Map();
const baseRotations = new Map();
const nodeMetaMap = new Map((MANIFEST.nodes || []).map(n => [n.node_id, n]));
const pulseGroup = new THREE.Group();
pulseGroup.visible = false;
scene.add(pulseGroup);
const airflowGroup = new THREE.Group();
airflowGroup.visible = false;
scene.add(airflowGroup);
const calloutsGroup = new THREE.Group();
scene.add(calloutsGroup);
const blueprintEdges = [];
const pulseTrackers = [];
const airflowTrackers = [];
const fanHubs = [];

const highlightRing = new THREE.Mesh(
  new THREE.TorusGeometry(0.09, 0.005, 12, 40),
  new THREE.MeshBasicMaterial({{ color: 0xf97316 }})
);
highlightRing.visible = false;
scene.add(highlightRing);

function b64ToBytes(b64) {{
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes.buffer;
}}

function makeRetailTexture(drawFn, w = 512, h = 512) {{
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  drawFn(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}}

function drawSmallScreen(pinStr, stageIdx) {{
  return makeRetailTexture((ctx, w, h) => {{
    ctx.fillStyle = '#090d16'; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#ea580c'; ctx.fillRect(0, 0, w, 46);
    ctx.fillStyle = '#ffffff'; ctx.font = 'bold 20px sans-serif';
    ctx.fillText('ORIZINE PRINT ATM', 18, 30);
    if (stageIdx < 0) {{
      ctx.fillStyle = '#fdba74'; ctx.font = 'bold 16px sans-serif';
      ctx.fillText('ENTER 6-DIGIT PIN ON KEYPAD', 18, 84);
      ctx.fillStyle = '#111827'; ctx.strokeStyle = '#f97316'; ctx.lineWidth = 3;
      ctx.fillRect(18, 102, w - 36, 58); ctx.strokeRect(18, 102, w - 36, 58);
      const masked = pinStr.split('').map(() => '●').join(' ');
      ctx.fillStyle = '#ffffff'; ctx.font = 'bold 28px monospace';
      ctx.fillText(masked || '_ _ _ _ _ _', 36, 141);
      ctx.fillStyle = '#9ca3af'; ctx.font = '14px sans-serif';
      ctx.fillText('Press GO after PIN to start A4 printing', 18, 198);
    }} else {{
      ctx.fillStyle = '#34d399'; ctx.font = 'bold 17px sans-serif';
      ctx.fillText('PIN VERIFIED · LIVE A4 PAPER FLOW', 18, 80);
      const steps = ['1. Lift A4 Sheet', '2. Pre-Heat (38°C)', '3. Kyocera Print', '4. Exit Check', '5. Pickup Ready!'];
      steps.forEach((lbl, idx) => {{
        const y = 100 + idx * 36;
        const done = idx <= stageIdx;
        ctx.fillStyle = done ? '#c2410c' : '#1f2937';
        ctx.fillRect(18, y, w - 36, 28);
        ctx.fillStyle = done ? '#ffffff' : '#9ca3af';
        ctx.font = 'bold 14px sans-serif';
        ctx.fillText((done ? '✓ ' : '• ') + lbl, 28, y + 19);
      }});
    }}
  }}, 440, 290);
}}

function refreshSmallScreenTexture() {{
  if (!screenMeshMat) return;
  const tex = drawSmallScreen(currentPin, flowStage);
  screenMeshMat.map = tex;
  screenMeshMat.emissiveMap = tex;
  screenMeshMat.emissive = new THREE.Color(0xffffff);
  screenMeshMat.emissiveIntensity = 0.85;
  screenMeshMat.needsUpdate = true;
}}

function texTopHeader() {{
  return makeRetailTexture((ctx, w, h) => {{
    ctx.fillStyle = '#f97316'; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#0f172a'; ctx.fillRect(16, 14, w - 32, h - 28);
    ctx.fillStyle = '#fb923c'; ctx.font = 'bold 46px sans-serif'; ctx.fillText('ORIZINE', 36, 72);
    ctx.fillStyle = '#ffffff'; ctx.font = 'bold 34px sans-serif'; ctx.fillText('PRINT ATM', 260, 70);
  }}, 512, 110);
}}

function texUpperFascia() {{
  return makeRetailTexture((ctx, w, h) => {{
    ctx.fillStyle = '#0f141c'; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#f97316'; ctx.fillRect(0, 0, w, 12);
    ctx.fillStyle = '#fb923c'; ctx.font = 'bold 26px sans-serif'; ctx.fillText('FAST · SECURE · 40 PPM A4', 82, 46);
    ctx.fillStyle = '#ffffff'; ctx.font = 'bold 19px sans-serif'; ctx.fillText('COLLECT YOUR PRINTS HERE', 124, 392);
    ctx.fillStyle = '#fb923c'; ctx.fillText('↓', 248, 418);
  }}, 512, 540);
}}

function texLowerDoor() {{
  return makeRetailTexture((ctx, w, h) => {{
    ctx.fillStyle = '#0f141c'; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#f97316'; ctx.fillRect(0, 0, w, 8);
    ctx.fillStyle = '#fb923c'; ctx.font = 'bold 22px sans-serif'; ctx.fillText('SCAN QR TO BEGIN', 142, 330);
    ctx.fillStyle = '#d1d5db'; ctx.font = '16px sans-serif'; ctx.fillText('or visit https://orizine.in/atm', 148, 358);
    [['01','Scan QR'],['02','Pay Online'],['03','Enter PIN']].forEach(([n, t], i) => {{
      const x = 34 + i * 154;
      ctx.fillStyle = '#1f2937'; ctx.fillRect(x, 386, 138, 86);
      ctx.strokeStyle = '#f97316'; ctx.lineWidth = 3; ctx.strokeRect(x, 386, 138, 86);
      ctx.fillStyle = '#fb923c'; ctx.font = 'bold 22px sans-serif'; ctx.fillText(n, x + 54, 418);
      ctx.fillStyle = '#ffffff'; ctx.font = 'bold 14px sans-serif'; ctx.fillText(t, x + 28, 450);
    }});
    ctx.fillStyle = '#f97316'; ctx.fillRect(146, 488, 220, 34);
    ctx.fillStyle = '#0f172a'; ctx.font = 'bold 17px sans-serif'; ctx.fillText('orizine.in/atm', 196, 511);
  }}, 512, 540);
}}

function texSideWrap() {{
  return makeRetailTexture((ctx, w, h) => {{
    ctx.fillStyle = '#0d1118'; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#f97316'; ctx.fillRect(0, 250, w, 62);
    ctx.fillStyle = '#0f172a'; ctx.font = 'bold 30px sans-serif'; ctx.fillText('ORIZINE PRINT ATM', 108, 292);
    ctx.fillStyle = '#ffffff'; ctx.font = 'bold 26px sans-serif'; ctx.fillText('Self-Service A4 Kiosk', 120, 100);
    ctx.fillStyle = '#fb923c'; ctx.font = '19px sans-serif'; ctx.fillText('40 PPM · Auto-Duplex · Thermal Dry', 86, 354);
  }}, 512, 640);
}}

function flyCameraTo(posMm, targetMm) {{
  const p = posMm.map(v => v / 1000);
  const t = targetMm.map(v => v / 1000);
  if (window.anime) {{
    const state = {{
      px: activeCam.position.x, py: activeCam.position.y, pz: activeCam.position.z,
      tx: controls.target.x, ty: controls.target.y, tz: controls.target.z,
    }};
    anime({{
      targets: state,
      px: p[0], py: p[1], pz: p[2], tx: t[0], ty: t[1], tz: t[2],
      duration: 580, easing: 'easeInOutCubic',
      update: () => {{
        activeCam.position.set(state.px, state.py, state.pz);
        controls.target.set(state.tx, state.ty, state.tz);
        controls.update();
      }},
    }});
  }} else {{
    activeCam.position.set(p[0], p[1], p[2]);
    controls.target.set(t[0], t[1], t[2]);
    controls.update();
  }}
}}

function setProjection(isOrtho) {{
  const pos = activeCam.position.clone();
  const tgt = controls.target.clone();
  activeCam = isOrtho ? orthoCam : perspCam;
  activeCam.position.copy(pos);
  controls.dispose();
  controls = new OrbitControls(activeCam, renderer.domElement);
  controls.enableDamping = true;
  controls.target.copy(tgt);
  controls.update();
  document.getElementById('projBtn').textContent = isOrtho ? 'Proj: Orthographic' : 'Proj: Perspective';
}}

function updateNodeTransforms() {{
  if (!modelRoot) return;
  const doorFrac = Math.min(1.0, timelineFrac / 0.25);
  const expFrac = Math.max(0.0, Math.min(1.0, (timelineFrac - 0.25) / 0.40));
  const disFrac = microDissectOn ? 1.0 : Math.max(0.0, Math.min(1.0, (timelineFrac - 0.60) / 0.35));

  const frontHinge = modelRoot.getObjectByName('Front_Door_Hinge');
  if (frontHinge) frontHinge.rotation.y = -doorFrac * 1.82;
  const rearHinge = modelRoot.getObjectByName('Rear_Door_Hinge');
  if (rearHinge) rearHinge.rotation.y = -doorFrac * 1.82;

  modelRoot.traverse(obj => {{
    const base = basePositions.get(obj.name);
    if (!base) return;
    const ev = obj.userData?.explode_vector_m || [0, 0, 0];
    const dv = obj.userData?.dissect_delta_m || [0, 0, 0];
    obj.position.set(
      base.x + ev[0] * expFrac + dv[0] * disFrac,
      base.y + ev[1] * expFrac + dv[1] * disFrac,
      base.z + ev[2] * expFrac + dv[2] * disFrac
    );
  }});
}}

function clearCallouts() {{
  while (calloutsGroup.children.length) calloutsGroup.remove(calloutsGroup.children[0]);
}}

function spawnGroupCallouts(activeGroup, primaryNodeId) {{
  clearCallouts();
  if (!showCallouts || !modelRoot || !activeGroup) return;
  const seen = new Set();
  modelRoot.traverse(obj => {{
    const m = nodeMetaMap.get(obj.name);
    if (!m || m.anatomy_group !== activeGroup || !m.callout_label) return;
    if (seen.has(obj.name)) return;
    seen.add(obj.name);
    const box = new THREE.Box3().setFromObject(obj);
    if (box.isEmpty()) return;
    const c = box.getCenter(new THREE.Vector3());
    const el = document.createElement('div');
    el.className = 'callout-tag';
    const isPrim = (obj.name === primaryNodeId || obj.parent?.name === primaryNodeId);
    el.innerHTML = `<div class="callout-dot"></div><div class="callout-line"></div><div class="callout-pill ${{isPrim ? 'primary' : ''}}">${{m.callout_label}}</div>`;
    const lbl = new CSS2DObject(el);
    lbl.position.set(c.x, c.y + 0.015, c.z);
    calloutsGroup.add(lbl);
  }});
}}

function setGhostContext(mode, activeGroup = '', primaryNodeId = null) {{
  // mode: 'solid' | 'left_cut' | 'right_cut' | 'rear_open' | 'xray' | 'anatomy'
  if (!modelRoot) return;
  const hideSet = new Set();
  if (mode === 'left_cut') {{ hideSet.add('Side_Panel_Left'); hideSet.add('Side_Vent_Left'); }}
  if (mode === 'right_cut') {{ hideSet.add('Side_Panel_Right'); hideSet.add('Side_Vent_Right'); }}
  if (mode === 'rear_open') {{ hideSet.add('Enclosure_Door_Rear'); }}
  const ghostShellSet = new Set(['Front_Upper_Fascia', 'Enclosure_Door_Front', 'Side_Panel_Left', 'Side_Panel_Right', 'Enclosure_Door_Rear', 'Top_Cap_Body6']);

  modelRoot.traverse(o => {{
    if (o.name.startsWith('Cable_') || o.name === 'Paper_Sheet_Active') return;
    if (hideSet.has(o.name)) {{ o.visible = false; return; }}
    const meta = nodeMetaMap.get(o.name);
    if (meta && (meta.tier === 'pf1100' || meta.tier === 'stock') && document.getElementById('tierSelect').value !== meta.tier) return;
    if (meta && meta.tier === 'custom_elevator' && document.getElementById('tierSelect').value !== 'custom_elevator') return;
    o.visible = true;

    if (o.isMesh && o.material) {{
      let isGhost = false;
      let ghostAlpha = 0.14;
      if (mode === 'xray') {{
        isGhost = ghostShellSet.has(o.name) || ghostShellSet.has(o.parent?.name);
      }} else if (mode === 'anatomy' && activeGroup) {{
        const grp = o.userData?.anatomy_group || o.parent?.userData?.anatomy_group || '';
        const inActiveGrp = (grp === activeGroup);
        // If inspecting Printer Core & Micro-Dissect is on, ghost outer printer shell to expose OPC drum & fuser!
        const isPrinterShell = (primaryNodeId === 'Printer_MA4000x_Body' && microDissectOn && o.name.startsWith('Printer_MA4000x_Body_mesh'));
        isGhost = (!inActiveGrp) || isPrinterShell;
        ghostAlpha = isPrinterShell ? 0.22 : 0.11;
      }}
      o.material.transparent = isGhost;
      o.material.opacity = isGhost ? ghostAlpha : 1.0;
      o.material.depthWrite = !isGhost;
      o.material.needsUpdate = true;
    }}
  }});

  blueprintEdges.forEach(edge => {{
    const p = edge.parent;
    edge.visible = Boolean(p && p.visible && p.material && p.material.transparent);
  }});
}}

function setWiringVisibility(showAll, onlyNodeId = null) {{
  document.getElementById('pathFilters').style.display = showAll ? 'flex' : 'none';
  if (!modelRoot) return;
  pulseGroup.visible = showAll || Boolean(onlyNodeId);
  modelRoot.traverse(o => {{
    if (!o.name.startsWith('Cable_')) return;
    if (showAll) o.visible = true;
    else if (onlyNodeId) {{
      const m = nodeMetaMap.get(o.name);
      o.visible = (m?.metadata?.source_node === onlyNodeId || m?.metadata?.target_node === onlyNodeId);
    }} else o.visible = false;
  }});
  pulseTrackers.forEach(pt => {{
    if (showAll) pt.mesh.visible = true;
    else if (onlyNodeId) pt.mesh.visible = (pt.src === onlyNodeId || pt.dst === onlyNodeId);
    else pt.mesh.visible = false;
  }});
}}

function resolveNodeMeta(obj) {{
  let cur = obj;
  while (cur) {{
    const clean = (cur.name || '').replace(/_mesh$/, '');
    const m = nodeMetaMap.get(cur.name) || nodeMetaMap.get(clean);
    if (m && m.plain_role) return m;
    cur = cur.parent;
  }}
  return null;
}}

function buildSignalPulses() {{
  (MANIFEST.connections || []).forEach(cp => {{
    if (!cp.waypoints_mm || cp.waypoints_mm.length < 2) return;
    const pts = cp.waypoints_mm.map(p => new THREE.Vector3(p[0] / 1000, p[1] / 1000, p[2] / 1000));
    const curve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.15);
    const dot = new THREE.Mesh(
      new THREE.SphereGeometry(Math.max(cp.radius_mm / 1000 * 1.9, 0.008), 10, 10),
      new THREE.MeshBasicMaterial({{ color: cp.color_hex }})
    );
    dot.userData.category = cp.category;
    pulseGroup.add(dot);
    pulseTrackers.push({{ mesh: dot, curve, offset: Math.random(), speed: cp.category === 'paper_path' ? 0.25 : 0.48, src: cp.source_node, dst: cp.target_node }});
  }});
}}

function buildAirflowOverlay() {{
  const paths = [
    {{ color: 0x38bdf8, pts: [[-0.36, 0.56, 0.08], [-0.26, 0.60, 0.08], [-0.24, 0.88, -0.05], [-0.12, 1.34, -0.44]], speed: 0.35 }},
    {{ color: 0x38bdf8, pts: [[0.36, 0.56, 0.08], [0.26, 0.60, 0.08], [0.24, 0.88, -0.05], [0.12, 1.34, -0.44]], speed: 0.35 }},
    {{ color: 0xf97316, pts: [[0.0, 0.10, -0.10], [0.0, 0.22, 0.06], [0.0, 0.39, 0.12], [0.0, 0.25, -0.08]], speed: 0.42 }},
  ];
  paths.forEach(p => {{
    const curve = new THREE.CatmullRomCurve3(p.pts.map(v => new THREE.Vector3(...v)), false);
    for (let k = 0; k < 3; k++) {{
      const s = new THREE.Mesh(new THREE.SphereGeometry(0.011, 10, 10), new THREE.MeshBasicMaterial({{ color: p.color }}));
      airflowGroup.add(s);
      airflowTrackers.push({{ mesh: s, curve, offset: k / 3, speed: p.speed }});
    }}
  }});
}}

const loader = new GLTFLoader();
loader.parse(b64ToBytes(GLB_B64), '', (gltf) => {{
  modelRoot = gltf.scene;
  const qrDataUri = (MANIFEST.embedded_textures || {{}}).Kiosk_QR_Plate;
  const tHead = texTopHeader(), tUpper = texUpperFascia(), tLower = texLowerDoor(), tSide = texSideWrap();

  modelRoot.traverse(obj => {{
    if (obj.isObject3D) basePositions.set(obj.name, obj.position.clone());
    if (obj.name.endsWith('_Hub')) fanHubs.push(obj);
    if (obj.name === 'Paper_Sheet_Active') obj.visible = false;
    if (obj.isMesh && obj.material) {{
      obj.material = obj.material.clone();
      obj.castShadow = true; obj.receiveShadow = true;
      // Add crisp technical blueprint EdgesGeometry to every solid mesh for Ghost Context readability
      const edgeGeo = new THREE.EdgesGeometry(obj.geometry, 28);
      const edgeLine = new THREE.LineSegments(edgeGeo, new THREE.LineBasicMaterial({{ color: 0xfb923c, transparent: true, opacity: 0.28 }}));
      edgeLine.visible = false;
      obj.add(edgeLine);
      blueprintEdges.push(edgeLine);

      if (obj.name.startsWith('Kiosk_Touchscreen_Display')) {{
        screenMeshMat = obj.material;
        refreshSmallScreenTexture();
      }} else if (obj.name.startsWith('Top_Cap_Body6')) {{
        obj.material.map = tHead;
      }} else if (obj.name.startsWith('Front_Upper_Fascia')) {{
        obj.material.map = tUpper;
      }} else if (obj.name.startsWith('Enclosure_Door_Front')) {{
        obj.material.map = tLower;
      }} else if (obj.name.startsWith('Side_Panel_')) {{
        obj.material.map = tSide;
      }} else if (qrDataUri && obj.name.startsWith('Kiosk_QR_Plate')) {{
        new THREE.TextureLoader().load(qrDataUri, (t) => {{ t.colorSpace = THREE.SRGBColorSpace; obj.material.map = t; obj.material.needsUpdate = true; }});
      }}
      obj.material.needsUpdate = true;
    }}
  }});
  scene.add(modelRoot);
  buildSignalPulses();
  buildAirflowOverlay();

  if (gltf.animations && gltf.animations.length) {{
    mixer = new THREE.AnimationMixer(modelRoot);
    const animBtns = document.getElementById('animBtns');
    gltf.animations.forEach(clip => {{
      const act = mixer.clipAction(clip);
      act.setLoop(THREE.LoopOnce);
      act.clampWhenFinished = true;
      animActions[clip.name] = act;
      const b = document.createElement('button');
      b.textContent = '▶ ' + clip.name.replaceAll('_Demo', '').replaceAll('_', ' ');
      b.onclick = () => playClip(clip.name);
      animBtns.appendChild(b);
    }});
  }}
  applyTier('custom_elevator');
  setWiringVisibility(false, null);
  setCameraPreset('isometric_hero');
}});

function playClip(clipName) {{
  if (!animActions[clipName]) return;
  highlightRing.visible = false;
  clearCallouts();
  if (clipName.includes('Print') || clipName.includes('Reject')) {{
    setGhostContext('left_cut');
    setCameraPreset('left_thermal_cutaway');
    if (modelRoot) {{
      const sh = modelRoot.getObjectByName('Paper_Sheet_Active');
      if (sh) sh.visible = true;
    }}
  }}
  Object.values(animActions).forEach(a => a.stop());
  animActions[clipName].reset().play();
}}

function triggerPinA4Flow() {{
  document.getElementById('pinStatus').textContent = 'VERIFIED!';
  document.getElementById('pinStatus').style.color = '#34d399';
  flowStage = 0;
  refreshSmallScreenTexture();
  [1, 2, 3, 4].forEach((st, idx) => {{
    setTimeout(() => {{ flowStage = st; refreshSmallScreenTexture(); }}, (idx + 1) * 750);
  }});
  setGhostContext('solid');
  flyCameraTo([360, 1220, 1320], [-20, 1140, 440]);
  setTimeout(() => playClip('Print_Cycle_Demo'), 950);
}}

document.querySelectorAll('#keypadUi .kp-btn').forEach(btn => {{
  btn.onclick = () => {{
    const k = btn.dataset.k;
    if (k === 'CLR') {{ currentPin = ''; flowStage = -1; document.getElementById('pinStatus').textContent = 'READY'; document.getElementById('pinStatus').style.color = '#9ca3af'; }}
    else if (k === 'GO') {{ if (currentPin.length >= 4) triggerPinA4Flow(); else document.getElementById('pinStatus').textContent = '4+ DIGITS'; }}
    else if (currentPin.length < 6) {{ currentPin += k; flowStage = -1; }}
    document.getElementById('pinDisplay').textContent = 'PIN: ' + (currentPin ? currentPin.split('').join(' ') : '_ _ _ _ _ _');
    refreshSmallScreenTexture();
  }};
}});
document.getElementById('demoPinBtn').onclick = () => {{
  currentPin = '482910';
  document.getElementById('pinDisplay').textContent = 'PIN: 4 8 2 9 1 0';
  triggerPinA4Flow();
}};

function updateBreadcrumb(groupId, partLabel) {{
  const gw = document.getElementById('crumbGroupWrap');
  const pw = document.getElementById('crumbPartWrap');
  if (!groupId) {{ gw.style.display = 'none'; pw.style.display = 'none'; return; }}
  gw.style.display = 'inline';
  document.getElementById('crumbGroup').textContent = GROUP_LABELS[groupId] || groupId;
  if (partLabel) {{ pw.style.display = 'inline'; document.getElementById('crumbPart').textContent = partLabel; }}
  else {{ pw.style.display = 'none'; }}
}}

function setCameraPreset(id) {{
  const camSpec = (MANIFEST.cameras || []).find(c => c.id === id) || MANIFEST.cameras[0];
  if (!camSpec) return;
  currentSelectedId = null;
  currentActiveGroup = '';
  updateBreadcrumb('', '');
  clearCallouts();
  highlightRing.visible = false;
  setProjection(Boolean(camSpec.orthographic));
  if (id === 'wiring_view') {{
    setGhostContext('xray');
    setWiringVisibility(true, null);
    document.getElementById('xrayBtn').textContent = 'Shell: X-Ray';
  }} else if (id === 'left_thermal_cutaway') {{
    setGhostContext('left_cut');
    setWiringVisibility(false, null);
  }} else if (id === 'right_airflow') {{
    setGhostContext('right_cut');
    setWiringVisibility(false, null);
  }} else if (id === 'rear_backplane') {{
    setGhostContext('rear_open');
    setWiringVisibility(false, null);
  }} else {{
    setGhostContext(xrayMode ? 'xray' : 'solid');
    setWiringVisibility(false, null);
  }}
  flyCameraTo(camSpec.position_mm, camSpec.target_mm);
}}

function applyTier(tier) {{
  if (!modelRoot) return;
  modelRoot.traverse(obj => {{
    if (obj.name.startsWith('Cable_') || obj.name === 'Paper_Sheet_Active') return;
    const meta = nodeMetaMap.get(obj.name);
    if (!meta) return;
    if (meta.tier === 'all' || meta.tier === 'motorized_diverter') obj.visible = true;
    else obj.visible = (meta.tier === tier);
  }});
}}

function inspectNode(nodeId, dissectFlag = null) {{
  const m = nodeMetaMap.get(nodeId);
  if (!m) return;
  currentSelectedId = nodeId;
  currentActiveGroup = m.anatomy_group || '';
  if (dissectFlag !== null) {{
    microDissectOn = dissectFlag;
    document.getElementById('dissectToggleBtn').classList.toggle('active', microDissectOn);
    document.getElementById('dissectToggleBtn').textContent = microDissectOn ? '🔬 Micro-Dissect: On' : '🔬 Micro-Dissect: Off';
  }}
  document.getElementById('btnCtxGroup').classList.toggle('active', !microDissectOn);
  document.getElementById('btnCtxMicro').classList.toggle('active', microDissectOn);
  updateBreadcrumb(currentActiveGroup, m.label);

  document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === 'inspect'));
  document.querySelectorAll('.tab-pane').forEach(p => p.style.display = 'none');
  document.getElementById('tab-inspect').style.display = 'flex';
  document.querySelectorAll('button.part-btn').forEach(b => b.classList.toggle('active', b.dataset.node === nodeId));

  if (modelRoot) {{ const sh = modelRoot.getObjectByName('Paper_Sheet_Active'); if (sh) sh.visible = false; }}
  updateNodeTransforms();
  // ALWAYS render in overall ghosted ATM context (NEVER black void!)
  setGhostContext('anatomy', currentActiveGroup, nodeId);
  setWiringVisibility(false, nodeId);

  const targetObj = modelRoot ? modelRoot.getObjectByName(nodeId) : null;
  let cx = 0, cy = 700, cz = 0, radiusMm = 260;
  if (targetObj) {{
    const box = new THREE.Box3().setFromObject(targetObj);
    const c = box.getCenter(new THREE.Vector3());
    const s = box.getSize(new THREE.Vector3());
    cx = c.x * 1000; cy = c.y * 1000; cz = c.z * 1000;
    radiusMm = Math.max(s.x, s.y, s.z, 0.14) * 1000;
  }}

  setProjection(false);
  highlightRing.position.set(cx / 1000, cy / 1000, cz / 1000);
  highlightRing.visible = true;
  spawnGroupCallouts(currentActiveGroup, nodeId);

  // Frame smoothly to show the part + coupled neighbors inside the ghosted ATM!
  const dist = Math.max(radiusMm * 2.5, 420);
  const dirZ = (cz < -120) ? -1 : 1;
  const dirX = (currentActiveGroup === 'input_elevator' || currentActiveGroup === 'thermal_heater' || currentActiveGroup === 'printer_core') ? -0.9 : 0.55;
  flyCameraTo([cx + dist * dirX, cy + dist * 0.35, cz + dirZ * dist * 0.85], [cx, cy, cz]);

  const conns = (m.plain_connections && m.plain_connections.length)
    ? m.plain_connections.map(c => `<div class="conn-pill">${{c}}</div>`).join('')
    : '<span style="color:#9ca3af">Mounted mechanically inside its subsystem group.</span>';

  document.getElementById('plainGuide').innerHTML = `
    <div class="plain-box"><strong style="color:#fb923c">${{m.label}}</strong><br/>${{m.plain_role || m.subsystem}}</div>
    <div class="plain-box" style="border-left-color:#38bdf8"><strong>Where is it inside the ATM?</strong><br/>${{m.location_text || 'Inside ATM enclosure'}}</div>
    ${{m.why_it_matters ? `<div class="plain-box" style="border-left-color:#34d399"><strong>Why it matters:</strong><br/>${{m.why_it_matters}}</div>` : ''}}`;
  document.getElementById('partWires').innerHTML = conns;

  const aabb = m.world_aabb_mm;
  const sizeStr = aabb ? `${{Math.round(aabb.max[0]-aabb.min[0])}} × ${{Math.round(aabb.max[1]-aabb.min[1])}} × ${{Math.round(aabb.max[2]-aabb.min[2])}} mm` : '—';
  document.getElementById('partCoords').innerHTML = `
    <div class="kv"><span>Part ID</span><strong>${{m.node_id}}</strong></div>
    <div class="kv"><span>Subsystem Group</span><b>${{GROUP_LABELS[currentActiveGroup] || currentActiveGroup || '—'}}</b></div>
    <div class="kv"><span>Position (X, Y, Z)</span><b>${{Math.round(cx)}}, ${{Math.round(cy)}}, ${{Math.round(cz)}} mm</b></div>
    <div class="kv"><span>Physical Size</span><b>${{sizeStr}}</b></div>
    <div class="kv"><span>BOM Ref</span><b>${{m.bom_ref || '—'}}</b></div>`;
}}

document.getElementById('btnCtxGroup').onclick = () => {{ if (currentSelectedId) inspectNode(currentSelectedId, false); }};
document.getElementById('btnCtxMicro').onclick = () => {{ if (currentSelectedId) inspectNode(currentSelectedId, true); }};
document.getElementById('dissectToggleBtn').onclick = () => {{
  microDissectOn = !microDissectOn;
  document.getElementById('dissectToggleBtn').classList.toggle('active', microDissectOn);
  document.getElementById('dissectToggleBtn').textContent = microDissectOn ? '🔬 Micro-Dissect: On' : '🔬 Micro-Dissect: Off';
  if (currentSelectedId) inspectNode(currentSelectedId, microDissectOn);
  else updateNodeTransforms();
}};
document.getElementById('labelsToggleBtn').onclick = () => {{
  showCallouts = !showCallouts;
  document.getElementById('labelsToggleBtn').classList.toggle('active', showCallouts);
  document.getElementById('labelsToggleBtn').textContent = showCallouts ? '3D Callouts: On' : '3D Callouts: Off';
  if (showCallouts && currentActiveGroup) spawnGroupCallouts(currentActiveGroup, currentSelectedId);
  else clearCallouts();
}};
document.getElementById('crumbRoot').onclick = () => document.getElementById('resetAllBtn').click();

const partsContainer = document.getElementById('partsButtons');
['Outside Kiosk', 'Printing & Paper', 'Heat & Safety', 'Brains & Chips', 'Power & Cooling'].forEach(grp => {{
  const items = (MANIFEST.nodes || []).filter(n => n.plain_role && n.subsystem === grp);
  if (!items.length) return;
  const h = document.createElement('div');
  h.className = 'grp-title';
  h.textContent = grp;
  partsContainer.appendChild(h);
  items.forEach(n => {{
    const b = document.createElement('button');
    b.className = 'part-btn';
    b.dataset.node = n.node_id;
    b.innerHTML = `<span>${{n.label}}</span><span style="color:#fb923c;font-size:10px">Locate →</span>`;
    b.onclick = () => inspectNode(n.node_id, false);
    partsContainer.appendChild(b);
  }});
}});

const camBtns = document.getElementById('camBtns');
(MANIFEST.cameras || []).forEach(c => {{
  const b = document.createElement('button');
  b.textContent = c.label;
  b.onclick = () => {{
    [...camBtns.children].forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    setCameraPreset(c.id);
  }};
  camBtns.appendChild(b);
}});

document.getElementById('projBtn').onclick = () => setProjection(activeCam === perspCam);
document.getElementById('xrayBtn').onclick = (e) => {{
  xrayMode = !xrayMode;
  e.target.textContent = xrayMode ? 'Shell: X-Ray' : 'Shell: Solid';
  setGhostContext(xrayMode ? 'xray' : 'solid');
}};
document.getElementById('airflowBtn').onclick = (e) => {{
  showAirflow = !showAirflow;
  airflowGroup.visible = showAirflow;
  e.target.classList.toggle('active', showAirflow);
  if (showAirflow) setGhostContext('left_cut');
}};
document.getElementById('resetAllBtn').onclick = () => {{
  highlightRing.visible = false;
  clearCallouts();
  xrayMode = false; microDissectOn = false; showAirflow = false;
  airflowGroup.visible = false;
  document.getElementById('airflowBtn').classList.remove('active');
  document.getElementById('dissectToggleBtn').classList.remove('active');
  document.getElementById('dissectToggleBtn').textContent = '🔬 Micro-Dissect: Off';
  flowStage = -1; currentPin = '';
  document.getElementById('pinDisplay').textContent = 'PIN: _ _ _ _ _ _';
  document.getElementById('pinStatus').textContent = 'READY';
  refreshSmallScreenTexture();
  document.getElementById('xrayBtn').textContent = 'Shell: Solid';
  const s = document.getElementById('expSlider'); s.value = '0'; s.dispatchEvent(new Event('input'));
  if (modelRoot) {{ const sh = modelRoot.getObjectByName('Paper_Sheet_Active'); if (sh) sh.visible = false; }}
  setCameraPreset('isometric_hero');
}};

document.getElementById('autoDissectBtn').onclick = () => {{
  const s = document.getElementById('expSlider');
  const target = Number(s.value) > 20 ? 0 : 100;
  if (window.anime) {{
    const obj = {{ v: Number(s.value) }};
    anime({{ targets: obj, v: target, duration: 1600, easing: 'easeInOutQuad', update: () => {{ s.value = Math.round(obj.v); s.dispatchEvent(new Event('input')); }} }});
  }} else {{ s.value = target; s.dispatchEvent(new Event('input')); }}
}};
document.getElementById('tierSelect').onchange = e => applyTier(e.target.value);
document.getElementById('expSlider').oninput = e => {{
  const pct = Number(e.target.value);
  timelineFrac = pct / 100;
  document.getElementById('expVal').textContent = pct + '%';
  updateNodeTransforms();
  if (pct >= 80) {{ setGhostContext('xray'); setWiringVisibility(true, null); }}
  else if (!currentActiveGroup) {{ setGhostContext(xrayMode ? 'xray' : 'solid'); setWiringVisibility(false, null); }}
}};

document.querySelectorAll('#pathFilters .chip').forEach(ch => {{
  ch.onclick = () => {{
    document.querySelectorAll('#pathFilters .chip').forEach(c => c.classList.remove('active'));
    ch.classList.add('active');
    const cat = ch.dataset.cat;
    pulseTrackers.forEach(pt => {{ pt.mesh.visible = (cat === 'all' || pt.mesh.userData.category === cat); }});
    if (modelRoot) modelRoot.traverse(o => {{
      if (o.name.startsWith('Cable_')) o.visible = (cat === 'all' || o.userData?.category === cat);
    }});
  }};
}});

document.querySelectorAll('.tab-btn').forEach(btn => {{
  btn.onclick = () => {{
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    document.querySelectorAll('.tab-pane').forEach(p => p.style.display = 'none');
    document.getElementById('tab-' + btn.dataset.tab).style.display = 'flex';
  }};
}});

const buildList = document.getElementById('buildStepsList');
function isolateNodes(allowedSet) {{
  if (!modelRoot) return;
  modelRoot.traverse(o => {{
    if (o.name.startsWith('Cable_') || o.name === 'Paper_Sheet_Active') return;
    const m = nodeMetaMap.get(o.name);
    if (!m) return;
    if (!allowedSet) {{ applyTier(document.getElementById('tierSelect').value); return; }}
    o.visible = allowedSet.has(o.name) || o.name.startsWith('Base_') || o.name.startsWith('Frame_Pillar_');
  }});
}}
(MANIFEST.build_steps || []).forEach(st => {{
  const d = document.createElement('div');
  d.className = 'step-card';
  d.innerHTML = `<strong style="font-size:11px;color:#fb923c">${{st.title}}</strong><div style="font-size:10px;color:#d1d5db;margin-top:2px">${{st.instructions}}</div>`;
  d.onclick = () => {{
    document.querySelectorAll('.step-card').forEach(x => x.classList.remove('active'));
    d.classList.add('active');
    isolateNodes(new Set(st.highlight_nodes));
    setCameraPreset(st.zone_id === 'zone_compute' ? 'rear_backplane' : 'left_thermal_cutaway');
  }};
  buildList.appendChild(d);
}});
document.getElementById('resetStepBtn').onclick = () => {{
  document.querySelectorAll('.step-card').forEach(x => x.classList.remove('active'));
  isolateNodes(null);
  setCameraPreset('isometric_hero');
}};

const benchScenarios = [
  {{ label: '1. PIN -> A4 Flow', clip: 'Print_Cycle_Demo', json: {{ type: 'START_JOB', duplex: true, sheet_count: 5 }} }},
  {{ label: '2. Skew Reject', clip: 'Reject_Skew_Demo', json: {{ type: 'REJECT_SHEET', reason: 'skew', autoReprintCount: 1 }} }},
  {{ label: '3. Paper Refill', clip: 'Pull_Cassette_35cm', json: {{ type: 'DOOR_OPEN', cassettePullMm: 380 }} }},
  {{ label: '4. ESTOP Cutoff', clip: null, json: {{ type: 'ESTOP', estopActive: true, rail24V: 'CUT' }} }},
];
const benchBtns = document.getElementById('benchBtns');
benchScenarios.forEach(sc => {{
  const b = document.createElement('button');
  b.textContent = sc.label;
  b.onclick = () => {{
    document.getElementById('jsonLog').textContent = JSON.stringify(sc.json, null, 2);
    if (sc.clip) playClip(sc.clip);
  }};
  benchBtns.appendChild(b);
}});
document.getElementById('jsonLog').textContent = JSON.stringify(benchScenarios[0].json, null, 2);

document.getElementById('diagOpenBtn').onclick = () => document.getElementById('diagramModal').classList.add('open');
document.getElementById('diagCloseBtn').onclick = () => document.getElementById('diagramModal').classList.remove('open');
document.querySelectorAll('#diagramBody .diag-node').forEach(el => {{
  el.addEventListener('click', () => {{
    document.getElementById('diagramModal').classList.remove('open');
    inspectNode(el.getAttribute('data-node'), false);
  }});
}});

const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
renderer.domElement.addEventListener('click', (ev) => {{
  if (!modelRoot) return;
  const r = renderer.domElement.getBoundingClientRect();
  pointer.x = ((ev.clientX - r.left) / r.width) * 2 - 1;
  pointer.y = -((ev.clientY - r.top) / r.height) * 2 + 1;
  raycaster.setFromCamera(pointer, activeCam);
  const hits = raycaster.intersectObjects(modelRoot.children, true).filter(h => h.object.visible && (!h.object.material || !h.object.material.transparent));
  if (hits.length) {{
    const m = resolveNodeMeta(hits[0].object);
    if (m) inspectNode(m.node_id, false);
  }}
}});

window.__atmViewer = {{ setCameraPreset, applyTier, setProjection, inspectNode, playClip, setWiringVisibility }};
window.addEventListener('resize', () => {{
  aspect = vp.clientWidth / vp.clientHeight;
  perspCam.aspect = aspect; perspCam.updateProjectionMatrix();
  orthoCam.left = -1.05 * aspect; orthoCam.right = 1.05 * aspect; orthoCam.updateProjectionMatrix();
  renderer.setSize(vp.clientWidth, vp.clientHeight);
  labelRenderer.setSize(vp.clientWidth, vp.clientHeight);
}});

const clock = new THREE.Clock();
(function animate() {{
  requestAnimationFrame(animate);
  const dt = clock.getDelta();
  const t = clock.elapsedTime;
  if (mixer) mixer.update(dt);
  fanHubs.forEach(hub => {{ hub.rotation.z -= dt * 8.5; }});
  if (highlightRing.visible) {{
    const s = 1.0 + Math.sin(t * 5.0) * 0.12;
    highlightRing.scale.set(s, s, s);
    highlightRing.lookAt(activeCam.position);
  }}
  pulseTrackers.forEach(pt => {{
    if (!pt.mesh.visible) return;
    pt.offset = (pt.offset + dt * pt.speed) % 1.0;
    pt.curve.getPointAt(pt.offset, pt.mesh.position);
  }});
  if (airflowGroup.visible) {{
    airflowTrackers.forEach(at => {{
      at.offset = (at.offset + dt * at.speed) % 1.0;
      at.curve.getPointAt(at.offset, at.mesh.position);
    }});
  }}
  controls.update();
  renderer.render(scene, activeCam);
  labelRenderer.render(scene, activeCam);
}})();
</script>
</body>
</html>"""
