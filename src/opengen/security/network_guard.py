"""
SSRF and remote network request boundary protection.
"""
import ipaddress
import socket
from urllib.parse import urlparse
from opengen.domain.errors import SecurityViolationError

FORBIDDEN_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.169.254/32"),  # Cloud metadata
    ipaddress.ip_network("::1/128"),            # IPv6 loopback
    ipaddress.ip_network("fc00::/7"),           # IPv6 ULA
    ipaddress.ip_network("fe80::/10"),          # IPv6 link-local
]


def assert_safe_remote_url(url: str):
    """Ensures a remote URL does not resolve to internal IPv4/IPv6 networks or metadata endpoints."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise SecurityViolationError(f"Disallowed scheme: '{parsed.scheme}'. Must be HTTP/HTTPS.")

    hostname = parsed.hostname
    if not hostname:
        raise SecurityViolationError("Missing URL hostname.")

    try:
        infos = socket.getaddrinfo(hostname, None)
    except Exception as e:
        raise SecurityViolationError(f"DNS resolution failed for hostname '{hostname}': {e}")

    for info in infos:
        raw_ip = info[4][0].split("%", 1)[0]
        ip_addr = ipaddress.ip_address(raw_ip)
        for net in FORBIDDEN_NETWORKS:
            if ip_addr in net:
                raise SecurityViolationError(f"SSRF blocked: Host resolves to protected network address ({ip_addr}).")
