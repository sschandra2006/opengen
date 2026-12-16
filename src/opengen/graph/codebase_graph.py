"""
AST Codebase Graphify Engine & Ponytail Auditor for OpenGen.
Builds deterministic symbol/dependency graphs under .planning/graphs/
for sub-1k-token queries and flags functions exceeding Ponytail line limits.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


class CodebaseGraphBuilder:
    """Deterministic AST parser for OpenGen codebase graphing and Ponytail audits."""

    DEFAULT_EXCLUDES: Set[str] = {
        ".venv", ".pytest_cache", "__pycache__", ".ai-document-memory",
        "motion studio", "output", "cache", "data", "models",
        "node_modules", ".git", "dist", "build",
    }
    CHARS_PER_TOKEN: float = 3.5

    def __init__(self, root_dir: Optional[Path] = None, exclude_patterns: Optional[Set[str]] = None):
        self.root_dir = (root_dir or Path.cwd()).resolve()
        self.scan_root = (self.root_dir / "src" / "opengen") if (self.root_dir / "src" / "opengen").is_dir() else self.root_dir
        self.excludes = exclude_patterns or self.DEFAULT_EXCLUDES
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.edges: List[Dict[str, Any]] = []
        self.module_metrics: Dict[str, Dict[str, Any]] = {}

    def _is_excluded(self, path: Path) -> bool:
        parts = path.relative_to(self.root_dir).as_posix().split("/")
        return any(part in self.excludes for part in parts)

    def scan_files(self) -> List[Path]:
        return sorted(p for p in self.scan_root.rglob("*.py") if not self._is_excluded(p))

    def _format_node(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            val = self._format_node(node.value)
            return f"{val}.{node.attr}" if val else node.attr
        if isinstance(node, ast.Constant):
            return str(node.value)
        return ""

    def _extract_calls(self, node: ast.AST) -> List[str]:
        calls: Set[str] = set()
        for sub in ast.walk(node):
            if isinstance(sub, ast.Call):
                name = self._format_node(sub.func)
                if name:
                    calls.add(name)
        return sorted(calls)

    def _parse_fn(self, item: ast.FunctionDef | ast.AsyncFunctionDef) -> Dict[str, Any]:
        end_ln = getattr(item, "end_lineno", item.lineno)
        return {
            "name": item.name,
            "args": [a.arg for a in item.args.args],
            "is_async": isinstance(item, ast.AsyncFunctionDef),
            "lineno": item.lineno,
            "end_lineno": end_ln,
            "lines": end_ln - item.lineno + 1,
            "calls": self._extract_calls(item),
            "docstring": ast.get_docstring(item) or "",
        }

    def _parse_imports(self, tree: ast.Module) -> List[Dict[str, Any]]:
        imports: List[Dict[str, Any]] = []
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append({"type": "import", "module": alias.name, "alias": alias.asname})
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                for alias in node.names:
                    imports.append({
                        "type": "from_import", "module": mod, "name": alias.name,
                        "alias": alias.asname, "level": node.level,
                    })
        return imports

    def parse_file(self, file_path: Path) -> Dict[str, Any]:
        rel_path = file_path.relative_to(self.root_dir).as_posix()
        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception:
            return {"file": rel_path, "error": f"Could not read {rel_path}", "loc": 0, "tokens": 0}
        loc = len(content.splitlines())
        est_tokens = int(len(content) / self.CHARS_PER_TOKEN)
        try:
            tree = ast.parse(content, filename=str(file_path))
        except SyntaxError as exc:
            return {"file": rel_path, "error": f"SyntaxError: {exc}", "loc": loc, "tokens": est_tokens}

        classes, functions = [], []
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                methods = [self._parse_fn(it) for it in node.body if isinstance(it, (ast.FunctionDef, ast.AsyncFunctionDef))]
                classes.append({
                    "name": node.name, "bases": [self._format_node(b) for b in node.bases],
                    "methods": methods, "lineno": node.lineno,
                    "end_lineno": getattr(node, "end_lineno", node.lineno),
                    "docstring": ast.get_docstring(node) or "",
                })
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(self._parse_fn(node))
        return {
            "file": rel_path, "loc": loc, "tokens": est_tokens,
            "docstring": (ast.get_docstring(tree) or "").strip(),
            "imports": self._parse_imports(tree), "classes": classes, "functions": functions,
        }

    def _subsystem_key(self, rel_file: str) -> str:
        parts = rel_file.replace("src/opengen/", "").split("/")
        if len(parts) >= 3 and parts[0] == "engines":
            return f"engines/{parts[1]}"
        return parts[0] if len(parts) > 1 else "root"

    def _index_module(self, meta: Dict[str, Any]) -> Tuple[int, int]:
        rel_file = meta["file"]
        sub = self._subsystem_key(rel_file)
        m = self.module_metrics.setdefault(sub, {"files": 0, "loc": 0, "tokens": 0, "classes": 0, "functions": 0})
        m["files"] += 1
        m["loc"] += meta.get("loc", 0)
        m["tokens"] += meta.get("tokens", 0)
        self.nodes[rel_file] = {
            "id": rel_file, "type": "module", "loc": meta.get("loc", 0),
            "tokens": meta.get("tokens", 0), "docstring": meta.get("docstring", ""),
            "classes": [c["name"] for c in meta.get("classes", [])],
            "functions": [fn["name"] for fn in meta.get("functions", [])],
        }
        cls_count, fn_count = 0, 0
        for c in meta.get("classes", []):
            cls_count += 1
            m["classes"] += 1
            cls_id = f"{rel_file}::{c['name']}"
            self.nodes[cls_id] = {
                "id": cls_id, "type": "class", "file": rel_file, "name": c["name"],
                "bases": c["bases"], "docstring": c["docstring"],
                "methods": [mt["name"] for mt in c["methods"]], "lineno": c["lineno"],
            }
            self.edges.append({"source": rel_file, "target": cls_id, "relation": "DEFINES"})
            for mt in c["methods"]:
                mt_id = f"{cls_id}::{mt['name']}"
                self.nodes[mt_id] = {"id": mt_id, "type": "method", "class": cls_id, "file": rel_file, **mt}
                self.edges.append({"source": cls_id, "target": mt_id, "relation": "HAS_METHOD"})
        for fn in meta.get("functions", []):
            fn_count += 1
            m["functions"] += 1
            fn_id = f"{rel_file}::{fn['name']}"
            self.nodes[fn_id] = {"id": fn_id, "type": "function", "file": rel_file, **fn}
            self.edges.append({"source": rel_file, "target": fn_id, "relation": "DEFINES"})
        for imp in meta.get("imports", []):
            tgt = imp.get("module") or imp.get("name", "")
            if tgt:
                self.edges.append({"source": rel_file, "target": tgt, "relation": "IMPORTS", "symbol": imp.get("name")})
        return cls_count, fn_count

    def build(self) -> Dict[str, Any]:
        py_files = self.scan_files()
        self.nodes, self.edges, self.module_metrics = {}, [], {}
        total_loc = total_tokens = total_classes = total_functions = 0
        for f in py_files:
            meta = self.parse_file(f)
            total_loc += meta.get("loc", 0)
            total_tokens += meta.get("tokens", 0)
            c_cnt, f_cnt = self._index_module(meta)
            total_classes += c_cnt
            total_functions += f_cnt
        stats = {
            "total_files": len(py_files), "total_loc": total_loc, "total_tokens": total_tokens,
            "total_classes": total_classes, "total_functions": total_functions,
            "total_nodes": len(self.nodes), "total_edges": len(self.edges),
            "subsystems": self.module_metrics,
        }
        return {"stats": stats, "nodes": self.nodes, "edges": self.edges}

    def generate_markdown(self, graph_data: Dict[str, Any]) -> str:
        stats = graph_data["stats"]
        lines = [
            "# OpenGen Repository Knowledge Graph",
            "",
            "> Generated deterministically via AST Graphify Engine (GSD + Ponytail).",
            "",
            f"- **Source Files:** {stats['total_files']} | **LOC:** {stats['total_loc']:,} | **Est. Tokens:** ~{stats['total_tokens']:,}",
            f"- **Nodes:** {stats['total_nodes']:,} | **Edges:** {stats['total_edges']:,}",
            "",
            "| Subsystem | Files | LOC | Est. Tokens | Classes | Functions |",
            "| :--- | :---: | :---: | :---: | :---: | :---: |",
        ]
        for sub, m in sorted(stats["subsystems"].items(), key=lambda x: x[1]["tokens"], reverse=True):
            lines.append(f"| `{sub}` | {m['files']} | {m['loc']:,} | {m['tokens']:,} | {m['classes']} | {m['functions']} |")
        lines.extend(["", "## Key Classes & Entrypoints"])
        pinned = {
            "OpenGenClient", "AIOrchestrator", "DocumentEngine", "PresentationEngine",
            "MotionEngine", "SocialMediaEngine", "UIEngine", "AudioEngine",
            "ImageEngine", "HandwritingEngine", "SpreadsheetEngine",
        }
        top_classes = [n for n in graph_data["nodes"].values() if n.get("type") == "class"]
        top_classes.sort(
            key=lambda x: (x.get("name") in pinned, len(x.get("methods", []))),
            reverse=True,
        )
        for cls_node in top_classes[:45]:
            methods = ", ".join(cls_node.get("methods", [])[:6])
            lines.append(f"- `{cls_node['file']}:{cls_node['lineno']}` **`{cls_node['name']}`** ({methods})")
        return "\n".join(lines) + "\n"

    def save(self, output_dir: Optional[Path] = None) -> Tuple[Path, Path]:
        target_dir = (output_dir or (self.root_dir / ".planning" / "graphs")).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)
        graph_data = self.build()
        json_path = target_dir / "codebase_graph.json"
        md_path = target_dir / "KNOWLEDGE_GRAPH.md"
        matrix_path = target_dir / "dependency_matrix.json"
        json_path.write_text(json.dumps(graph_data, separators=(",", ":")), encoding="utf-8")
        dep_matrix: Dict[str, List[str]] = {}
        for edge in graph_data["edges"]:
            if edge["relation"] == "IMPORTS":
                dep_matrix.setdefault(edge["source"], []).append(edge["target"])
        dep_matrix = {k: sorted(set(v)) for k, v in dep_matrix.items()}
        matrix_path.write_text(json.dumps(dep_matrix, indent=2), encoding="utf-8")
        md_path.write_text(self.generate_markdown(graph_data), encoding="utf-8")
        return json_path, md_path

    def query(self, term: str) -> Dict[str, Any]:
        cached_json = self.root_dir / ".planning" / "graphs" / "codebase_graph.json"
        if not self.nodes and cached_json.exists():
            try:
                loaded = json.loads(cached_json.read_text(encoding="utf-8"))
                self.nodes = loaded.get("nodes", {})
                self.edges = loaded.get("edges", [])
            except Exception:
                pass
        if not self.nodes:
            self.build()
        q = term.strip().lower()
        results: List[Dict[str, Any]] = []
        for nid, data in self.nodes.items():
            if q in data.get("name", "").lower() or q in nid.lower():
                inc = [e for e in self.edges if e.get("target") == nid]
                out = [e for e in self.edges if e.get("source") == nid]
                results.append({
                    "id": nid, "type": data.get("type"), "file": data.get("file", nid),
                    "lineno": data.get("lineno"), "lines": data.get("lines"),
                    "args": data.get("args", []), "methods": data.get("methods", []),
                    "calls": data.get("calls", [])[:12],
                    "imports": [e["target"] for e in out if e["relation"] == "IMPORTS"][:10],
                    "imported_by": [e["source"] for e in inc if e["relation"] == "IMPORTS"][:10],
                })
                if len(results) >= 15:
                    break
        return {"query": term, "match_count": len(results), "results": results}

    def ponytail_audit(self, max_fn_lines: int = 60, max_file_loc: int = 350) -> Dict[str, Any]:
        data = self.build()
        large_files, long_functions = [], []
        for nid, node in data["nodes"].items():
            if node.get("type") == "module" and node.get("loc", 0) > max_file_loc:
                large_files.append({"file": nid, "loc": node["loc"], "tokens": node["tokens"]})
            elif node.get("type") in {"function", "method"} and node.get("lines", 0) > max_fn_lines:
                long_functions.append({"id": nid, "lines": node["lines"], "lineno": node.get("lineno")})
        large_files.sort(key=lambda x: x["loc"], reverse=True)
        long_functions.sort(key=lambda x: x["lines"], reverse=True)
        return {
            "total_files": data["stats"]["total_files"],
            "total_tokens": data["stats"]["total_tokens"],
            "large_files_count": len(large_files),
            "long_functions_count": len(long_functions),
            "large_files": large_files[:15],
            "long_functions": long_functions[:20],
        }
