"""Bounded, process-local API observations. Never retain request or response content."""
from collections import Counter, defaultdict, deque
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import ceil
from statistics import mean, median
from threading import Lock
import time
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.services.disease_ml_service import ARTIFACTS_DIR


def duration_summary(values: list[float]) -> dict:
    ordered = sorted(values)
    return {"mean_ms": round(mean(ordered), 2) if ordered else None,
            "p50_ms": round(median(ordered), 2) if ordered else None,
            "p95_ms": round(ordered[ceil(len(ordered) * .95) - 1], 2) if ordered else None}


class PerformanceStore:
    def __init__(self, *, clock=time.monotonic, capacity: int = 10000):
        if capacity < 1:
            raise ValueError("Sample capacity must be positive")
        self.clock = clock
        self.capacity = capacity
        self.started_clock = clock()
        self.started_at = datetime.now(timezone.utc)
        self.worker_id = str(uuid4())
        self.samples = deque()
        self.lock = Lock()
        self.capacity_drops = 0
        self.last_capacity_drop = float('-inf')

    def _expire(self, now):
        while self.samples and self.samples[0][0] < now - 3600:
            self.samples.popleft()

    def record(self, method: str, route: str, status: int, duration_ms: float):
        with self.lock:
            now = self.clock()
            self._expire(now)
            if len(self.samples) >= self.capacity:
                self.last_capacity_drop = self.samples.popleft()[0]
                self.capacity_drops += 1
            self.samples.append((now, method, route, status, max(0.0, duration_ms)))

    def snapshot(self, window_minutes: int) -> dict:
        if not 1 <= window_minutes <= 60:
            raise ValueError("Observation window must be 1 to 60 minutes")
        now = self.clock()
        since = now - window_minutes * 60
        with self.lock:
            self._expire(now)
            rows = [row for row in self.samples if row[0] >= since]
            limited = self.last_capacity_drop >= since
            drops = self.capacity_drops
        observation = max(0.0, min(now - self.started_clock, window_minutes * 60))
        server_errors = sum(row[3] >= 500 for row in rows)
        clients = sum(400 <= row[3] < 500 for row in rows)
        grouped = defaultdict(list)
        for _, method, route, status, duration in rows:
            grouped[(method, route)].append((status, duration))
        endpoints = [{"method": method, "route": route, "requests": len(items),
                      "server_errors": sum(status >= 500 for status, _ in items),
                      **duration_summary([duration for _, duration in items])}
                     for (method, route), items in grouped.items()]
        endpoints.sort(key=lambda item: (-item['requests'], item['route'], item['method']))
        return {"generated_at": datetime.now(timezone.utc), "worker_id": self.worker_id,
                "process_started_at": self.started_at, "uptime_seconds": round(max(0.0, now-self.started_clock), 2),
                "window_minutes": window_minutes, "observation_seconds": round(observation, 2),
                "sample_capacity": self.capacity, "sample_limited": limited, "capacity_drops_since_start": drops,
                "requests": len(rows), "client_errors": clients, "server_errors": server_errors,
                "server_error_percent": round(server_errors/len(rows)*100, 2) if rows else None,
                "requests_per_minute": round(len(rows)/observation*60, 2) if observation >= 1 and not limited else None,
                **duration_summary([row[4] for row in rows]),
                "statuses": [{"key": str(code), "label": f"HTTP {code}", "count": count}
                             for code, count in sorted(Counter(row[3] for row in rows).items())],
                "endpoints": endpoints[:50], "other_endpoint_requests": sum(item['requests'] for item in endpoints[50:]),
                "notes": [
                    "This worker only: in-memory observations reset on restart and do not combine other workers or servers.",
                    "API requests only; health checks, static assets and this monitoring endpoint are excluded. Date and patient filters do not apply.",
                    "Latency measures server elapsed time through the response body, not browser network latency. P95 uses the nearest-rank method.",
                    "Only method, route template, HTTP status, duration and observation time are retained. No bodies, tokens, query strings or patient identifiers are recorded.",
                    "At most 60 minutes and the configured sample capacity are retained. If capacity is reached, counts describe retained samples and request rate is unavailable.",
                ]}


def system_readiness(db, artifacts_dir=ARTIFACTS_DIR) -> dict:
    try:
        db.execute(text('SELECT 1'))
        database = 'available'
    except SQLAlchemyError:
        database = 'unavailable'
    model_name = None
    try:
        metadata = json.loads((artifacts_dir / 'model_metadata.json').read_text(encoding='utf-8'))
        for name in ('disease_model.joblib', 'feature_names.joblib'):
            if sha256((artifacts_dir / name).read_bytes()).hexdigest() != metadata['artifact_sha256'][name]:
                raise ValueError('Artifact mismatch')
        model_name = metadata['selected_model']
        if not isinstance(model_name, str):
            raise ValueError('Invalid model metadata')
        artifacts = 'verified'
    except (OSError, ValueError, KeyError, TypeError):
        artifacts = 'unavailable'
        model_name = None
    return {"database": database, "model_artifacts": artifacts, "model_name": model_name,
            "status": 'available' if database == 'available' and artifacts == 'verified' else 'degraded',
            "note": 'Database connectivity and bundled model artifact checksums only; no prediction or clinical validation is performed.'}
