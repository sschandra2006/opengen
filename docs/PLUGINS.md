# OpenGen Provider Plugins Guide

Extend OpenGen with custom **open-source, local, or self-hosted** backends via standard Python `entry_points` (`group="opengen.providers"`).

```python
# my_plugin.py
from opengen.providers.catalog import ProviderEntry

def register_providers():
    return [
        ProviderEntry(
            id="my_local_tts",
            modality="audio",
            license="Apache-2.0",
            commercial_safe=True,
            offline_capable=True,
            min_mem_gb=0.5,
            notes="Custom offline TTS plugin",
        )
    ]
```

Register in your plugin's `pyproject.toml`:

```toml
[project.entry-points."opengen.providers"]
my_plugin = "my_plugin:register_providers"
```
