"""Small API client for a campaign-reporting endpoint.

The transport is injectable so tests run without network access.
Retries only on 429 and 5xx, with exponential backoff.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable

Transport = Callable[[urllib.request.Request], tuple[int, bytes]]


class ApiError(RuntimeError):
    """Raised when the API returns an error that is not retried, or retries run out."""


def default_transport(req: urllib.request.Request) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()


@dataclass
class ReportingClient:
    base_url: str
    api_key: str
    transport: Transport = default_transport
    max_retries: int = 3
    backoff_seconds: float = 1.0
    sleep: Callable[[float], None] = time.sleep

    def fetch_daily(self, client_id: str, start: str, end: str) -> list[dict]:
        """Return daily campaign rows for one client between two ISO dates (inclusive)."""
        url = f"{self.base_url}/v1/clients/{client_id}/daily?start={start}&end={end}"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self.api_key}"})
        status, body = self._send_with_retry(req)
        payload = json.loads(body)
        if not isinstance(payload, dict) or not isinstance(payload.get("rows"), list):
            raise ApiError("unexpected payload shape: expected object with 'rows' list")
        return payload["rows"]

    def _send_with_retry(self, req: urllib.request.Request) -> tuple[int, bytes]:
        attempt = 0
        while True:
            status, body = self.transport(req)
            if status == 200:
                return status, body
            retryable = status == 429 or status >= 500
            if not retryable or attempt >= self.max_retries:
                raise ApiError(f"HTTP {status} for {req.full_url.split('?')[0]}")
            self.sleep(self.backoff_seconds * (2**attempt))
            attempt += 1
