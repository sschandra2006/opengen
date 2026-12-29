"""Continuous vendor-neutral ResourceBudget & candidate selection."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

from opengen.hardware.models import AcceleratorType, HardwareProfile


@dataclass(frozen=True)
class ResourceBudget:
    accelerator: AcceleratorType
    usable_mem_gb: float
    usable_ram_gb: float
    max_disk_gb: float
    is_battery_powered: bool = False
    is_unified_memory: bool = False


@dataclass(frozen=True)
class ModelCandidate:
    id: str
    modality: str
    min_mem_gb: float
    min_disk_gb: float = 0.0
    quality: float = 50.0
    commercial_safe: bool = True
    offline_capable: bool = True
    offload_mem_factor: float = 0.65
    license: str = "Apache-2.0"
    strengths: tuple[str, ...] = ()


def compute_resource_budget(profile: HardwareProfile, free_disk_gb: float = 20.0) -> ResourceBudget:
    """Derives a safe, vendor-neutral memory and disk envelope from live metrics."""
    accel = profile.accelerator
    is_unified = accel == AcceleratorType.MPS

    if accel in (AcceleratorType.CUDA, AcceleratorType.ROCM, AcceleratorType.DIRECTML) and profile.total_vram_gb > 0:
        cap = profile.total_vram_gb * 0.85
        usable_mem = min(cap, profile.free_vram_gb) if profile.free_vram_gb > 0 else cap
    elif is_unified:
        usable_mem = min(profile.total_ram_gb * 0.65, profile.available_ram_gb * 0.85)
    else:
        usable_mem = max(0.0, profile.available_ram_gb * 0.60)

    if profile.is_battery_powered:
        usable_mem *= 0.85

    usable_ram = max(0.0, profile.available_ram_gb * (0.55 if profile.is_battery_powered else 0.65))
    max_disk = max(0.0, free_disk_gb * 0.65)
    return ResourceBudget(
        accelerator=accel,
        usable_mem_gb=round(usable_mem, 2),
        usable_ram_gb=round(usable_ram, 2),
        max_disk_gb=round(max_disk, 2),
        is_battery_powered=profile.is_battery_powered,
        is_unified_memory=is_unified,
    )


def select_best_candidate(
    candidates: Iterable[ModelCandidate],
    budget: ResourceBudget,
    *,
    modality: str,
    strength: Optional[str] = None,
    allow_offload: bool = True,
    commercial_safe_only: bool = False,
    offline_only: bool = False,
) -> Optional[ModelCandidate]:
    """Selects the highest-quality candidate that fits cleanly within the ResourceBudget."""
    mod_low = modality.lower().strip()
    eligible: list[ModelCandidate] = []
    for cand in candidates:
        if cand.modality.lower() != mod_low:
            continue
        if commercial_safe_only and not cand.commercial_safe:
            continue
        if offline_only and not cand.offline_capable:
            continue
        if cand.min_disk_gb > budget.max_disk_gb:
            continue
        req_mem = cand.min_mem_gb * (cand.offload_mem_factor if allow_offload else 1.0)
        if req_mem <= budget.usable_mem_gb:
            eligible.append(cand)
    if not eligible:
        return None
    strength_low = strength.lower() if strength else None
    eligible.sort(
        key=lambda c: (
            1 if (strength_low and any(strength_low in s.lower() for s in c.strengths)) else 0,
            c.quality,
            -c.min_mem_gb,
        ),
        reverse=True,
    )
    return eligible[0]
