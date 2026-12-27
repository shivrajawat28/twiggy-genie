"""Single-instance operational controls. Never log bodies, headers, identities or raw URLs."""
import json
import logging
import math
import os
import threading
import time
import uuid
from collections import OrderedDict, deque
from secrets import compare_digest

LOG = logging.getLogger("uvicorn.error")
BUCKETS_MS = (25, 100, 250, 500, 1000, 3000, 10000, 30000)
METHODS = frozenset(("GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"))

def route_group(path: str) -> str:
    """Bound label cardinality, including attacker-controlled URLs and IDs."""
    if path in ("/health", "/ready"):
        return "health"
    if path == "/ops/metrics":
        return "ops"
    if path.rstrip("/") == "/mcp":
        return "mcp"
    if path.startswith("/api/auth/"):
        return "auth"
    if path == "/api/eval/token":
        return "eval"
    if path.startswith("/api/chat"):
        return "chat"
    for prefix, label in (("/api/orders", "orders"), ("/api/cart", "cart"),
                          ("/api/restaurants", "catalogue"), ("/api/profile", "profile"),
                          ("/api/groups", "groups"), ("/static/", "static")):
        if path.startswith(prefix):
            return label
    return "other"

class Telemetry:
    def __init__(self):
        self.lock = threading.Lock()
        self.routes = {}
        self.events = {"chat_busy": 0, "chat_rate_limit": 0, "chat_error": 0,
                       "chat_done": 0, "chat_cancelled": 0}
        self.agent_modes = dict.fromkeys(("llm", "deterministic", "deterministic_fallback", "unknown"), 0)
        self.agent_totals = dict.fromkeys(("input_tokens", "output_tokens", "provider_attempts", "provider_retries", "tool_calls"), 0)
        self.inflight = 0
        self.started = time.monotonic()

    def begin(self):
        with self.lock:
            self.inflight += 1

    def finish(self, group, method, status, duration_ms, complete):
        status_class = str(status // 100) + "xx" if 100 <= status <= 599 else "unknown"
        key = (group, method, status_class)
        with self.lock:
            self.inflight -= 1
            row = self.routes.setdefault(key, {"count": 0, "incomplete": 0, "sum_ms": 0.0,
                                              "le_ms": [0] * len(BUCKETS_MS)})
            row["count"] += 1
            row["incomplete"] += int(not complete)
            row["sum_ms"] += duration_ms
            for i, bound in enumerate(BUCKETS_MS):
                row["le_ms"][i] += int(duration_ms <= bound)

    def event(self, key):
        with self.lock:
            if key in self.events:
                self.events[key] += 1

    def agent_result(self, result):
        # Accept only fixed counters; ignore provider-supplied strings, prompts and output.
        usage = result.get("usage") or {}
        if not isinstance(usage, dict):
            usage = {}
        mode = usage.get("mode")
        if not isinstance(mode, str) or mode not in self.agent_modes:
            mode = "unknown"
        def count(value):
            return value if type(value) is int and 0 <= value <= 10**8 else 0
        with self.lock:
            self.agent_modes[mode] += 1
            for key in ("input_tokens", "output_tokens", "provider_attempts"):
                self.agent_totals[key] += count(usage.get(key))
            retries = usage.get("provider_retries")
            self.agent_totals["provider_retries"] += len(retries) if isinstance(retries, list) and len(retries) <= 100 else 0
            self.agent_totals["tool_calls"] += count(result.get("tool_calls"))

    def snapshot(self):
        with self.lock:
            return {
                "scope": "process", "uptime_seconds": round(time.monotonic() - self.started, 2),
                "inflight_http": self.inflight, "latency_buckets_ms": list(BUCKETS_MS),
                "requests": [
                    {"group": group, "method": method, "status_class": status,
                     "count": v["count"], "incomplete": v["incomplete"],
                     "duration_sum_ms": round(v["sum_ms"], 2), "cumulative_le": list(v["le_ms"])}
                    for (group, method, status), v in sorted(self.routes.items())
                ], "events": dict(self.events),
                "agent_modes": dict(self.agent_modes), "reported_agent_totals": dict(self.agent_totals),
            }

telemetry = Telemetry()

class RequestTelemetryMiddleware:
    """Pure ASGI middleware: duration includes the entire SSE response, not just headers."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        request_id = uuid.uuid4().hex  # never trust a client-supplied ID
        start = time.monotonic()
        group = route_group(scope.get("path", ""))
        method = scope.get("method")
        method = method if method in METHODS else "OTHER"
        status = 0
        complete = False
        telemetry.begin()
        async def wrapped(message):
            nonlocal status, complete
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = [(k, v) for k, v in message.get("headers", []) if k.lower() != b"x-request-id"]
                message = {**message, "headers": headers + [(b"x-request-id", request_id.encode("ascii"))]}
            await send(message)
            if message["type"] == "http.response.body" and not message.get("more_body", False):
                complete = True
        try:
            return await self.app(scope, receive, wrapped)
        finally:
            elapsed = (time.monotonic() - start) * 1000
            telemetry.finish(group, method, status, elapsed, complete)
            # Only fixed labels and generated identifiers; no user data or credentials.
            LOG.info(json.dumps({"event": "http_request", "request_id": request_id,
                                 "group": group, "method": method, "status": status,
                                 "duration_ms": round(elapsed, 2), "complete": complete}))

def ops_authorized(candidate):
    key = os.getenv("OPS_METRICS_KEY", "")
    return len(key) >= 32 and bool(candidate) and compare_digest(key.encode(), candidate.encode())

class AdmissionRejected(Exception):
    def __init__(self, code, retry_after):
        self.code, self.retry_after = code, retry_after

def positive_int_env(name, default):
    return max(1, int(os.getenv(name, str(default))))

class ChatAdmission:
    """Bound outstanding work globally, reject parallel turns for one user, rate-limit admitted turns.
    Process local; for multi-replica production replace with a shared atomic limiter.
    """
    def __init__(self, clock=time.monotonic, max_users=4096):
        self.clock = clock
        self.max_users = max_users
        self.lock = threading.Lock()
        self.active = set()
        self.history = OrderedDict()

    def acquire(self, user):
        now = self.clock()
        limit = positive_int_env("CHAT_REQUESTS_PER_MINUTE", 30)
        cap = positive_int_env("CHAT_MAX_IN_FLIGHT", 16)
        with self.lock:
            if user in self.active or len(self.active) >= cap:
                raise AdmissionRejected("CHAT_BUSY", 2)
            if user not in self.history and len(self.history) >= self.max_users:
                # Never evict a live rate bucket to accommodate a new identity.
                for old, attempts in list(self.history.items()):
                    if old not in self.active and attempts[-1] <= now - 60:
                        del self.history[old]
                if len(self.history) >= self.max_users:
                    raise AdmissionRejected("CHAT_RATE_LIMITED", 60)
            attempts = self.history.setdefault(user, deque())
            while attempts and attempts[0] <= now - 60:
                attempts.popleft()
            if len(attempts) >= limit:
                raise AdmissionRejected("CHAT_RATE_LIMITED", max(1, math.ceil(60 - now + attempts[0])))
            attempts.append(now)
            self.history.move_to_end(user)
            self.active.add(user)

    def release(self, user):
        with self.lock:
            self.active.discard(user)

    def count(self):
        with self.lock:
            return len(self.active)

chat_admission = ChatAdmission()
