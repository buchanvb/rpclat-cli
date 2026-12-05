"""Endpoint parsing, JSON-RPC calls, and latency sampling for rpclat."""

import json
import statistics
import time
import urllib.request

DEFAULT_TIMEOUT = 5.0
BLOCK_METHOD = "eth_blockNumber"


class RpcError(RuntimeError):
    """Raised when an endpoint returns an error or a malformed body."""


def parse_endpoints(text):
    """Return (label, url) pairs from a plain-text endpoint list."""
    endpoints = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if " " in line:
            label, url = line.split(None, 1)
        else:
            label, url = line, line
        if not url.startswith(("http://", "https://")):
            raise ValueError("unsupported endpoint scheme: " + url)
        endpoints.append((label, url))
    if not endpoints:
        raise ValueError("endpoint list is empty")
    return endpoints


def http_transport(url, payload, timeout):
    """POST a JSON-RPC payload and return the decoded response body."""
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def call(url, method, params=None, timeout=DEFAULT_TIMEOUT, transport=http_transport):
    """Perform one JSON-RPC call and return its result plus elapsed milliseconds."""
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or []}
    started = time.perf_counter()
    response = transport(url, payload, timeout)
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    if "error" in response:
        raise RpcError(response["error"].get("message", "rpc error"))
    if "result" not in response:
        raise RpcError("response has no result field")
    return response["result"], elapsed_ms


def parse_block(result):
    """Decode a JSON-RPC quantity such as 0x1f into an int."""
    if isinstance(result, int):
        return result
    if not isinstance(result, str) or not result.startswith("0x"):
        raise RpcError("unexpected block value: " + repr(result))
    return int(result, 16)


def sample(endpoint, samples=5, timeout=DEFAULT_TIMEOUT, transport=http_transport):
    """Collect latency samples and the reported head block for one endpoint."""
    label, url = endpoint
    latencies = []
    head = 0
    errors = []
    for _ in range(samples):
        try:
            result, elapsed = call(url, BLOCK_METHOD, timeout=timeout, transport=transport)
            head = parse_block(result)
            latencies.append(elapsed)
        except (RpcError, OSError, ValueError) as exc:
            errors.append(str(exc))
    return {
        "label": label,
        "url": url,
        "samples": len(latencies),
        "errors": errors,
        "median_ms": statistics.median(latencies) if latencies else None,
        "p95_ms": percentile(latencies, 95) if latencies else None,
        "head": head,
    }


def percentile(values, share):
    """Return a nearest-rank percentile for a list of floats."""
    ordered = sorted(values)
    if not ordered:
        return None
    rank = max(1, round(len(ordered) * share / 100.0))
    return ordered[rank - 1]


def annotate_freshness(rows):
    """Attach a lag column measured against the highest observed head."""
    head = max((row["head"] for row in rows), default=0)
    for row in rows:
        row["lag"] = head - row["head"]
    return rows
