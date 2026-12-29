"""
Pure-NumPy Hard-Surface CAD Mesh Kernel & Structural Hardness Validator.
Generates watertight beveled solids, solidified enclosure shells, and
angle-split sharp normals (>35 deg) with area-weighted vertex normals for glTF 2.0.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple
import numpy as np

from opengen.engines.model3d.specs import (
    MM,
    GeometryPartSpec,
    HardnessSpec,
    SceneAssemblySpec,
    SceneNodeSpec,
)


def euler_xyz_to_quat(rx_deg: float, ry_deg: float, rz_deg: float) -> Tuple[float, float, float, float]:
    """Converts XYZ Euler angles in degrees to (x, y, z, w) quaternion."""
    rx, ry, rz = math.radians(rx_deg) * 0.5, math.radians(ry_deg) * 0.5, math.radians(rz_deg) * 0.5
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    return (
        sx * cy * cz + cx * sy * sz,
        cx * sy * cz - sx * cy * sz,
        cx * cy * sz + sx * sy * cz,
        cx * cy * cz - sx * sy * sz,
    )


def _quat_to_rot_matrix(q: Tuple[float, float, float, float]) -> np.ndarray:
    x, y, z, w = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ], dtype=np.float32)


def _triangulate_quads(quads: List[Tuple[int, int, int, int]]) -> np.ndarray:
    tris: List[Tuple[int, int, int]] = []
    for a, b, c, d in quads:
        tris.append((a, b, c))
        tris.append((a, c, d))
    return np.array(tris, dtype=np.uint32)


def _box_raw(sx: float, sy: float, sz: float, center: Tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Tuple[np.ndarray, np.ndarray]:
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    cx, cy, cz = center
    verts = np.array([
        [cx - hx, cy - hy, cz + hz], [cx + hx, cy - hy, cz + hz],
        [cx + hx, cy + hy, cz + hz], [cx - hx, cy + hy, cz + hz],
        [cx - hx, cy - hy, cz - hz], [cx + hx, cy - hy, cz - hz],
        [cx + hx, cy + hy, cz - hz], [cx - hx, cy + hy, cz - hz],
    ], dtype=np.float32)
    quads = [
        (0, 1, 2, 3),  # +Z front
        (5, 4, 7, 6),  # -Z back
        (4, 0, 3, 7),  # -X left
        (1, 5, 6, 2),  # +X right
        (3, 2, 6, 7),  # +Y top
        (4, 5, 1, 0),  # -Y bottom
    ]
    return verts, _triangulate_quads(quads)


def build_beveled_box(sx: float, sy: float, sz: float, bevel: float = 0.0) -> Tuple[np.ndarray, np.ndarray]:
    """Builds a watertight box; adds real 45-degree edge/corner chamfers when bevel > 0."""
    b = min(bevel, sx * 0.22, sy * 0.22, sz * 0.22)
    if b <= 1e-6:
        return _box_raw(sx, sy, sz)

    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    ix, iy, iz = hx - b, hy - b, hz - b
    # 24 chamfer vertices (4 corners per 6 inset faces) for crisp hard-surface specular edges
    verts = np.array([
        # +Z face (0..3)
        [-ix, -iy, hz], [ix, -iy, hz], [ix, iy, hz], [-ix, iy, hz],
        # -Z face (4..7)
        [ix, -iy, -hz], [-ix, -iy, -hz], [-ix, iy, -hz], [ix, iy, -hz],
        # +X face (8..11)
        [hx, -iy, iz], [hx, -iy, -iz], [hx, iy, -iz], [hx, iy, iz],
        # -X face (12..15)
        [-hx, -iy, -iz], [-hx, -iy, iz], [-hx, iy, iz], [-hx, iy, -iz],
        # +Y face (16..19)
        [-ix, hy, iz], [ix, hy, iz], [ix, hy, -iz], [-ix, hy, -iz],
        # -Y face (20..23)
        [-ix, -hy, -iz], [ix, -hy, -iz], [ix, -hy, iz], [-ix, -hy, iz],
    ], dtype=np.float32)

    quads = [
        # 6 main faces
        (0, 1, 2, 3), (4, 5, 6, 7), (8, 9, 10, 11),
        (12, 13, 14, 15), (16, 17, 18, 19), (20, 21, 22, 23),
        # 12 edge chamfers
        (3, 2, 17, 16), (2, 1, 8, 11), (1, 0, 23, 22), (0, 3, 14, 13),
        (7, 6, 19, 18), (6, 5, 12, 15), (5, 4, 21, 20), (4, 7, 10, 9),
        (11, 10, 18, 17), (8, 9, 21, 22), (14, 15, 19, 16), (13, 12, 20, 23),
    ]
    tris = list(_triangulate_quads(quads))
    # 8 corner chamfer triangles
    tris.extend([
        (2, 11, 17), (3, 16, 14), (1, 22, 8), (0, 13, 23),
        (7, 18, 10), (6, 15, 19), (4, 9, 21), (5, 20, 12),
    ])
    return verts, np.array(tris, dtype=np.uint32)


def build_solid_shell(
    sx: float,
    sy: float,
    sz: float,
    wall: float,
    open_faces: Tuple[str, ...] = (),
) -> Tuple[np.ndarray, np.ndarray]:
    """Builds a solidified multi-panel hollow shell (true wall thickness, zero paper-thin faces)."""
    w = min(max(wall, 0.001), sx * 0.25, sy * 0.25, sz * 0.25)
    parts: List[Tuple[np.ndarray, np.ndarray]] = []
    open_set = {f.lower() for f in open_faces}

    if "left" not in open_set:
        parts.append(_box_raw(w, sy, sz, (-sx * 0.5 + w * 0.5, 0.0, 0.0)))
    if "right" not in open_set:
        parts.append(_box_raw(w, sy, sz, (sx * 0.5 - w * 0.5, 0.0, 0.0)))
    inner_x = max(sx - 2 * w, w)
    if "top" not in open_set:
        parts.append(_box_raw(inner_x, w, sz, (0.0, sy * 0.5 - w * 0.5, 0.0)))
    if "bottom" not in open_set:
        parts.append(_box_raw(inner_x, w, sz, (0.0, -sy * 0.5 + w * 0.5, 0.0)))
    inner_y = max(sy - 2 * w, w)
    if "front" not in open_set:
        parts.append(_box_raw(inner_x, inner_y, w, (0.0, 0.0, sz * 0.5 - w * 0.5)))
    if "back" not in open_set:
        parts.append(_box_raw(inner_x, inner_y, w, (0.0, 0.0, -sz * 0.5 + w * 0.5)))

    return merge_meshes(parts)


def build_cylinder(radius: float, height: float, segs: int = 24, axis: str = "y") -> Tuple[np.ndarray, np.ndarray]:
    """Builds a closed manifold cylinder aligned along axis ('x', 'y', or 'z')."""
    n = max(8, segs)
    angles = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False, dtype=np.float32)
    ca, sa = np.cos(angles) * radius, np.sin(angles) * radius
    hh = height * 0.5

    verts = np.zeros((2 * n + 2, 3), dtype=np.float32)
    for i in range(n):
        if axis == "z":
            verts[i] = [ca[i], sa[i], -hh]
            verts[n + i] = [ca[i], sa[i], hh]
        elif axis == "x":
            verts[i] = [-hh, ca[i], sa[i]]
            verts[n + i] = [hh, ca[i], sa[i]]
        else:
            verts[i] = [ca[i], -hh, sa[i]]
            verts[n + i] = [ca[i], hh, sa[i]]

    bot_c, top_c = 2 * n, 2 * n + 1
    if axis == "z":
        verts[bot_c], verts[top_c] = [0.0, 0.0, -hh], [0.0, 0.0, hh]
    elif axis == "x":
        verts[bot_c], verts[top_c] = [-hh, 0.0, 0.0], [hh, 0.0, 0.0]
    else:
        verts[bot_c], verts[top_c] = [0.0, -hh, 0.0], [0.0, hh, 0.0]

    tris: List[Tuple[int, int, int]] = []
    for i in range(n):
        nxt = (i + 1) % n
        tris.append((i, n + i, n + nxt))
        tris.append((i, n + nxt, nxt))
        tris.append((bot_c, i, nxt))
        tris.append((top_c, n + nxt, n + i))
    return verts, np.array(tris, dtype=np.uint32)


def build_chute(sx: float, wall_h: float, sz: float, wall: float, drop_y: float) -> Tuple[np.ndarray, np.ndarray]:
    """Builds an angled U-channel chute sloping down along -Z by drop_y."""
    hz, hx = sz * 0.5, sx * 0.5
    hd = drop_y * 0.5
    t = max(wall, 0.002)
    # Bottom ramp prism
    ramp_v = np.array([
        [-hx, hd - t, hz], [hx, hd - t, hz], [hx, -hd - t, -hz], [-hx, -hd - t, -hz],
        [-hx, hd, hz], [hx, hd, hz], [hx, -hd, -hz], [-hx, -hd, -hz],
    ], dtype=np.float32)
    ramp_f = _triangulate_quads([
        (4, 5, 6, 7), (3, 2, 1, 0), (0, 1, 5, 4), (2, 3, 7, 6), (3, 0, 4, 7), (1, 2, 6, 5),
    ])
    # Side rails
    left_v = ramp_v.copy()
    left_v[:, 0] = np.where(left_v[:, 0] > 0, -hx + t, -hx)
    left_v[4:, 1] += wall_h
    right_v = ramp_v.copy()
    right_v[:, 0] = np.where(right_v[:, 0] < 0, hx - t, hx)
    right_v[4:, 1] += wall_h
    return merge_meshes([(ramp_v, ramp_f), (left_v, ramp_f), (right_v, ramp_f)])


def build_tube(
    waypoints_m: List[Tuple[float, float, float]],
    radius: float = 0.003,
    segs: int = 10,
) -> Tuple[np.ndarray, np.ndarray]:
    """Builds a closed watertight swept 3D tube along polyline waypoints (in meters)."""
    if len(waypoints_m) < 2:
        return build_cylinder(radius=radius, height=max(radius * 2.0, 0.01), segs=segs)

    pts = [np.array(p, dtype=np.float32) for p in waypoints_m]
    # Remove duplicate consecutive points
    cleaned = [pts[0]]
    for p in pts[1:]:
        if float(np.linalg.norm(p - cleaned[-1])) > 1e-5:
            cleaned.append(p)
    if len(cleaned) < 2:
        return build_cylinder(radius=radius, height=max(radius * 2.0, 0.01), segs=segs)

    n = max(6, segs)
    angles = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False, dtype=np.float32)
    rings: List[np.ndarray] = []

    for i, p in enumerate(cleaned):
        if i == 0:
            tangent = cleaned[1] - cleaned[0]
        elif i == len(cleaned) - 1:
            tangent = cleaned[-1] - cleaned[-2]
        else:
            t1 = cleaned[i] - cleaned[i - 1]
            t2 = cleaned[i + 1] - cleaned[i]
            n1 = t1 / max(float(np.linalg.norm(t1)), 1e-8)
            n2 = t2 / max(float(np.linalg.norm(t2)), 1e-8)
            tangent = n1 + n2
            if float(np.linalg.norm(tangent)) < 1e-5:
                tangent = t1
        tangent = tangent / max(float(np.linalg.norm(tangent)), 1e-8)
        up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        if abs(float(np.dot(tangent, up))) > 0.92:
            up = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        side = np.cross(tangent, up)
        side = side / max(float(np.linalg.norm(side)), 1e-8)
        normal = np.cross(side, tangent)
        ring = np.array([
            p + (side * math.cos(float(a)) + normal * math.sin(float(a))) * radius
            for a in angles
        ], dtype=np.float32)
        rings.append(ring)

    verts_list = list(rings)
    start_c = len(cleaned) * n
    end_c = start_c + 1
    verts = np.vstack(verts_list + [cleaned[0][None, :], cleaned[-1][None, :]])

    tris: List[Tuple[int, int, int]] = []
    for r in range(len(rings) - 1):
        b0, b1 = r * n, (r + 1) * n
        for j in range(n):
            nj = (j + 1) % n
            tris.append((b0 + j, b1 + j, b1 + nj))
            tris.append((b0 + j, b1 + nj, b0 + nj))
    last_b = (len(rings) - 1) * n
    for j in range(n):
        nj = (j + 1) % n
        tris.append((start_c, nj, j))
        tris.append((end_c, last_b + j, last_b + nj))
    return verts, np.array(tris, dtype=np.uint32)


def merge_meshes(parts: List[Tuple[np.ndarray, np.ndarray]]) -> Tuple[np.ndarray, np.ndarray]:
    """Combines multiple (verts, tris) meshes into one buffer."""
    if not parts:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.uint32)
    v_list, t_list = [], []
    offset = 0
    for v, t in parts:
        v_list.append(v)
        t_list.append(t + offset)
        offset += len(v)
    return np.vstack(v_list), np.vstack(t_list)


def build_part_geometry(spec: GeometryPartSpec) -> Tuple[np.ndarray, np.ndarray]:
    """Instantiates raw mesh triangles in meters from a GeometryPartSpec."""
    sx, sy, sz = spec.size_mm[0] * MM, spec.size_mm[1] * MM, spec.size_mm[2] * MM
    bevel = spec.hardness.bevel_mm * MM
    wall = spec.hardness.wall_thickness_mm * MM
    kind = spec.kind.lower()
    if kind == "box":
        return build_beveled_box(sx, sy, sz, bevel=bevel)
    if kind == "shell":
        return build_solid_shell(sx, sy, sz, wall=wall, open_faces=spec.open_faces)
    if kind == "cylinder":
        return build_cylinder(radius=sx, height=sy, segs=spec.segments, axis=spec.axis)
    if kind == "chute":
        return build_chute(sx, sy, sz, wall=wall, drop_y=spec.slope_drop_mm * MM)
    if kind == "tube":
        pts_m = [(p[0] * MM, p[1] * MM, p[2] * MM) for p in spec.waypoints_mm]
        return build_tube(pts_m, radius=max(sx, 0.001), segs=spec.segments)
    return build_beveled_box(sx, sy, sz, bevel=bevel)


def compute_hard_surface_normals(
    verts: np.ndarray,
    tris: np.ndarray,
    sharp_angle_deg: float = 35.0,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Hard-surface normal hardening: splits vertices across edges sharper than sharp_angle_deg
    and computes area-weighted normals within each smooth corner group, plus planar UVs.
    Returns (out_verts, out_normals, out_uvs, out_tris).
    """
    if len(tris) == 0:
        return verts, np.zeros_like(verts), np.zeros((len(verts), 2), dtype=np.float32), tris

    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    cross = np.cross(v1 - v0, v2 - v0)
    areas = np.linalg.norm(cross, axis=1)
    face_normals = np.divide(cross, np.maximum(areas[:, None], 1e-12))
    cos_thresh = math.cos(math.radians(sharp_angle_deg))

    # Build vertex -> incident faces map
    vert_faces: Dict[int, List[int]] = {}
    for fi, (a, b, c) in enumerate(tris):
        vert_faces.setdefault(int(a), []).append(fi)
        vert_faces.setdefault(int(b), []).append(fi)
        vert_faces.setdefault(int(c), []).append(fi)

    out_verts: List[np.ndarray] = []
    out_norms: List[np.ndarray] = []
    out_uvs: List[np.ndarray] = []
    out_tris: List[Tuple[int, int, int]] = []

    v_min = verts.min(axis=0)
    v_span = np.maximum(verts.max(axis=0) - v_min, 1e-6)

    for fi, (a, b, c) in enumerate(tris):
        fn = face_normals[fi]
        # Normalized 0..1 box-projected UVs based on dominant normal axis
        ax = int(np.argmax(np.abs(fn)))
        tri_idx: List[int] = []
        for vi in (int(a), int(b), int(c)):
            acc = np.zeros(3, dtype=np.float32)
            for nfi in vert_faces[vi]:
                if float(np.dot(fn, face_normals[nfi])) >= cos_thresh:
                    acc += face_normals[nfi] * max(float(areas[nfi]), 1e-9)
            norm_len = float(np.linalg.norm(acc))
            n_final = (acc / norm_len) if norm_len > 1e-9 else fn
            pos = verts[vi]
            nu = (pos - v_min) / v_span
            if ax == 0:
                u_val = (1.0 - nu[2]) if fn[0] > 0 else nu[2]
                uv = np.array([u_val, nu[1]], dtype=np.float32)
            elif ax == 1:
                uv = np.array([nu[0], nu[2]], dtype=np.float32)
            else:
                u_val = nu[0] if fn[2] >= 0 else (1.0 - nu[0])
                uv = np.array([u_val, nu[1]], dtype=np.float32)
            out_verts.append(pos)
            out_norms.append(n_final)
            out_uvs.append(uv)
            tri_idx.append(len(out_verts) - 1)
        out_tris.append((tri_idx[0], tri_idx[1], tri_idx[2]))

    return (
        np.array(out_verts, dtype=np.float32),
        np.array(out_norms, dtype=np.float32),
        np.array(out_uvs, dtype=np.float32),
        np.array(out_tris, dtype=np.uint32),
    )


def compute_world_aabbs(assembly: SceneAssemblySpec) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
    """Computes world-space axis-aligned bounding boxes (meters) for all geometry nodes."""
    node_map = {n.node_id: n for n in assembly.nodes}
    world_mats: Dict[str, np.ndarray] = {}

    def _get_mat(nid: str) -> np.ndarray:
        if nid in world_mats:
            return world_mats[nid]
        n = node_map[nid]
        local = np.eye(4, dtype=np.float32)
        local[:3, :3] = _quat_to_rot_matrix(euler_xyz_to_quat(*n.rotation_deg))
        local[:3, 3] = np.array(n.translation_mm, dtype=np.float32) * MM
        mat = (_get_mat(n.parent) @ local) if (n.parent and n.parent in node_map) else local
        world_mats[nid] = mat
        return mat

    aabbs: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
    for n in assembly.nodes:
        if n.geometry is None:
            continue
        verts, _ = build_part_geometry(n.geometry)
        if len(verts) == 0:
            continue
        mat = _get_mat(n.node_id)
        wv = (verts @ mat[:3, :3].T) + mat[:3, 3]
        aabbs[n.node_id] = (wv.min(axis=0), wv.max(axis=0))
    return aabbs


def validate_assembly_hardness(assembly: SceneAssemblySpec) -> Dict[str, object]:
    """
    Validates structural wall thickness, glTF edge hardness settings, and
    non-overlapping AABB clearances across specified subsystem pairs.
    """
    aabbs = compute_world_aabbs(assembly)
    shell_warnings: List[str] = []
    clearance_results: List[Dict[str, object]] = []
    total_mesh_parts = len(aabbs)

    for n in assembly.nodes:
        if n.geometry and n.geometry.kind == "shell" and n.geometry.hardness.wall_thickness_mm < 1.0:
            shell_warnings.append(f"{n.node_id}: wall_thickness_mm < 1.0mm")

    all_clear = True
    for a_id, b_id, min_gap_mm in assembly.clearance_checks:
        if a_id not in aabbs or b_id not in aabbs:
            continue
        a_min, a_max = aabbs[a_id]
        b_min, b_max = aabbs[b_id]
        # Signed separation per axis (negative means overlap)
        gap_m = np.maximum(b_min - a_max, a_min - b_max)
        max_sep_mm = float(np.max(gap_m) / MM)
        passed = max_sep_mm >= min_gap_mm - 1e-4
        if not passed:
            all_clear = False
        clearance_results.append({
            "pair": [a_id, b_id],
            "required_min_gap_mm": min_gap_mm,
            "actual_gap_mm": round(max_sep_mm, 2),
            "passed": passed,
        })

    return {
        "passed": all_clear and len(shell_warnings) == 0,
        "mesh_parts_count": total_mesh_parts,
        "shell_warnings": shell_warnings,
        "clearance_checks": clearance_results,
    }
