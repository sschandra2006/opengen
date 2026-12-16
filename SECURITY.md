# Security Policy

## Supported Versions
| Version | Supported |
| :--- | :--- |
| `1.1.x` | Yes |
| `< 1.0` | No |

## Reporting a Vulnerability
Please **do not** open a public GitHub issue for security vulnerabilities.
Use GitHub's **Private Vulnerability Reporting** (`Security -> Advisories -> Report a vulnerability`) or contact the maintainers directly with:
- Affected file/endpoint (`src/opengen/security/`, REST API, MCP tool, or CLI)
- Minimal reproduction steps and impact assessment

## Built-In Security Boundaries
- **Path Traversal Guard:** `opengen.security.path_guard.PathGuard` constrains file reads/writes to authorized workspaces.
- **XXE / XML Bomb Guard:** `opengen.security.xml_guard` uses `defusedxml` and enforces decompression ratio limits (`MAX_EXPANSION_RATIO`).
- **BYOK Secrets:** API keys and proxy tokens are read strictly from environment variables / `.env` (never committed to git).
