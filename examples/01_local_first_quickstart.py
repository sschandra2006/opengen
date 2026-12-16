"""Minimal capability inspection & local-first client check (0 cloud credits)."""
from opengen import CapabilityMatrix, OpenGenClient

caps = CapabilityMatrix.snapshot()
print("Ollama online:", caps["ollama_online"], "| Best local LLM:", caps["best_local_llm"])
print("FFmpeg NVENC:", caps["ffmpeg_nvenc"])

client = OpenGenClient()
print("Hardware tier:", client.hardware.get_profile()["assigned_tier"])
