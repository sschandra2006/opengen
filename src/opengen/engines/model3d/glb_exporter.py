"""
Pure-Python Binary glTF 2.0 (.glb), Wavefront (.obj/.mtl), Binary (.stl), and Manifest Exporter.
Produces standards-compliant 3D assets compatible with Three.js, React Three Fiber,
Blender, FreeCAD, Chili3D, Godot, Unity, and Windows 3D Viewer.
"""
from __future__ import annotations

import json
import struct
from pathlib import Path
from typing import Any, Dict, List, Tuple
import numpy as np

from opengen.engines.model3d.geometry import (
    build_part_geometry,
    compute_hard_surface_normals,
    compute_world_aabbs,
    euler_xyz_to_quat,
)
from opengen.engines.model3d.specs import (
    MM,
    MaterialSpec,
    SceneAssemblySpec,
    SceneNodeSpec,
)


def _pad4(data: bytearray, pad_byte: bytes = b"\x00") -> None:
    rem = len(data) % 4
    if rem:
        data.extend(pad_byte * (4 - rem))


class GlbSceneBuilder:
    """Packs a SceneAssemblySpec into a valid binary glTF 2.0 (.glb) and companion formats."""

    @classmethod
    def export_glb(cls, assembly: SceneAssemblySpec, output_path: Path) -> Dict[str, Any]:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        bin_buf = bytearray()
        buffer_views: List[Dict[str, Any]] = []
        accessors: List[Dict[str, Any]] = []

        def _append_view(raw: bytes, target: int | None = None) -> int:
            _pad4(bin_buf, b"\x00")
            offset = len(bin_buf)
            bin_buf.extend(raw)
            bv: Dict[str, Any] = {"buffer": 0, "byteOffset": offset, "byteLength": len(raw)}
            if target is not None:
                bv["target"] = target
            buffer_views.append(bv)
            return len(buffer_views) - 1

        def _add_accessor(
            arr: np.ndarray,
            comp_type: int,
            acc_type: str,
            target: int | None = None,
            with_minmax: bool = False,
        ) -> int:
            bv_idx = _append_view(arr.tobytes(), target=target)
            acc: Dict[str, Any] = {
                "bufferView": bv_idx,
                "componentType": comp_type,
                "count": int(len(arr)),
                "type": acc_type,
            }
            if with_minmax and len(arr) > 0:
                if arr.ndim == 1:
                    acc["min"] = [float(arr.min())]
                    acc["max"] = [float(arr.max())]
                else:
                    acc["min"] = [float(x) for x in arr.min(axis=0)]
                    acc["max"] = [float(x) for x in arr.max(axis=0)]
            accessors.append(acc)
            return len(accessors) - 1

        # 1. Materials
        mat_names = list(assembly.materials.keys())
        mat_index = {name: i for i, name in enumerate(mat_names)}
        gltf_mats: List[Dict[str, Any]] = []
        for name in mat_names:
            m: MaterialSpec = assembly.materials[name]
            mat_dict: Dict[str, Any] = {
                "name": m.name,
                "pbrMetallicRoughness": {
                    "baseColorFactor": [float(c) for c in m.base_color],
                    "metallicFactor": float(m.metallic),
                    "roughnessFactor": float(m.roughness),
                },
                "doubleSided": bool(m.double_sided or m.alpha_mode == "BLEND"),
            }
            if any(e > 0 for e in m.emissive):
                mat_dict["emissiveFactor"] = [float(e) for e in m.emissive]
            if m.alpha_mode != "OPAQUE":
                mat_dict["alphaMode"] = m.alpha_mode
            gltf_mats.append(mat_dict)

        # 2. Nodes & Meshes
        node_idx_map = {n.node_id: i for i, n in enumerate(assembly.nodes)}
        children_map: Dict[int, List[int]] = {}
        roots: List[int] = []
        for i, n in enumerate(assembly.nodes):
            if n.parent and n.parent in node_idx_map:
                children_map.setdefault(node_idx_map[n.parent], []).append(i)
            else:
                roots.append(i)

        gltf_meshes: List[Dict[str, Any]] = []
        gltf_nodes: List[Dict[str, Any]] = []
        total_verts = 0
        total_tris = 0

        for i, n in enumerate(assembly.nodes):
            tx, ty, tz = (c * MM for c in n.translation_mm)
            qx, qy, qz, qw = euler_xyz_to_quat(*n.rotation_deg)
            gnode: Dict[str, Any] = {
                "name": n.node_id,
                "translation": [round(tx, 6), round(ty, 6), round(tz, 6)],
                "rotation": [round(qx, 6), round(qy, 6), round(qz, 6), round(qw, 6)],
                "extras": {
                    "label": n.label,
                    "subsystem": n.subsystem,
                    "tier": n.tier,
                    "explode_vector_m": [round(c * MM, 5) for c in n.explode_vector_mm],
                    "dissect_delta_m": [round(c * MM, 5) for c in n.dissect_delta_mm],
                    "anatomy_group": n.anatomy_group,
                    "callout_label": n.callout_label,
                    "telemetry_key": n.telemetry_key,
                    "bom_ref": n.bom_ref,
                    **n.metadata,
                },
            }
            if i in children_map:
                gnode["children"] = children_map[i]

            if n.geometry is not None:
                raw_v, raw_t = build_part_geometry(n.geometry)
                verts, norms, uvs, tris = compute_hard_surface_normals(
                    raw_v, raw_t, sharp_angle_deg=n.geometry.hardness.sharp_angle_deg
                )
                total_verts += len(verts)
                total_tris += len(tris)
                pos_acc = _add_accessor(verts.astype(np.float32), 5126, "VEC3", target=34962, with_minmax=True)
                nrm_acc = _add_accessor(norms.astype(np.float32), 5126, "VEC3", target=34962)
                uv_acc = _add_accessor(uvs.astype(np.float32), 5126, "VEC2", target=34962)
                flat_idx = tris.reshape(-1)
                if len(verts) <= 65535:
                    idx_acc = _add_accessor(flat_idx.astype(np.uint16), 5123, "SCALAR", target=34963)
                else:
                    idx_acc = _add_accessor(flat_idx.astype(np.uint32), 5125, "SCALAR", target=34963)
                gltf_meshes.append({
                    "name": f"{n.node_id}_mesh",
                    "primitives": [{
                        "attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc, "TEXCOORD_0": uv_acc},
                        "indices": idx_acc,
                        "material": mat_index.get(n.material, 0),
                    }],
                })
                gnode["mesh"] = len(gltf_meshes) - 1

            gltf_nodes.append(gnode)

        # 3. Embedded Keyframe Animations
        gltf_anims: List[Dict[str, Any]] = []
        node_by_id = {n.node_id: n for n in assembly.nodes}
        for clip in assembly.animations:
            samplers: List[Dict[str, Any]] = []
            channels: List[Dict[str, Any]] = []
            for track in clip.tracks:
                if track.node_id not in node_idx_map or not track.keyframes:
                    continue
                target_idx = node_idx_map[track.node_id]
                base_node: SceneNodeSpec = node_by_id[track.node_id]
                times = np.array([kf.time_s for kf in track.keyframes], dtype=np.float32)
                t_acc = _add_accessor(times, 5126, "SCALAR", with_minmax=True)

                if any(kf.translation_delta_mm is not None for kf in track.keyframes):
                    bx, by, bz = (c * MM for c in base_node.translation_mm)
                    vals = np.array([
                        [
                            bx + ((kf.translation_delta_mm[0] * MM) if kf.translation_delta_mm else 0.0),
                            by + ((kf.translation_delta_mm[1] * MM) if kf.translation_delta_mm else 0.0),
                            bz + ((kf.translation_delta_mm[2] * MM) if kf.translation_delta_mm else 0.0),
                        ]
                        for kf in track.keyframes
                    ], dtype=np.float32)
                    v_acc = _add_accessor(vals, 5126, "VEC3")
                    samplers.append({"input": t_acc, "output": v_acc, "interpolation": "LINEAR"})
                    channels.append({"sampler": len(samplers) - 1, "target": {"node": target_idx, "path": "translation"}})

                if any(kf.rotation_deg is not None for kf in track.keyframes):
                    vals_q = np.array([
                        euler_xyz_to_quat(*(kf.rotation_deg if kf.rotation_deg else base_node.rotation_deg))
                        for kf in track.keyframes
                    ], dtype=np.float32)
                    q_acc = _add_accessor(vals_q, 5126, "VEC4")
                    samplers.append({"input": t_acc, "output": q_acc, "interpolation": "LINEAR"})
                    channels.append({"sampler": len(samplers) - 1, "target": {"node": target_idx, "path": "rotation"}})

            if channels:
                gltf_anims.append({"name": clip.name, "samplers": samplers, "channels": channels})

        _pad4(bin_buf, b"\x00")
        gltf_doc: Dict[str, Any] = {
            "asset": {"version": "2.0", "generator": "OpenGen-Model3DEngine-1.0"},
            "scene": 0,
            "scenes": [{
                "name": assembly.name,
                "nodes": roots,
                "extras": {
                    "description": assembly.description,
                    "cameras": [
                        {
                            "id": c.preset_id,
                            "label": c.label,
                            "position_m": [round(v * MM, 4) for v in c.position_mm],
                            "target_m": [round(v * MM, 4) for v in c.target_mm],
                            "orthographic": c.orthographic,
                            "clip_x_m": round(c.clip_x_mm * MM, 4) if c.clip_x_mm is not None else None,
                        }
                        for c in assembly.cameras
                    ],
                },
            }],
            "nodes": gltf_nodes,
            "meshes": gltf_meshes,
            "materials": gltf_mats,
            "accessors": accessors,
            "bufferViews": buffer_views,
            "buffers": [{"byteLength": len(bin_buf)}],
        }
        if gltf_anims:
            gltf_doc["animations"] = gltf_anims

        json_bytes = bytearray(json.dumps(gltf_doc, separators=(",", ":")).encode("utf-8"))
        _pad4(json_bytes, b" ")
        total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_buf)
        header = struct.pack("<III", 0x46546C67, 2, total_len)
        json_chunk = struct.pack("<II", len(json_bytes), 0x4E4F534A) + bytes(json_bytes)
        bin_chunk = struct.pack("<II", len(bin_buf), 0x004E4942) + bytes(bin_buf)
        output_path.write_bytes(header + json_chunk + bin_chunk)

        return {
            "file_path": str(output_path),
            "bytes": total_len,
            "node_count": len(gltf_nodes),
            "mesh_count": len(gltf_meshes),
            "vertex_count": total_verts,
            "triangle_count": total_tris,
            "animation_count": len(gltf_anims),
        }

    @classmethod
    def export_obj_and_stl(cls, assembly: SceneAssemblySpec, obj_path: Path, stl_path: Path) -> Dict[str, Any]:
        """Exports world-transformed multi-group Wavefront OBJ+MTL and binary STL for CAD/slicers."""
        obj_path.parent.mkdir(parents=True, exist_ok=True)
        mtl_path = obj_path.with_suffix(".mtl")
        node_map = {n.node_id: n for n in assembly.nodes}
        world_mats: Dict[str, np.ndarray] = {}

        def _rot_mat(q: Tuple[float, float, float, float]) -> np.ndarray:
            x, y, z, w = q
            return np.array([
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ], dtype=np.float32)

        def _world(nid: str) -> np.ndarray:
            if nid in world_mats:
                return world_mats[nid]
            n = node_map[nid]
            m = np.eye(4, dtype=np.float32)
            m[:3, :3] = _rot_mat(euler_xyz_to_quat(*n.rotation_deg))
            m[:3, 3] = np.array(n.translation_mm, dtype=np.float32) * MM
            world_mats[nid] = (_world(n.parent) @ m) if (n.parent and n.parent in node_map) else m
            return world_mats[nid]

        mtl_lines = ["# OpenGen Model3D Materials"]
        for m in assembly.materials.values():
            r, g, b, a = m.base_color
            mtl_lines.extend([f"newmtl {m.name}", f"Kd {r:.4f} {g:.4f} {b:.4f}", f"d {a:.4f}", ""])
        mtl_path.write_text("\n".join(mtl_lines), encoding="utf-8")

        obj_lines = [f"# OpenGen Model3D Assembly: {assembly.name}", f"mtllib {mtl_path.name}"]
        stl_tris: List[Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = []
        v_offset = 1

        for n in assembly.nodes:
            if n.geometry is None:
                continue
            raw_v, raw_t = build_part_geometry(n.geometry)
            verts, norms, _, tris = compute_hard_surface_normals(
                raw_v, raw_t, sharp_angle_deg=n.geometry.hardness.sharp_angle_deg
            )
            wmat = _world(n.node_id)
            wv = (verts @ wmat[:3, :3].T) + wmat[:3, 3]
            wn = norms @ wmat[:3, :3].T
            obj_lines.append(f"g {n.node_id}")
            obj_lines.append(f"usemtl {n.material}")
            for vx, vy, vz in wv:
                obj_lines.append(f"v {vx:.5f} {vy:.5f} {vz:.5f}")
            for nx, ny, nz in wn:
                obj_lines.append(f"vn {nx:.5f} {ny:.5f} {nz:.5f}")
            for a, b, c in tris:
                ia, ib, ic = int(a) + v_offset, int(b) + v_offset, int(c) + v_offset
                obj_lines.append(f"f {ia}//{ia} {ib}//{ib} {ic}//{ic}")
                p0, p1, p2 = wv[a], wv[b], wv[c]
                fn = np.cross(p1 - p0, p2 - p0)
                fl = float(np.linalg.norm(fn))
                stl_tris.append((fn / fl if fl > 1e-12 else np.array([0.0, 1.0, 0.0], dtype=np.float32), p0, p1, p2))
            v_offset += len(wv)

        obj_path.write_text("\n".join(obj_lines) + "\n", encoding="utf-8")

        stl_hdr = f"OpenGen Model3D Binary STL ({assembly.name})".encode("ascii", errors="ignore")[:80].ljust(80, b"\x00")
        with open(stl_path, "wb") as f:
            f.write(stl_hdr)
            f.write(struct.pack("<I", len(stl_tris)))
            for fn, p0, p1, p2 in stl_tris:
                f.write(struct.pack("<12fH", *fn, *p0, *p1, *p2, 0))

        return {"obj_path": str(obj_path), "mtl_path": str(mtl_path), "stl_path": str(stl_path), "stl_triangles": len(stl_tris)}

    @classmethod
    def export_manifest(
        cls,
        assembly: SceneAssemblySpec,
        hardness_report: Dict[str, Any],
        output_path: Path,
    ) -> str:
        aabbs = compute_world_aabbs(assembly)
        import base64
        textures_b64: Dict[str, str] = {}
        for nid, img_p in assembly.embedded_textures.items():
            p = Path(img_p)
            if p.exists() and p.is_file():
                mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
                textures_b64[nid] = f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode("ascii")

        manifest = {
            "name": assembly.name,
            "description": assembly.description,
            "units": "meters (1.0 = 1000 mm)",
            "hardness_validation": hardness_report,
            "optimal_fit_notes": assembly.optimal_fit_notes,
            "zones": [
                {
                    "zone_id": z.zone_id,
                    "label": z.label,
                    "color_hex": z.color_hex,
                    "center_mm": list(z.center_mm),
                    "size_mm": list(z.size_mm),
                    "summary": z.summary,
                    "rules": list(z.rules),
                }
                for z in assembly.zones
            ],
            "connections": [
                {
                    "path_id": c.path_id,
                    "label": c.label,
                    "category": c.category,
                    "color_hex": c.color_hex,
                    "source_node": c.source_node,
                    "target_node": c.target_node,
                    "protocol_or_spec": c.protocol_or_spec,
                    "waypoints_mm": [list(pt) for pt in c.waypoints_mm],
                    "radius_mm": c.radius_mm,
                }
                for c in assembly.connections
            ],
            "build_steps": [
                {
                    "step_num": s.step_num,
                    "step_id": s.step_id,
                    "title": s.title,
                    "zone_id": s.zone_id,
                    "highlight_nodes": list(s.highlight_nodes),
                    "instructions": s.instructions,
                    "test_command": s.test_command,
                }
                for s in assembly.build_steps
            ],
            "embedded_textures": textures_b64,
            "cameras": [
                {
                    "id": c.preset_id,
                    "label": c.label,
                    "position_mm": list(c.position_mm),
                    "target_mm": list(c.target_mm),
                    "orthographic": c.orthographic,
                    "clip_x_mm": c.clip_x_mm,
                }
                for c in assembly.cameras
            ],
            "animations": [
                {"name": a.name, "label": a.label, "duration_s": a.duration_s}
                for a in assembly.animations
            ],
            "nodes": [
                {
                    "node_id": n.node_id,
                    "label": n.label,
                    "subsystem": n.subsystem,
                    "tier": n.tier,
                    "bom_ref": n.bom_ref,
                    "telemetry_key": n.telemetry_key,
                    "plain_role": n.plain_role,
                    "location_text": n.location_text,
                    "plain_connections": list(n.plain_connections),
                    "why_it_matters": n.why_it_matters,
                    "focus_view": n.focus_view,
                    "anatomy_group": n.anatomy_group,
                    "dissect_delta_mm": list(n.dissect_delta_mm),
                    "callout_label": n.callout_label,
                    "world_aabb_mm": (
                        {
                            "min": [round(float(v / MM), 1) for v in aabbs[n.node_id][0]],
                            "max": [round(float(v / MM), 1) for v in aabbs[n.node_id][1]],
                        }
                        if n.node_id in aabbs
                        else None
                    ),
                    "metadata": n.metadata,
                }
                for n in assembly.nodes
            ],
        }
        output_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return str(output_path)
