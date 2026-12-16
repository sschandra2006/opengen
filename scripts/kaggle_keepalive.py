"""
OpenGen Kaggle Cloudflare Tunnel Keepalive Daemon.
Prevents Cloudflare idle disconnects and Kaggle container shutdowns by maintaining
periodic lightweight health-check pings to the remote GPU proxy.
"""
import os
import sys
import time
import logging
from pathlib import Path
import httpx

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from opengen.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("OpenGenKeepAlive")


def run_keepalive(interval_sec: int = 45):
    base_url = settings.REMOTE_BASE_URL
    token = settings.REMOTE_API_TOKEN

    if not base_url:
        logger.error("No OPENGEN_BASE_URL configured in .env or environment.")
        return

    health_url = f"{base_url.rstrip('/')}/health"
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    logger.info("=" * 60)
    logger.info("Starting OpenGen Remote GPU Keepalive Daemon")
    logger.info(f"Target URL: {health_url}")
    logger.info(f"Ping Interval: {interval_sec}s")
    logger.info("=" * 60)

    consecutive_failures = 0

    while True:
        t0 = time.time()
        try:
            with httpx.Client(timeout=10.0, follow_redirects=True) as client:
                res = client.get(health_url, headers=headers)
                latency = round((time.time() - t0) * 1000, 1)

                if res.status_code == 200:
                    consecutive_failures = 0
                    logger.info(f"PING OK | Latency: {latency}ms | Remote GPU: Online")
                elif res.status_code in (530, 521, 522):
                    consecutive_failures += 1
                    logger.warning(
                        f"TUNNEL ERROR {res.status_code} | Failure count: {consecutive_failures} | "
                        "Kaggle Cloudflare tunnel is temporarily disconnected."
                    )
                else:
                    logger.warning(f"HTTP {res.status_code} | Latency: {latency}ms | Response: {res.text[:100]}")

        except httpx.RequestError as e:
            consecutive_failures += 1
            logger.warning(f"CONNECTION FAILED | Failure count: {consecutive_failures} | Error: {e}")

        except Exception as e:
            logger.error(f"Unexpected error: {e}")

        time.sleep(interval_sec)


if __name__ == "__main__":
    interval = int(sys.argv[1]) if len(sys.argv) > 1 else 45
    try:
        run_keepalive(interval)
    except KeyboardInterrupt:
        logger.info("Keepalive daemon stopped by user.")
