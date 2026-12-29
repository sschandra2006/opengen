"""Task 4: Continuous vendor-neutral ResourceBudget & candidate selection."""
import pytest

from opengen.hardware.budget import (
    ModelCandidate,
    compute_resource_budget,
    select_best_candidate,
)
from opengen.hardware.models import AcceleratorType, HardwareProfile


@pytest.mark.parametrize(
    "name,accel,total_ram,avail_ram,total_vram,free_vram,battery,expected_min,expected_max",
    [
        ("cpu_8gb", AcceleratorType.CPU_ONLY, 8.0, 6.0, 0.0, 0.0, False, 3.0, 4.0),
        ("cuda_4gb", AcceleratorType.CUDA, 16.0, 12.0, 4.0, 3.5, False, 3.0, 3.5),
        ("cuda_8gb_rtx4060", AcceleratorType.CUDA, 16.0, 12.0, 8.0, 7.2, False, 6.5, 7.0),
        ("cuda_12gb", AcceleratorType.CUDA, 32.0, 24.0, 12.0, 11.0, False, 10.0, 10.5),
        ("cuda_16gb", AcceleratorType.CUDA, 32.0, 24.0, 16.0, 14.5, False, 13.0, 14.0),
        ("cuda_24gb", AcceleratorType.CUDA, 64.0, 48.0, 24.0, 22.0, False, 20.0, 21.0),
        ("cuda_80gb", AcceleratorType.CUDA, 128.0, 100.0, 80.0, 76.0, False, 67.0, 69.0),
        ("mps_16gb", AcceleratorType.MPS, 16.0, 12.0, 0.0, 0.0, False, 10.0, 10.5),
        ("mps_32gb", AcceleratorType.MPS, 32.0, 24.0, 0.0, 0.0, False, 20.0, 21.0),
        ("mps_64gb", AcceleratorType.MPS, 64.0, 48.0, 0.0, 0.0, False, 40.0, 42.0),
        ("rocm_16gb", AcceleratorType.ROCM, 32.0, 24.0, 16.0, 15.0, False, 13.0, 14.0),
        ("directml_8gb", AcceleratorType.DIRECTML, 16.0, 12.0, 8.0, 7.0, False, 6.5, 7.0),
        ("cuda_8gb_battery", AcceleratorType.CUDA, 16.0, 12.0, 8.0, 7.2, True, 5.5, 6.0),
    ],
)
def test_compute_resource_budget_envelopes(
    name, accel, total_ram, avail_ram, total_vram, free_vram, battery, expected_min, expected_max
):
    profile = HardwareProfile(
        total_ram_gb=total_ram,
        available_ram_gb=avail_ram,
        accelerator=accel,
        total_vram_gb=total_vram,
        free_vram_gb=free_vram,
        is_battery_powered=battery,
    )
    budget = compute_resource_budget(profile, free_disk_gb=100.0)
    assert expected_min <= budget.usable_mem_gb <= expected_max, f"{name}: got {budget.usable_mem_gb}"
    assert budget.max_disk_gb == pytest.approx(65.0)
    assert budget.accelerator == accel


def test_select_best_candidate_prevents_4gb_7b_overflow():
    profile = HardwareProfile(
        total_ram_gb=16.0,
        available_ram_gb=10.0,
        accelerator=AcceleratorType.CUDA,
        total_vram_gb=4.0,
        free_vram_gb=3.6,
    )
    budget = compute_resource_budget(profile, free_disk_gb=40.0)
    candidates = [
        ModelCandidate(id="ollama/qwen3:4b", modality="llm", min_mem_gb=3.0, min_disk_gb=3.0, quality=82, commercial_safe=True),
        ModelCandidate(id="ollama/qwen2.5:7b", modality="llm", min_mem_gb=5.5, min_disk_gb=5.0, quality=90, commercial_safe=True),
        ModelCandidate(id="ollama/qwen2.5:1.5b", modality="llm", min_mem_gb=1.2, min_disk_gb=1.2, quality=65, commercial_safe=True),
    ]
    picked = select_best_candidate(candidates, budget, modality="llm", allow_offload=False)
    assert picked is not None
    assert picked.id == "ollama/qwen3:4b"


def test_classifier_4gb_gpu_does_not_recommend_7b():
    from opengen.hardware.classifier import TierClassifier

    profile = HardwareProfile(
        total_ram_gb=16.0,
        available_ram_gb=10.0,
        accelerator=AcceleratorType.CUDA,
        total_vram_gb=4.0,
        free_vram_gb=3.6,
    )
    profile.assigned_tier = TierClassifier.classify(profile)
    policy = TierClassifier.generate_policy(profile)
    assert "7b" not in policy.recommended_local_model.lower()
