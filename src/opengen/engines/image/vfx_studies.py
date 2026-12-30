"""
Phase 51: Runnable Procedural VFX & 3D Shader Studies (`vfx_studies.py`).

Covers all 13 creative 3D/VFX studies as compact, reusable presets:
- blockout, procedural_noise, golden_hour, particle_dust, detailed_building,
  projectile_physics, raymarched_fire, voronoi_fracture, procedural_grass,
  photoscanned_assets, skeletal_animation, inverse_kinematics, stylized_person.

Runs real GLSL compilation/execution via `moderngl` when available, with safe
NumPy analytical fallbacks for CPU-only / headless CI environments.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

import numpy as np


VFX_STUDY_CATALOG: Dict[str, Dict[str, str]] = {
    "blockout": {"backend": "blender_eevee", "role": "clay layout, scale & camera path first (Reel #2)"},
    "procedural_noise": {"backend": "moderngl+numpy", "role": "fBm/value noise for relief, drift & grain"},
    "golden_hour": {"backend": "blender_nishita", "role": "low warm sun + cool ambient fill (Reel #4)"},
    "particle_dust": {"backend": "blender_geonodes", "role": "drifting bokeh motes around hero planes"},
    "detailed_building": {"backend": "osm_context", "role": "real-height Overpass 3D massing (Reel #5)"},
    "projectile_physics": {"backend": "analytical_python", "role": "ballistic ease-drop arcs p0+v0*t+0.5*g*t^2"},
    "raymarched_fire": {"backend": "moderngl_glsl", "role": "SDF/fBm volumetric flame shader (no bake)"},
    "voronoi_fracture": {"backend": "blender_bpy", "role": "cellular shard fracture transition helper"},
    "procedural_grass": {"backend": "blender_geonodes", "role": "wind-swayed grass (<20k instances, 4GB safe)"},
    "photoscanned_assets": {"backend": "glb_loader", "role": "CC0 .glb prop import with PathGuard"},
    "skeletal_animation": {"backend": "blender_armature", "role": "rigged BVH/keyframe motion"},
    "inverse_kinematics": {"backend": "blender_ik", "role": "foot/hand IK target constraint"},
    "stylized_person": {"backend": "sprite_loop", "role": "clean angular walk-cycle silhouette (Reel #6)"},
}

RAYMARCHED_FIRE_FRAG = """#version 330
in vec2 v_uv;
uniform float u_time;
out vec4 fragColor;

float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}
float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(
        mix(hash(i + vec2(0.0, 0.0)), hash(i + vec2(1.0, 0.0)), u.x),
        mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
        u.y
    );
}
float fbm(vec2 p) {
    float v = 0.0, a = 0.5;
    for (int i = 0; i < 4; i++) {
        v += a * noise(p);
        p *= 2.05;
        a *= 0.5;
    }
    return v;
}
void main() {
    vec2 uv = v_uv * 2.0 - 1.0;
    float sway = (fbm(vec2(uv.x * 2.4, uv.y * 2.0 - u_time * 1.8)) - 0.5) * 0.65;
    float d = length(vec2(uv.x + sway * (uv.y * 0.5 + 0.5), (uv.y + 0.45) * 0.72));
    float flame = smoothstep(0.75, 0.05, d);
    vec3 col = mix(vec3(0.04, 0.05, 0.09), vec3(1.0, 0.36, 0.05), flame);
    col = mix(col, vec3(1.0, 0.92, 0.55), pow(flame, 3.0));
    fragColor = vec4(col, 1.0);
}
"""

FULLSCREEN_VERT = """#version 330
in vec2 in_pos;
out vec2 v_uv;
void main() {
    v_uv = in_pos * 0.5 + 0.5;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""


def projectile_arc(
    p0: Tuple[float, float, float],
    v0: Tuple[float, float, float],
    t: float,
    gravity: float = -9.81,
) -> Tuple[float, float, float]:
    """Analytical ballistic position p(t) = p0 + v0*t + 0.5*g*t^2."""
    return (
        p0[0] + v0[0] * t,
        p0[1] + v0[1] * t,
        p0[2] + v0[2] * t + 0.5 * gravity * t * t,
    )


def fbm_noise_2d(width: int, height: int, seed: int = 42, octaves: int = 4) -> np.ndarray:
    """Deterministic multi-octave value noise field in [0, 1]."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((height, width), dtype=np.float32)
    amp = 0.5
    total = 0.0
    for o in range(octaves):
        scale = max(2, 2 ** (o + 2))
        gw, gh = min(width, scale), min(height, scale)
        grid = rng.random((gh, gw), dtype=np.float32)
        ys = np.linspace(0, gh - 1, height)
        xs = np.linspace(0, gw - 1, width)
        yi = np.clip(ys.astype(int), 0, gh - 1)
        xi = np.clip(xs.astype(int), 0, gw - 1)
        acc += amp * grid[np.ix_(yi, xi)]
        total += amp
        amp *= 0.5
    return acc / max(1e-6, total)


def generate_dust_particles(
    count: int = 120,
    bounds: Tuple[float, float, float] = (8.0, 12.0, 8.0),
    seed: int = 7,
) -> List[Dict[str, float]]:
    """Deterministic drifting bokeh/dust particle table for Blender/Three.js."""
    rng = np.random.default_rng(seed)
    bx, by, bz = bounds
    out: List[Dict[str, float]] = []
    for _ in range(count):
        out.append({
            "x": round(float(rng.uniform(-bx / 2, bx / 2)), 4),
            "y": round(float(rng.uniform(-by / 2, by / 2)), 4),
            "z": round(float(rng.uniform(0.2, bz)), 4),
            "radius": round(float(rng.uniform(0.015, 0.055)), 4),
            "drift_speed": round(float(rng.uniform(0.08, 0.35)), 4),
            "phase": round(float(rng.uniform(0.0, math.tau)), 4),
        })
    return out


def golden_hour_nishita_bpy(sun_elevation_deg: float = 9.0, sun_rotation_deg: float = 125.0) -> str:
    """Returns Blender 5.x bpy snippet configuring a warm golden-hour Nishita sky."""
    return (
        "world = bpy.context.scene.world\n"
        "world.use_nodes = True\n"
        "nt = world.node_tree\n"
        "nt.nodes.clear()\n"
        "sky = nt.nodes.new('ShaderNodeTexSky')\n"
        "sky.sky_type = 'NISHITA'\n"
        f"sky.sun_elevation = {math.radians(sun_elevation_deg):.5f}\n"
        f"sky.sun_rotation = {math.radians(sun_rotation_deg):.5f}\n"
        "sky.air_density = 1.4\n"
        "sky.dust_density = 2.2\n"
        "bg = nt.nodes.new('ShaderNodeBackground')\n"
        "bg.inputs['Strength'].default_value = 0.25\n"
        "out = nt.nodes.new('ShaderNodeOutputWorld')\n"
        "nt.links.new(sky.outputs['Color'], bg.inputs['Color'])\n"
        "nt.links.new(bg.outputs['Background'], out.inputs['Surface'])\n"
    )


def render_raymarched_fire_frame(
    width: int = 256,
    height: int = 256,
    time_sec: float = 0.5,
) -> Dict[str, Any]:
    """Compiles & executes RAYMARCHED_FIRE_FRAG via moderngl (CPU fallback if headless)."""
    try:
        import moderngl  # type: ignore

        ctx = moderngl.create_standalone_context()
        prog = ctx.program(vertex_shader=FULLSCREEN_VERT, fragment_shader=RAYMARCHED_FIRE_FRAG)
        prog["u_time"].value = float(time_sec)
        verts = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4")
        vbo = ctx.buffer(verts.tobytes())
        vao = ctx.simple_vertex_array(prog, vbo, "in_pos")
        fbo = ctx.simple_framebuffer((width, height))
        fbo.use()
        fbo.clear(0.0, 0.0, 0.0, 1.0)
        vao.render(moderngl.TRIANGLE_STRIP)
        raw = np.frombuffer(fbo.read(components=3), dtype=np.uint8).reshape((height, width, 3))
        raw = np.flipud(raw)
        ctx.release()
        return {"backend": "moderngl_glsl", "frame": raw}
    except Exception as exc:
        n = fbm_noise_2d(width, height, seed=int(time_sec * 100) + 1)
        yy = np.linspace(1.0, -1.0, height, dtype=np.float32)[:, None]
        xx = np.linspace(-1.0, 1.0, width, dtype=np.float32)[None, :]
        flame = np.clip(1.0 - np.hypot(xx + (n - 0.5) * 0.4, (yy + 0.45) * 0.72), 0.0, 1.0)
        rgb = np.stack([flame * 255, (flame ** 1.6) * 200, (flame ** 3.2) * 140], axis=-1).astype(np.uint8)
        return {"backend": "numpy_fallback", "reason": str(exc)[:120], "frame": rgb}
