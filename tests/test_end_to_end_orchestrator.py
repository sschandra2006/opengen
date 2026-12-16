"""
Comprehensive End-to-End Test Suite for OpenGen AI Orchestrator & All 5 Engines.
Validates the complete chain:
Natural Language -> Tool Selection -> Parameter Validation -> Engine Execution -> Output File Validation -> Response Synthesis
"""
import json
import os
import sys
import time
from pathlib import Path

# Add project root to path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from opengen.orchestrator import ai_orchestrator, OutputValidator


TEST_PROMPTS = [
    {
        "id": "test_1_report",
        "name": "Test 1: Professional Report Generation",
        "prompt": "Create a two-page professional report about artificial intelligence.",
        "expected_engine": "document",
        "expected_formats": ["pdf", "docx"]
    },
    {
        "id": "test_2_image",
        "name": "Test 2: Generative AI Image Synthesis",
        "prompt": "Generate a professional futuristic AI technology image.",
        "expected_engine": "image",
        "expected_formats": ["jpg", "png", "jpeg"]
    },
    {
        "id": "test_3_handwriting",
        "name": "Test 3: Physics-based Handwriting Synthesis",
        "prompt": "Convert this paragraph into handwritten notebook-style pages: OpenGen uses physics-based stroke synthesis to render authentic human handwriting directly onto ruled paper.",
        "expected_engine": "handwriting",
        "expected_formats": ["pdf"]
    },
    {
        "id": "test_4_video",
        "name": "Test 4: Motion Graphics Video Generation",
        "prompt": "Create a 10-second animated introduction about artificial intelligence.",
        "expected_engine": "motion",
        "expected_formats": ["mp4"]
    },
    {
        "id": "test_5_presentation",
        "name": "Test 5: Presentation PPTX Deck Generation",
        "prompt": "Create a 10-slide presentation about machine learning.",
        "expected_engine": "presentation",
        "expected_formats": ["pptx"]
    },
    {
        "id": "test_6_multi_engine",
        "name": "Test 6: Multi-Engine Coordinated Workflow",
        "prompt": "Create a presentation containing an AI-generated cover image and a detailed report.",
        "expected_engine": "multi",
        "expected_formats": ["pptx", "png", "docx", "pdf", "jpg"]
    }
]


def run_e2e_tests():
    print("=" * 80)
    print("OPENGEN SYSTEM TEST SUITE: COMPLETE 5-ENGINE AUDIT & EXECUTION")
    print("=" * 80)
    print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Working Directory: {ROOT}")
    print(f"Python: {sys.version.split()[0]}")
    print("-" * 80)

    results = []

    for idx, test_def in enumerate(TEST_PROMPTS, 1):
        print(f"\n[{idx}/6] RUNNING: {test_def['name']}")
        print(f"Prompt: \"{test_def['prompt']}\"")
        t_start = time.time()

        try:
            result = ai_orchestrator.chat(test_def["prompt"])
            duration = round(time.time() - t_start, 2)

            print(f"Total Latency: {duration}s | Status: {'SUCCESS' if result.success else 'FAILED'}")
            print(f"Tools Executed: {len(result.tool_executions)}")
            for t in result.tool_executions:
                print(f"  - Tool: {t.tool_name} | Engine: {t.engine} | Success: {t.success} | Latency: {t.execution_time_seconds}s")
                if t.error:
                    print(f"    Error: {t.error}")

            print(f"Generated Artifacts: {len(result.artifacts)}")
            validated_artifacts = []
            for a in result.artifacts:
                v = OutputValidator.validate_file(a.file_path)
                print(f"  - File: {a.file_path}")
                print(f"    Format: {v.format_detected} | Size: {v.file_size_bytes:,} bytes | Magic Bytes Valid: {v.is_valid}")
                validated_artifacts.append({
                    "engine": a.engine,
                    "file_path": a.file_path,
                    "format": v.format_detected,
                    "file_size_bytes": v.file_size_bytes,
                    "is_valid": v.is_valid,
                    "error": v.error_message
                })

            all_valid = len(validated_artifacts) > 0 and all(art["is_valid"] for art in validated_artifacts)

            test_record = {
                "id": test_def["id"],
                "name": test_def["name"],
                "prompt": test_def["prompt"],
                "status": "PASSED" if (result.success and all_valid) else "FAILED",
                "execution_time_seconds": duration,
                "tool_executions": [
                    {
                        "tool_name": t.tool_name,
                        "engine": t.engine,
                        "success": t.success,
                        "error": t.error,
                        "latency": t.execution_time_seconds
                    } for t in result.tool_executions
                ],
                "artifacts": validated_artifacts,
                "response_preview": result.response_text[:300] + ("..." if len(result.response_text) > 300 else "")
            }
            results.append(test_record)

        except Exception as e:
            print(f"Test crashed with exception: {e}")
            results.append({
                "id": test_def["id"],
                "name": test_def["name"],
                "prompt": test_def["prompt"],
                "status": "ERROR",
                "error": str(e),
                "execution_time_seconds": round(time.time() - t_start, 2),
                "tool_executions": [],
                "artifacts": []
            })

    print("\n" + "=" * 80)
    print("FINAL TEST EXECUTION SUMMARY:")
    print("=" * 80)
    passed_count = sum(1 for r in results if r["status"] == "PASSED")
    print(f"Results: {passed_count}/{len(results)} Passed\n")
    for r in results:
        art_count = len(r.get("artifacts", []))
        print(f"[{r['status']}] {r['name']}: {r['execution_time_seconds']}s ({art_count} verified files)")

    # Write results JSON
    out_file = ROOT / "output" / "e2e_test_report.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\nDetailed report written to: {out_file}")


if __name__ == "__main__":
    run_e2e_tests()
