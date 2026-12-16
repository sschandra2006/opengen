"""
OpenGen Diagnostic Knowledge Graph.
Provides high-density, low-token context injection for LLMs and automated failure pinpointing.
"""
import json
from pathlib import Path
from typing import Dict, Any, List, Optional

GRAPH_PATH = Path(__file__).parent / "opengen_knowledge_graph.json"


class OpenGenKnowledgeGraph:
    """Provides fast token-efficient lookup and diagnostics for OpenGen engines."""

    def __init__(self, json_path: Optional[Path] = None):
        target = json_path or GRAPH_PATH
        if target.exists():
            with open(target, "r", encoding="utf-8") as f:
                self.data: Dict[str, Any] = json.load(f)
        else:
            self.data = {}

    def get_token_efficient_summary(self) -> str:
        """Returns a dense, high-signal architectural summary under 500 tokens for LLM context."""
        engines = self.data.get("engines", {})
        lines = [
            "# OPENGEN KNOWLEDGE GRAPH ARCHITECTURE",
            f"AI Runtime: {self.data.get('ai_runtime', {}).get('model')} (Cloudflare Tunnel to Kaggle GPU)",
            "## ENGINES & CAPABILITIES:",
        ]
        for name, spec in engines.items():
            lines.append(
                f"- {name.upper()}: Tool='{spec['tool']}', Outputs={spec['outputs']}, Entry='{spec['entrypoint']}', Status={spec['status']}"
            )
        lines.append("\n## ZERO-HALLUCINATION EXECUTION PIPELINE:")
        for step in self.data.get("pipeline_flow", []):
            lines.append(f"  {step}")
        return "\n".join(lines)

    def diagnose(self, symptom_text: str) -> List[Dict[str, str]]:
        """Scans diagnostic rules to match an error or symptom to exact file, root cause, and fix."""
        s = symptom_text.lower()
        matches = []
        for rule in self.data.get("diagnostic_rules", []):
            sym = rule["symptom"].lower()
            rc = rule["root_cause"].lower()
            if any(term in s for term in sym.split()) or any(term in s for term in rc.split()):
                matches.append(rule)
        return matches or self.data.get("diagnostic_rules", [])

    def get_engine_spec(self, engine_name: str) -> Optional[Dict[str, Any]]:
        return self.data.get("engines", {}).get(engine_name.lower())

    def get_tool_for_engine(self, engine_name: str) -> Optional[str]:
        spec = self.get_engine_spec(engine_name)
        return spec.get("tool") if spec else None


knowledge_graph = OpenGenKnowledgeGraph()
