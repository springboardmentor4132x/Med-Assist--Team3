"""Concurrent assessment acceptance test using synthetic patient accounts.

Run against a server configured with a DISPOSABLE database, never patient data.
Setup honours authentication throttling; measured requests are never retried.
"""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import platform
import time
from urllib.parse import urlparse
from uuid import uuid4

import httpx


SYMPTOMS = [
    {"symptom_id": "cough", "severity": "moderate", "duration_days": 3},
    {"symptom_id": "high_fever", "severity": "mild", "duration_days": 2},
]


def latency_summary(values):
    ordered = sorted(values)
    def percentile(fraction):
        return round(ordered[max(0, math.ceil(len(ordered) * fraction) - 1)], 2) if ordered else None
    return {"count": len(ordered), "p50_ms": percentile(.5), "p95_ms": percentile(.95),
            "max_ms": round(ordered[-1], 2) if ordered else None}


async def run(args):
    parsed = urlparse(args.base_url)
    local = parsed.hostname in {"localhost", "127.0.0.1", "::1"} and parsed.scheme == "http"
    staging = (
        parsed.scheme == "https" and parsed.hostname is not None
        and parsed.hostname.endswith(".vercel.app") and parsed.username is None
        and parsed.password is None and parsed.port is None and parsed.path in {"", "/"}
        and not parsed.query and not parsed.fragment
        and args.staging_origin is not None
        and args.staging_origin.rstrip("/") == args.base_url.rstrip("/")
    )
    if not (local or staging):
        raise SystemExit("Use a local HTTP server, or explicitly allow one HTTPS Vercel preview with --staging-origin.")
    if not args.disposable_database:
        raise SystemExit("Pass --disposable-database only after configuring an isolated QA database.")
    preview_headers = {}
    if staging and os.environ.get("MEDASSIST_PREVIEW_BYPASS_SECRET"):
        preview_headers["x-vercel-protection-bypass"] = os.environ["MEDASSIST_PREVIEW_BYPASS_SECRET"]
    prefix = "qa-load-" + uuid4().hex[:12]
    password = "QA-" + uuid4().hex + "9a"
    tokens = []
    setup_throttles = 0
    limits = httpx.Limits(max_connections=max(args.users) + 5, max_keepalive_connections=max(args.users) + 5)
    async with httpx.AsyncClient(base_url=args.base_url.rstrip("/"), timeout=30, limits=limits,
                                 headers=preview_headers, trust_env=False) as client:
        (await client.get("/health")).raise_for_status()
        for index in range(max(args.users)):
            while True:
                response = await client.post("/api/v1/auth/register", json={
                    "full_name": "Synthetic QA patient", "email": f"{prefix}-{index}@example.com",
                    "password": password, "role": "patient",
                })
                if response.status_code != 429:
                    break
                setup_throttles += 1
                wait = min(60, max(1, int(response.headers.get("retry-after", "60"))))
                print(f"Setup respecting registration throttle: waiting {wait}s", flush=True)
                await asyncio.sleep(wait)
            response.raise_for_status()
            tokens.append(response.json()["access_token"])
        # Exclude lazy model loading and account registration from measured phases.
        (await client.post("/api/v1/predictions/comprehensive", json={"symptoms": ["cough", "high_fever"]})).raise_for_status()
        print(f"Setup complete: {len(tokens)} synthetic patients; model warmed", flush=True)
        phases = []
        for concurrency in args.users:
            samples = []
            failures = []
            completed = 0
            gate = asyncio.Event()

            async def request(step, method, path, session, expected=200, **kwargs):
                start = time.perf_counter()
                status = "transport_error"
                try:
                    response = await session.request(method, path, **kwargs)
                    status = str(response.status_code)
                    if response.status_code != expected:
                        raise AssertionError(f"{step}: expected HTTP {expected}, received {response.status_code}")
                    return response
                finally:
                    samples.append({"step": step, "status": status, "ms": (time.perf_counter() - start) * 1000})

            async def patient(token):
                nonlocal completed
                await gate.wait()
                async with httpx.AsyncClient(base_url=args.base_url.rstrip("/"), timeout=30, trust_env=False,
                    headers={**preview_headers, "Authorization": "Bearer " + token},
                    limits=httpx.Limits(max_connections=2, max_keepalive_connections=2, keepalive_expiry=2)) as virtual_client:
                    for _ in range(args.iterations):
                        try:
                            assessment = (await request("symptom_check", "POST", "/api/v1/symptoms/submit", virtual_client, 201,
                                                        json={"symptoms": SYMPTOMS})).json()
                            prediction = (await request("prediction", "POST", "/api/v1/predictions/comprehensive", virtual_client,
                                                       json={"symptoms": ["cough", "high_fever"]})).json()["classification"]
                            assert prediction["predicted_disease"], "prediction: missing condition"
                            risk = (await request("risk", "POST", "/api/v1/risk/categorize", virtual_client, json={
                                "symptoms": SYMPTOMS, "vitals": {"spo2": 98, "heart_rate": 78, "temperature": 37},
                                "disease_prediction": prediction,
                            })).json()
                            assert risk["assessment_id"], "risk: missing saved assessment"
                            plan = (await request("care_plan", "POST", "/api/v1/recommendations/comprehensive", virtual_client, json={
                                "predicted_disease": prediction["predicted_disease"], "disease_category": prediction["category"],
                                "symptoms": ["cough", "high_fever"], "risk_category": risk["risk_category"],
                            })).json()
                            assert plan["plan_id"], "care_plan: missing saved plan"
                            disease = (await request("disease_report", "POST", "/api/v1/reports/disease-prediction", virtual_client, 201,
                                                     json={"symptom_assessment_id": assessment["assessment_id"]})).json()
                            await request("risk_report", "POST", "/api/v1/reports/risk-assessment", virtual_client, 201,
                                          json={"risk_assessment_id": risk["assessment_id"]})
                            await request("patient_summary", "POST", "/api/v1/reports/patient-summary", virtual_client, 201, json={})
                            pdf = await request("pdf_download", "GET", f"/api/v1/reports/{disease['id']}/download?format=pdf", virtual_client)
                            assert pdf.content.startswith(b"%PDF"), "pdf_download: invalid document"
                            listed = (await request("report_list", "GET", "/api/v1/reports", virtual_client)).json()
                            assert any(item["id"] == disease["id"] for item in listed), "report_list: saved report absent"
                            for step, endpoint, key in [
                                ("disease_analytics", "disease-predictions", "distinct_checks"),
                                ("symptom_trends", "symptom-trends", "valid_checks"),
                                ("healthcare_insights", "healthcare-insights", "care_plans"),
                            ]:
                                result = (await request(step, "GET", "/api/v1/analytics/" + endpoint, virtual_client)).json()
                                assert result[key] > 0, f"{step}: saved data absent"
                            completed += 1
                        except (httpx.HTTPError, AssertionError, KeyError, ValueError) as error:
                            # Never include clinical responses, credentials, or tokens in the output.
                            failures.append({"type": type(error).__name__, "step": samples[-1]["step"] if samples else "start"})

            tasks = [asyncio.create_task(patient(token)) for token in tokens[:concurrency]]
            start = time.perf_counter()
            gate.set()
            await asyncio.gather(*tasks)
            duration = time.perf_counter() - start
            per_step = defaultdict(list)
            for sample in samples:
                per_step[sample["step"]].append(sample["ms"])
            phase = {
                "concurrent_users": concurrency, "iterations_per_user": args.iterations,
                "workflows_expected": concurrency * args.iterations, "workflows_completed": completed,
                "duration_seconds": round(duration, 3), "requests": len(samples),
                "requests_per_second": round(len(samples) / duration, 3),
                "statuses": dict(Counter(item["status"] for item in samples)),
                "latency": latency_summary([item["ms"] for item in samples]),
                "per_step": {key: latency_summary(value) for key, value in per_step.items()},
                "failures": failures, "passed": not failures and completed == concurrency * args.iterations,
            }
            phases.append(phase)
            print(json.dumps({key: phase[key] for key in ("concurrent_users", "workflows_completed", "requests", "duration_seconds", "latency", "passed")}), flush=True)
    result = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "database": args.database_label,
              "runtime": {"python": platform.python_version(), "os": platform.platform(), "logical_cpus": os.cpu_count()},
              "target": "isolated Vercel preview" if staging else "local API process",
              "method": "Closed-loop authenticated synthetic patients, zero think time, warm model, independent HTTP client per user; keep-alive expiry 2s; setup excluded; no measured retries",
              "timeout_seconds": 30, "setup_throttles_respected": setup_throttles, "phases": phases}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return all(phase["passed"] for phase in phases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--staging-origin", help="Exact HTTPS Vercel preview origin backed by an isolated disposable database")
    parser.add_argument("--users", nargs="+", type=int, choices=range(1, 26), default=[10, 25])
    parser.add_argument("--iterations", type=int, choices=range(1, 11), default=3)
    parser.add_argument("--disposable-database", action="store_true")
    parser.add_argument("--database-label", required=True)
    parser.add_argument("--output", type=Path, required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
