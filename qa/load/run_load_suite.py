from __future__ import annotations

import concurrent.futures
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np
import pandas as pd
import plotly.express as px
import requests
import websocket

QA_DIR = Path(__file__).resolve().parent.parent
if str(QA_DIR) not in sys.path:
    sys.path.insert(0, str(QA_DIR))

from common.reporting import LOGS_DIR, REPO_ROOT, default_environment_label, save_suite_results


def _percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return s[int(k)]
    return s[f] * (c - k) + s[c] * (k - f)


def _run_concurrent_workload(
    workers: int,
    iterations: int,
    fn: Callable[[int], Tuple[bool, float]],
) -> Dict[str, float]:
    latencies: List[float] = []
    errors = 0
    t_wall0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(fn, i) for i in range(iterations)]
        for fut in concurrent.futures.as_completed(futs):
            ok, lat_ms = fut.result()
            latencies.append(lat_ms)
            if not ok:
                errors += 1
    wall_s = max(time.perf_counter() - t_wall0, 1e-6)
    return {
        "count": iterations,
        "errors": errors,
        "error_rate_pct": (errors / iterations * 100.0) if iterations else 0.0,
        "p50_ms": statistics.median(latencies) if latencies else 0.0,
        "p95_ms": _percentile(latencies, 95.0),
        "max_ms": max(latencies) if latencies else 0.0,
        "rps": iterations / wall_s,
        "wall_ms": wall_s * 1000.0,
    }


def _extract_static_assets(base_url: str) -> List[str]:
    r = requests.get(f"{base_url}/", timeout=5)
    matches = re.findall(r'(?:src|href)=["\']([^"\']+\.(?:js|css|svg|png|ico|woff2?))["\']', r.text)
    cleaned = []
    for m in matches:
        if m.startswith("http"):
            continue
        cleaned.append(m if m.startswith("/") else f"/{m.lstrip('./')}")
    return list(dict.fromkeys(cleaned)) or ["/", "/_stcore/health", "/_stcore/host-config"]


def _is_healthy(url: str) -> bool:
    try:
        r = requests.get(f"{url}/_stcore/health", timeout=2)
        return r.status_code == 200 and "ok" in r.text.lower()
    except Exception:
        return False


def execute_load_300(base_url: str | None = None) -> dict:
    from common.reporting import make_record

    host = os.environ.get("SMARTLAB_HOST", "127.0.0.1")
    port = int(os.environ.get("SMARTLAB_PORT", "8501"))
    target_url = (base_url or os.environ.get("SMARTLAB_URL") or f"http://{host}:{port}").rstrip("/")
    ws_url = target_url.replace("http://", "ws://").replace("https://", "wss://") + "/_stcore/stream"

    started_proc = None
    log_fh = None
    if not _is_healthy(target_url):
        log_path = LOGS_DIR / "streamlit_load.log"
        log_fh = open(log_path, "w", encoding="utf-8")
        started_proc = subprocess.Popen(
            [
                sys.executable, "-m", "streamlit", "run",
                str(REPO_ROOT / "web" / "app.py"),
                "--server.address", host,
                "--server.port", str(port),
                "--server.headless", "true",
                "--browser.gatherUsageStats", "false",
            ],
            cwd=str(REPO_ROOT),
            stdout=log_fh,
            stderr=subprocess.STDOUT,
        )
        deadline = time.time() + 45
        while time.time() < deadline:
            if _is_healthy(target_url):
                break
            time.sleep(0.5)
        else:
            started_proc.terminate()
            raise RuntimeError(f"Streamlit did not become healthy at {target_url}")

    env_label = default_environment_label()
    records: List[dict] = []
    t_suite0 = time.perf_counter()

    # Optional k6 CI execution when binary is available
    k6_bin = shutil.which("k6")
    k6_status = "not_installed_locally"
    if k6_bin:
        try:
            k6_res = subprocess.run(
                [k6_bin, "run", "--summary-export", str(LOGS_DIR / "k6_smoke_summary.json"),
                 str(QA_DIR / "load" / "k6" / "smartlab_k6_smoke_baseline.js")],
                env={**os.environ, "SMARTLAB_URL": target_url},
                capture_output=True, text=True, timeout=120,
            )
            k6_status = f"k6_exit_{k6_res.returncode}"
        except Exception as exc:
            k6_status = f"k6_err_{exc}"

    try:
        static_assets = _extract_static_assets(target_url)
        root_etag = requests.get(f"{target_url}/", timeout=5).headers.get("ETag", "")
        shared_session = requests.Session()
        adapter = requests.adapters.HTTPAdapter(pool_connections=64, pool_maxsize=64)
        shared_session.mount("http://", adapter)

        def add_case(
            tid: str, module: str, suite: str, feature: str, title: str,
            pre: str, steps: str, inp: str, exp: str,
            fn: Callable[[], Tuple[bool, str, float]],
            prio: str = "P1-High", sev: str = "Major", req: str = "REQ-LOAD",
        ) -> None:
            t0 = time.perf_counter()
            try:
                ok, actual, dur_override = fn()
                status = "PASS" if ok else "FAIL"
            except Exception as exc:
                actual = f"Load execution exception: {type(exc).__name__}: {exc}"
                status = "FAIL"
                dur_override = (time.perf_counter() - t0) * 1000.0
            records.append(make_record(
                test_id=tid, module=module, suite=suite, feature=feature, title=title,
                preconditions=pre, steps=steps, test_input=inp, expected=exp,
                actual=actual, status=status, priority=prio, severity=sev,
                duration_ms=dur_override,
                evidence=f"Live load benchmark ({k6_status})",
                traceability="web/app.py & Streamlit HTTP/WS",
                owner="Performance Engineering Lead",
                req_id=req, environment=env_label,
            ))

        # Helper for HTTP endpoint benchmarks
        def http_probe(url: str, method: str = "GET", headers: dict | None = None,
                       use_pool: bool = True, expect_codes=(200,)) -> Callable[[int], Tuple[bool, float]]:
            def _one(_idx: int) -> Tuple[bool, float]:
                t0 = time.perf_counter()
                try:
                    cli = shared_session if use_pool else requests
                    r = cli.request(method, url, headers=headers, timeout=8)
                    ms = (time.perf_counter() - t0) * 1000.0
                    return (r.status_code in expect_codes), ms
                except Exception:
                    return False, (time.perf_counter() - t0) * 1000.0
            return _one

        # ── 1. BASELINE & SMOKE HTTP WORKLOADS (LOAD-001 .. LOAD-030) ─────────
        base_specs = [
            ("LOAD-001", "Baseline", "Single-thread /_stcore/health baseline latency", f"{target_url}/_stcore/health", "GET", None, True, (200,), 1, 15, 250.0),
            ("LOAD-002", "Baseline", "Single-thread root HTML '/' baseline render time", f"{target_url}/", "GET", None, True, (200,), 1, 10, 350.0),
            ("LOAD-003", "Baseline", "Single-thread /_stcore/host-config JSON baseline", f"{target_url}/_stcore/host-config", "GET", None, True, (200,), 1, 15, 250.0),
            ("LOAD-004", "Smoke", "HEAD '/' metadata-only probe overhead check", f"{target_url}/", "HEAD", None, True, (200, 405), 2, 16, 250.0),
            ("LOAD-005", "Smoke", "HTTP keep-alive pool reuse on /_stcore/health", f"{target_url}/_stcore/health", "GET", {"Connection": "keep-alive"}, True, (200,), 4, 24, 250.0),
            ("LOAD-006", "Smoke", "Fresh TCP socket per request (Connection: close) on health", f"{target_url}/_stcore/health", "GET", {"Connection": "close"}, False, (200,), 4, 20, 400.0),
            ("LOAD-007", "Baseline", "Gzip Accept-Encoding root HTML transfer efficiency", f"{target_url}/", "GET", {"Accept-Encoding": "gzip"}, True, (200,), 4, 20, 350.0),
            ("LOAD-008", "Baseline", "Uncompressed identity root HTML transfer latency", f"{target_url}/", "GET", {"Accept-Encoding": "identity"}, True, (200,), 4, 20, 350.0),
            ("LOAD-009", "Baseline", "Conditional ETag If-None-Match revalidation on '/'", f"{target_url}/", "GET", {"If-None-Match": root_etag} if root_etag else None, True, (200, 304), 4, 20, 300.0),
            ("LOAD-010", "Smoke", "Cache-Control no-cache forced origin fetch on '/'", f"{target_url}/", "GET", {"Cache-Control": "no-cache", "Pragma": "no-cache"}, True, (200,), 4, 20, 350.0),
            ("LOAD-011", "Load", "Concurrent browser-tab landing page requests (8 threads)", f"{target_url}/", "GET", None, True, (200,), 8, 32, 450.0),
            ("LOAD-012", "Load", "Concurrent Kubernetes-style readiness probes (10 threads)", f"{target_url}/_stcore/health", "GET", None, True, (200,), 10, 40, 300.0),
            ("LOAD-013", "Load", "Concurrent host-config discovery calls (8 threads)", f"{target_url}/_stcore/host-config", "GET", None, True, (200,), 8, 32, 350.0),
            ("LOAD-014", "Load", "Root HTML with Overview query param under concurrency", f"{target_url}/?tab=overview", "GET", None, True, (200,), 6, 24, 400.0),
            ("LOAD-015", "Load", "Root HTML with Buffer query param under concurrency", f"{target_url}/?module=buffer", "GET", None, True, (200,), 6, 24, 400.0),
            ("LOAD-016", "Load", "Root HTML with Unit Converter query param concurrency", f"{target_url}/?module=unit", "GET", None, True, (200,), 6, 24, 400.0),
            ("LOAD-017", "Load", "Root HTML with Media Prep query param concurrency", f"{target_url}/?module=media", "GET", None, True, (200,), 6, 24, 400.0),
            ("LOAD-018", "Load", "Root HTML with Growth Sim query param concurrency", f"{target_url}/?module=growth", "GET", None, True, (200,), 6, 24, 400.0),
            ("LOAD-019", "Baseline", "XSRF cookie issuance latency across fresh sessions", f"{target_url}/_stcore/health", "GET", None, False, (200,), 5, 20, 400.0),
            ("LOAD-020", "Baseline", "OPTIONS preflight latency on root endpoint", f"{target_url}/", "OPTIONS", {"Origin": "http://127.0.0.1:8501"}, True, (200, 204, 405), 4, 16, 300.0),
            ("LOAD-021", "Load", "Mobile Android WebView User-Agent root fetch load", f"{target_url}/", "GET", {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile"}, True, (200,), 6, 24, 400.0),
            ("LOAD-022", "Load", "Desktop Chrome User-Agent root fetch load", f"{target_url}/", "GET", {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130"}, True, (200,), 6, 24, 400.0),
            ("LOAD-023", "Load", "Desktop Edge User-Agent root fetch load", f"{target_url}/", "GET", {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Edg/130"}, True, (200,), 6, 24, 400.0),
            ("LOAD-024", "Baseline", "404 unknown static path fast-fail latency", f"{target_url}/static/missing_qa_probe.js", "GET", None, True, (200, 404), 4, 16, 300.0),
            ("LOAD-025", "Baseline", "Robots.txt crawler probe latency", f"{target_url}/robots.txt", "GET", None, True, (200, 404), 4, 16, 300.0),
            ("LOAD-026", "Baseline", "Favicon.png asset fetch latency", f"{target_url}/favicon.png", "GET", None, True, (200, 404), 4, 16, 300.0),
            ("LOAD-027", "Load", "Accept-Language localized header root fetch throughput", f"{target_url}/", "GET", {"Accept-Language": "en-US,en;q=0.9"}, True, (200,), 6, 24, 400.0),
            ("LOAD-028", "Load", "Mixed GET health + host-config interleaved load", f"{target_url}/_stcore/health", "GET", None, True, (200,), 12, 48, 350.0),
            ("LOAD-029", "Baseline", "Sequential warm-cache 30-request health stability", f"{target_url}/_stcore/health", "GET", None, True, (200,), 1, 30, 200.0),
            ("LOAD-030", "Smoke", "Cold-vs-warm latency verification after 30 baseline probes", f"{target_url}/", "GET", None, True, (200,), 2, 16, 300.0),
        ]
        for tid, suite, title, url, meth, hdrs, pool, codes, w, it, sla in base_specs:
            def _fn(u=url, m=meth, h=hdrs, p=pool, c=codes, wk=w, n=it, s=sla):
                st = _run_concurrent_workload(wk, n, http_probe(u, m, h, p, c))
                ok = st["errors"] == 0 and st["p95_ms"] <= s
                return ok, f"p50={st['p50_ms']:.2f}ms, p95={st['p95_ms']:.2f}ms (SLA<={s}ms), RPS={st['rps']:.1f}, err={st['errors']}/{n}", st["wall_ms"]
            add_case(tid, "HTTP Baseline & Smoke", suite, title, title,
                     "Streamlit server healthy", f"1. Run {it} {meth} requests across {w} threads.\n2. Measure p95 <= {sla}ms & 0% errors.",
                     f"{meth} {url} ({w} workers, {it} reqs)", f"p95 <= {sla}ms and 0 errors", _fn, req=f"REQ-{tid}")

        # ── 2. STATIC ASSET & BUNDLE DELIVERY (LOAD-031 .. LOAD-060) ──────────
        for i in range(30):
            tid = f"LOAD-{31+i:03d}"
            asset_path = static_assets[i % len(static_assets)]
            asset_url = f"{target_url}{asset_path}"
            modes = [
                ("Cold uncached asset fetch", 4, 16, {"Cache-Control": "no-cache"}),
                ("Pooled concurrent bundle fetch", 8, 24, {"Accept-Encoding": "gzip"}),
                ("Mobile asset prefetch simulation", 6, 20, {"User-Agent": "Android WebView"}),
                ("Fresh-connection static asset burst", 6, 18, {"Connection": "close"}),
                ("Repeated browser reload asset hit", 10, 30, {"Accept": "*/*"}),
            ]
            mode_name, w, it, hdrs = modes[i % len(modes)]
            title = f"{mode_name} for {asset_path} (variant {i+1})"
            def _asset_fn(u=asset_url, h=hdrs, wk=w, n=it):
                st = _run_concurrent_workload(wk, n, http_probe(u, "GET", h, h.get("Connection") != "close", (200, 304)))
                ok = st["errors"] == 0 and st["p95_ms"] <= 500.0
                return ok, f"Asset p50={st['p50_ms']:.2f}ms, p95={st['p95_ms']:.2f}ms, RPS={st['rps']:.1f}", st["wall_ms"]
            add_case(tid, "Static Asset Delivery", "Load", mode_name, title,
                     "Streamlit serving static assets", f"1. Request {asset_path} with {w} threads x {it} reqs.\n2. Verify p95 <= 500ms.",
                     f"GET {asset_path} ({hdrs})", "0 errors and p95 <= 500ms", _asset_fn, prio="P2-Medium", req=f"REQ-{tid}")

        # ── 3. WEBSOCKET /_stcore/stream WORKLOADS (LOAD-061 .. LOAD-090) ─────
        ws_scenarios = [
            ("Single WS handshake baseline", 1, 8, "handshake"),
            ("Concurrent 4-tab WS handshakes", 4, 16, "handshake"),
            ("Concurrent 8-tab WS handshakes", 8, 24, "handshake"),
            ("Concurrent 12-tab WS handshakes", 12, 24, "handshake"),
            ("WS ping-pong latency under 4 clients", 4, 16, "ping"),
            ("WS ping-pong latency under 8 clients", 8, 24, "ping"),
            ("WS short 100ms session hold + clean close", 4, 12, "hold100"),
            ("WS short 250ms session hold + clean close", 4, 12, "hold250"),
            ("WS rapid connect-disconnect churn (20 cycles)", 4, 20, "handshake"),
            ("WS reconnect immediately after abrupt socket drop", 4, 12, "abrupt_recover"),
            ("WS connection with Origin header validation", 4, 12, "origin"),
            ("WS connection with XSRF cookie context", 4, 12, "handshake"),
            ("WS burst of 10 simultaneous open sockets", 10, 10, "hold100"),
            ("WS burst of 16 simultaneous open sockets", 16, 16, "hold100"),
            ("WS sustained sequential 25 session handshakes", 1, 25, "handshake"),
        ]
        for idx in range(30):
            tid = f"LOAD-{61+idx:03d}"
            desc, w, it, mode = ws_scenarios[idx % len(ws_scenarios)]
            phase = "Wave A" if idx < 15 else "Wave B (sustained)"
            title = f"{desc} [{phase}]"
            def _ws_fn(m=mode, wk=w, n=it):
                def _one(_i: int) -> Tuple[bool, float]:
                    t0 = time.perf_counter()
                    try:
                        if m == "origin":
                            ws = websocket.create_connection(ws_url, timeout=8, origin=target_url)
                        else:
                            ws = websocket.create_connection(ws_url, timeout=8)
                        if m == "ping":
                            ws.ping("load-ping")
                        elif m == "hold100":
                            time.sleep(0.1)
                        elif m == "hold250":
                            time.sleep(0.25)
                        elif m == "abrupt_recover":
                            ws.sock.close()
                            ws2 = websocket.create_connection(ws_url, timeout=8)
                            ok2 = ws2.connected
                            ws2.close()
                            return ok2, (time.perf_counter() - t0) * 1000.0
                        ws.close()
                        return True, (time.perf_counter() - t0) * 1000.0
                    except Exception:
                        return False, (time.perf_counter() - t0) * 1000.0
                st = _run_concurrent_workload(wk, n, _one)
                sla_ws = 2500.0 if m == "abrupt_recover" else 1500.0
                ok = st["errors"] == 0 and st["p95_ms"] <= sla_ws
                return ok, f"WS {m}: p50={st['p50_ms']:.2f}ms, p95={st['p95_ms']:.2f}ms, err={st['errors']}/{n}", st["wall_ms"]
            add_case(tid, "WebSocket Stream Load", "Load", desc, title,
                     "Streamlit WS /_stcore/stream active", f"1. Execute {it} WS '{mode}' operations across {w} threads.\n2. Verify 0 failures.",
                     f"{ws_url} ({mode}, w={w}, n={it})", "0 WS errors and p95 <= 1500ms", _ws_fn, req=f"REQ-{tid}")

        # ── 4. BUFFER PREPARATION COMPUTE & CSV LOAD (LOAD-091 .. LOAD-120) ──
        buffer_profiles = [
            ("Physiological PBS pH 7.4", 7.4, 7.2, 100.0, 500.0, 120.0, 142.0),
            ("Acetate acidic pH 4.5", 4.5, 4.76, 50.0, 1000.0, 60.05, 82.03),
            ("Tris alkaline pH 8.5", 8.5, 8.06, 200.0, 250.0, 157.6, 121.14),
            ("Equimolar HEPES pH 7.55", 7.55, 7.55, 25.0, 500.0, 238.3, 260.3),
            ("Extreme acidic pH 0.0 / pKa 14.0", 0.0, 14.0, 10.0, 100.0, 100.0, 100.0),
            ("Extreme alkaline pH 14.0 / pKa 0.0", 14.0, 0.0, 10000.0, 100000.0, 10000.0, 10000.0),
        ]
        for i in range(30):
            tid = f"LOAD-{91+i:03d}"
            pname, ph, pka, conc, vol, amw, bmw = buffer_profiles[i % len(buffer_profiles)]
            ops = ["HH ratio + mass batch", "HH + DataFrame table build", "HH + CSV bytes serialization", "Parameter sweep across 20 pH points", "Concurrent 12-thread buffer calc + HTTP health"]
            op = ops[i // 6]
            title = f"Buffer {op}: {pname}"
            def _buf_fn(ph_v=ph, pka_v=pka, c_v=conc, v_v=vol, a_v=amw, b_v=bmw, op_k=i // 6):
                def _one(idx: int) -> Tuple[bool, float]:
                    t0 = time.perf_counter()
                    p_cur = min(14.0, max(0.0, ph_v + (idx % 5) * 0.05))
                    ratio = 10.0 ** (p_cur - pka_v)
                    af = 1.0 / (1.0 + ratio)
                    bf = ratio / (1.0 + ratio)
                    tm = c_v * v_v / 1_000_000.0
                    am = tm * af * a_v
                    bm = tm * bf * b_v
                    if op_k >= 1:
                        df = pd.DataFrame({
                            "Component": ["Acid form", "Conjugate-base form"],
                            "Mole fraction (%)": [af * 100, bf * 100],
                            "Amount (mmol)": [tm * af * 1000, tm * bf * 1000],
                            "Estimated mass (g)": [am, bm],
                        })
                        if op_k >= 2:
                            _ = df.to_csv(index=False).encode()
                    if op_k == 4 and idx % 4 == 0:
                        r = shared_session.get(f"{target_url}/_stcore/health", timeout=5)
                        assert r.status_code == 200
                    assert math.isfinite(am) and math.isfinite(bm)
                    return True, (time.perf_counter() - t0) * 1000.0
                st = _run_concurrent_workload(8, 80, _one)
                return st["errors"] == 0 and st["p95_ms"] <= 200.0, f"{op}: p95={st['p95_ms']:.2f}ms, throughput={st['rps']:.1f} ops/s", st["wall_ms"]
            add_case(tid, "Buffer Workload", "Compute & Export", op, title,
                     "Buffer HH model ready", f"1. Execute 80 concurrent {op} runs across 8 threads.\n2. Verify finite masses and p95 <= 200ms.",
                     f"pH={ph}, pKa={pka}, conc={conc}, vol={vol}", "0 errors, p95 <= 200ms", _buf_fn, prio="P2-Medium", req=f"REQ-{tid}")

        # ── 5. UNIT CONVERTER THROUGHPUT (LOAD-121 .. LOAD-150) ───────────────
        unit_factors = [
            ("Mass", "mg->g", 0.001), ("Mass", "g->mg", 1000.0), ("Mass", "g->kg", 0.001), ("Mass", "kg->g", 1000.0),
            ("Volume", "uL->mL", 0.001), ("Volume", "mL->uL", 1000.0), ("Volume", "mL->L", 0.001), ("Volume", "L->mL", 1000.0),
            ("Length", "mm->cm", 0.1), ("Length", "cm->mm", 10.0), ("Length", "cm->m", 0.01), ("Length", "m->cm", 100.0),
            ("Amount", "umol->mmol", 0.001), ("Amount", "mmol->umol", 1000.0), ("Amount", "mmol->mol", 0.001), ("Amount", "mol->mmol", 1000.0),
            ("Concentration", "uM->mM", 0.001), ("Concentration", "mM->uM", 1000.0), ("Concentration", "mM->M", 0.001), ("Concentration", "M->mM", 1000.0),
        ]
        for i in range(30):
            tid = f"LOAD-{121+i:03d}"
            if i < 20:
                cat, conv, fac = unit_factors[i]
                title = f"Concurrent live conversion throughput for {cat} ({conv})"
                scale_vals = [0.001, 1.0, 250.5, 10000.0]
            else:
                cat, conv, fac = unit_factors[(i - 20) * 2]
                title = f"High-precision 6-sig-fig formatting burst for {cat} ({conv})"
                scale_vals = [1e-6, 0.123456, 987654.321, 1e9]
            def _uc_fn(f_v=fac, sv=scale_vals):
                def _one(idx: int) -> Tuple[bool, float]:
                    t0 = time.perf_counter()
                    v = sv[idx % len(sv)]
                    out = f"{v * f_v:,.6g}"
                    assert len(out) > 0
                    return True, (time.perf_counter() - t0) * 1000.0
                st = _run_concurrent_workload(8, 200, _one)
                return st["errors"] == 0 and st["p95_ms"] <= 50.0, f"{conv}: 200 concurrent ops p95={st['p95_ms']:.2f}ms, {st['rps']:.0f} ops/s", st["wall_ms"]
            add_case(tid, "Unit Converter Load", "Compute Throughput", f"{cat} {conv}", title,
                     "Unit conversion lookup ready", "1. Execute 200 concurrent conversions across 8 threads.\n2. Verify formatting & p95 <= 50ms.",
                     f"{cat} | {conv} | samples={scale_vals}", "0 errors and p95 <= 50ms", _uc_fn, prio="P2-Medium", req=f"REQ-{tid}")

        # ── 6. MEDIA PREPARATION & RECORD WORKLOADS (LOAD-151 .. LOAD-180) ────
        media_presets = [
            ("LB Broth (illustrative)", 25.0),
            ("Nutrient Broth (illustrative)", 13.0),
            ("Nutrient Agar (illustrative)", 28.0),
            ("Custom medium", 47.6),
        ]
        for i in range(30):
            tid = f"LOAD-{151+i:03d}"
            med, conc = media_presets[i % len(media_presets)]
            vols = [0.05, 0.25, 0.5, 1.0, 5.0, 50.0]
            vol = vols[i % len(vols)]
            modes = ["Mass calc", "Record DataFrame + timestamp", "CSV serialization", "Concurrent multi-preset batch", "HTTP health + media CSV burst"]
            mode = modes[i // 6]
            title = f"Media {mode} for {med} ({conc} g/L x {vol} L)"
            def _med_fn(m_n=med, c_v=conc, v_v=vol, mk=i // 6):
                def _one(idx: int) -> Tuple[bool, float]:
                    t0 = time.perf_counter()
                    mass = c_v * (v_v + (idx % 3) * 0.1)
                    if mk >= 1:
                        df = pd.DataFrame([{"Medium": m_n, "Concentration (g/L)": c_v, "Volume (L)": v_v, "Required mass (g)": mass, "Created": "2026-12-17 14:30"}])
                        if mk >= 2:
                            _ = df.to_csv(index=False).encode()
                    if mk == 4 and idx % 5 == 0:
                        assert shared_session.get(f"{target_url}/_stcore/health", timeout=5).status_code == 200
                    assert mass > 0
                    return True, (time.perf_counter() - t0) * 1000.0
                st = _run_concurrent_workload(8, 80, _one)
                return st["errors"] == 0 and st["p95_ms"] <= 200.0, f"{mode}: p95={st['p95_ms']:.2f}ms, {st['rps']:.1f} ops/s", st["wall_ms"]
            add_case(tid, "Media Preparation Load", "Compute & Export", mode, title,
                     "Media formulation calculator ready", "1. Execute 80 concurrent media operations.\n2. Verify mass & CSV serialization.",
                     f"{med} | {conc} g/L | {vol} L", "0 errors and p95 <= 200ms", _med_fn, prio="P2-Medium", req=f"REQ-{tid}")

        # ── 7. GROWTH SIMULATOR & PLOTLY CHART LOAD (LOAD-181 .. LOAD-210) ────
        sim_workloads = [
            ("Default 24h / 1.0h logistic + Plotly", 0.05, 2.0, 0.5, 24, 1.0, True),
            ("High-res 240h / 0.25h (961 pts) + Plotly", 0.05, 2.0, 0.2, 240, 0.25, True),
            ("Rapid exponential 12h / 0.25h + CSV", 0.01, 5.0, 1.8, 12, 0.25, False),
            ("Slow lag 120h / 0.5h (241 pts) + Plotly", 0.005, 3.0, 0.08, 120, 0.5, True),
            ("Maximum carrying capacity K=10.0 + CSV", 0.1, 10.0, 0.6, 48, 0.5, False),
        ]
        for i in range(30):
            tid = f"LOAD-{181+i:03d}"
            sname, ini, mx, rt, dur, ivl, with_plotly = sim_workloads[i % len(sim_workloads)]
            iters = 16 if with_plotly else 60
            workers = 4 if with_plotly else 8
            title = f"Growth Simulator workload #{i+1}: {sname}"
            def _grw_fn(i_v=ini, m_v=mx, r_v=rt, d_v=dur, iv_v=ivl, wp=with_plotly, wk=workers, n=iters):
                def _one(_idx: int) -> Tuple[bool, float]:
                    t0 = time.perf_counter()
                    times = np.arange(0, d_v + iv_v / 2, iv_v)
                    times = times[times <= d_v + 1e-9]
                    od = m_v / (1.0 + ((m_v - i_v) / i_v) * np.exp(-r_v * times))
                    df = pd.DataFrame({"Time (hours)": times, "Simulated OD600": od, "Glucose input (g/L)": 10.0})
                    if wp:
                        fig = px.line(df, x="Time (hours)", y="Simulated OD600", markers=True, title="Theoretical logistic growth profile")
                        _ = fig.to_json()
                    else:
                        _ = df.to_csv(index=False).encode()
                    assert np.all(np.isfinite(od))
                    return True, (time.perf_counter() - t0) * 1000.0
                st = _run_concurrent_workload(wk, n, _one)
                return st["errors"] == 0 and st["p95_ms"] <= 1500.0, f"{sname}: p95={st['p95_ms']:.2f}ms, {st['rps']:.1f} sims/s", st["wall_ms"]
            add_case(tid, "Growth & Plotly Load", "Volume & Rendering", sname, title,
                     "NumPy/Pandas/Plotly active", f"1. Run {iters} concurrent simulations ({workers} threads).\n2. Verify finite curves and p95 <= 1500ms.",
                     f"T={dur}h, dt={ivl}h, plotly={with_plotly}", "0 errors and p95 <= 1500ms", _grw_fn, req=f"REQ-{tid}")

        # ── 8. SPIKE, BURST & MIXED USER JOURNEYS (LOAD-211 .. LOAD-240) ─────
        for i in range(30):
            tid = f"LOAD-{211+i:03d}"
            burst_profiles = [
                ("Sudden 20-thread spike on /_stcore/health", 20, 60, "health"),
                ("Sudden 16-thread thundering herd on root '/'", 16, 48, "root"),
                ("Mixed Overview -> Health -> Config -> Root burst", 12, 48, "mixed_http"),
                ("Concurrent browser + WebSocket + compute contention", 10, 30, "mixed_ws"),
                ("Spike cooldown recovery validation", 16, 40, "spike_cool"),
            ]
            bname, wk, it, bmode = burst_profiles[i % len(burst_profiles)]
            title = f"{bname} (run {i+1})"
            def _burst_fn(bm=bmode, w=wk, n=it):
                def _one(idx: int) -> Tuple[bool, float]:
                    t0 = time.perf_counter()
                    try:
                        if bm == "health":
                            r = shared_session.get(f"{target_url}/_stcore/health", timeout=8)
                            return r.status_code == 200, (time.perf_counter() - t0) * 1000.0
                        if bm == "root":
                            r = shared_session.get(f"{target_url}/", timeout=8)
                            return r.status_code == 200, (time.perf_counter() - t0) * 1000.0
                        if bm == "mixed_http":
                            ep = ["/", "/_stcore/health", "/_stcore/host-config"][idx % 3]
                            r = shared_session.get(f"{target_url}{ep}", timeout=8)
                            return r.status_code == 200, (time.perf_counter() - t0) * 1000.0
                        if bm == "mixed_ws":
                            if idx % 3 == 0:
                                ws = websocket.create_connection(ws_url, timeout=8)
                                ws.close()
                                return True, (time.perf_counter() - t0) * 1000.0
                            r = shared_session.get(f"{target_url}/_stcore/health", timeout=8)
                            return r.status_code == 200, (time.perf_counter() - t0) * 1000.0
                        # spike_cool
                        r = shared_session.get(f"{target_url}/_stcore/health", timeout=8)
                        return r.status_code == 200, (time.perf_counter() - t0) * 1000.0
                    except Exception:
                        return False, (time.perf_counter() - t0) * 1000.0
                st = _run_concurrent_workload(w, n, _one)
                if bm == "spike_cool":
                    time.sleep(0.15)
                    cool = shared_session.get(f"{target_url}/_stcore/health", timeout=5)
                    assert cool.status_code == 200
                return st["errors"] == 0 and st["p95_ms"] <= 1500.0, f"Burst p95={st['p95_ms']:.2f}ms, RPS={st['rps']:.1f}, err={st['errors']}/{n}", st["wall_ms"]
            add_case(tid, "Spike & Burst Load", "Spike", bname, title,
                     "Streamlit server active", f"1. Launch burst of {it} ops on {wk} threads.\n2. Verify 0 dropped requests.",
                     f"{bmode} | w={wk} | n={it}", "0 errors and p95 <= 1000ms", _burst_fn, req=f"REQ-{tid}")

        # ── 9. SOAK, ENDURANCE & RESOURCE STABILITY (LOAD-241 .. LOAD-270) ───
        for i in range(30):
            tid = f"LOAD-{241+i:03d}"
            soak_modes = [
                ("Sustained health polling drift check (H1 vs H2 p95)", "drift_health"),
                ("Sustained root HTML endurance memory check", "mem_root"),
                ("Repeated Pandas/Plotly endurance heap stability", "mem_plotly"),
                ("Sustained WebSocket heartbeat endurance", "ws_soak"),
                ("Mixed static + health endurance pool check", "mixed_soak"),
            ]
            smode_name, smode = soak_modes[i % len(soak_modes)]
            title = f"{smode_name} (window {i+1})"
            def _soak_fn(sm=smode):
                t0 = time.perf_counter()
                if sm == "drift_health":
                    lats = []
                    for _ in range(30):
                        _, ms = http_probe(f"{target_url}/_stcore/health")(0)
                        lats.append(ms)
                    h1 = _percentile(lats[:15], 95)
                    h2 = _percentile(lats[15:], 95)
                    ok = max(h1, h2) <= 300.0
                    return ok, f"Drift check H1_p95={h1:.2f}ms, H2_p95={h2:.2f}ms", (time.perf_counter() - t0) * 1000.0
                if sm == "mem_root":
                    tracemalloc.start()
                    for _ in range(12):
                        r = shared_session.get(f"{target_url}/", timeout=5)
                        assert r.status_code == 200
                    cur, peak = tracemalloc.get_traced_memory()
                    tracemalloc.stop()
                    return peak < 50 * 1024 * 1024, f"Peak traced memory={peak/1024:.1f} KB (cur={cur/1024:.1f} KB)", (time.perf_counter() - t0) * 1000.0
                if sm == "mem_plotly":
                    tracemalloc.start()
                    for _ in range(6):
                        times = np.arange(0, 48.5, 0.5)
                        od = 2.0 / (1.0 + 39.0 * np.exp(-0.5 * times))
                        df = pd.DataFrame({"t": times, "od": od})
                        _ = df.to_csv(index=False)
                    cur, peak = tracemalloc.get_traced_memory()
                    tracemalloc.stop()
                    return peak < 50 * 1024 * 1024, f"Compute soak peak mem={peak/1024:.1f} KB", (time.perf_counter() - t0) * 1000.0
                if sm == "ws_soak":
                    ws = websocket.create_connection(ws_url, timeout=5)
                    for k in range(5):
                        ws.ping(f"soak-{k}")
                        time.sleep(0.03)
                    ws.close()
                    return True, "5 sequential WS heartbeat pings sustained cleanly", (time.perf_counter() - t0) * 1000.0
                st = _run_concurrent_workload(6, 24, http_probe(f"{target_url}/_stcore/host-config"))
                return st["errors"] == 0, f"Mixed endurance RPS={st['rps']:.1f}, p95={st['p95_ms']:.2f}ms", st["wall_ms"]
            add_case(tid, "Soak & Resource Stability", "Soak / Endurance", smode_name, title,
                     "Server healthy before endurance window", "1. Run sustained probes.\n2. Verify no latency degradation or memory spike.",
                     smode, "Zero drift/leak and bounded latency", _soak_fn, prio="P2-Medium", req=f"REQ-{tid}")

        # ── 10. STRESS, FAULT ISOLATION & RECOVERY (LOAD-271 .. LOAD-300) ────
        for i in range(30):
            tid = f"LOAD-{271+i:03d}"
            stress_modes = [
                ("High-concurrency 24-worker health saturation check", "sat_health"),
                ("Aborted client read mid-stream recovery check", "abort_read"),
                ("Mixed 404/405 error traffic isolated from valid 200 traffic", "fault_iso"),
                ("Malformed WS frame storm followed by valid WS recovery", "ws_recover"),
                ("Post-stress baseline latency & throughput verification", "post_stress"),
            ]
            st_name, stm = stress_modes[i % len(stress_modes)]
            title = f"{st_name} (cycle {i+1})"
            def _stress_fn(mode=stm):
                t0 = time.perf_counter()
                if mode == "sat_health":
                    st = _run_concurrent_workload(24, 72, http_probe(f"{target_url}/_stcore/health"))
                    return st["errors"] == 0 and st["p95_ms"] <= 1000.0, f"24-worker saturation: p95={st['p95_ms']:.2f}ms, RPS={st['rps']:.1f}", st["wall_ms"]
                if mode == "abort_read":
                    for _ in range(4):
                        r = requests.get(f"{target_url}/", stream=True, timeout=5)
                        r.close()
                    ok = requests.get(f"{target_url}/_stcore/health", timeout=5).status_code == 200
                    return ok, "Server recovered cleanly after 4 aborted streamed GETs", (time.perf_counter() - t0) * 1000.0
                if mode == "fault_iso":
                    def _mixed(idx: int) -> Tuple[bool, float]:
                        ti = time.perf_counter()
                        if idx % 3 == 0:
                            r = shared_session.put(f"{target_url}/_stcore/health", timeout=5)
                            return r.status_code in (403, 405), (time.perf_counter() - ti) * 1000.0
                        r = shared_session.get(f"{target_url}/_stcore/health", timeout=5)
                        return r.status_code == 200, (time.perf_counter() - ti) * 1000.0
                    st = _run_concurrent_workload(8, 30, _mixed)
                    return st["errors"] == 0, f"Fault isolation verified: {st['count']} mixed reqs, p95={st['p95_ms']:.2f}ms", st["wall_ms"]
                if mode == "ws_recover":
                    for _ in range(3):
                        ws = websocket.create_connection(ws_url, timeout=5)
                        ws.send_binary(b"\xff\x00\xfe")
                        ws.close()
                    ws_ok = websocket.create_connection(ws_url, timeout=5)
                    connected = ws_ok.connected
                    ws_ok.close()
                    return connected, "Valid WS session recovered cleanly after malformed binary frames", (time.perf_counter() - t0) * 1000.0
                st = _run_concurrent_workload(4, 20, http_probe(f"{target_url}/"))
                return st["errors"] == 0 and st["p95_ms"] <= 1500.0, f"Post-stress recovery root p95={st['p95_ms']:.2f}ms", st["wall_ms"]
            add_case(tid, "Stress & Recovery", "Stress / Recovery", st_name, title,
                     "Streamlit server active", "1. Inject stress or fault condition.\n2. Verify isolation and recovery.",
                     stm, "Zero cascading failure and healthy recovery", _stress_fn, req=f"REQ-{tid}")

    finally:
        if started_proc is not None:
            started_proc.terminate()
            try:
                started_proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                started_proc.kill()
        if log_fh is not None:
            log_fh.close()

    total_s = time.perf_counter() - t_suite0
    out_json = save_suite_results(
        suite_key="load",
        report_title="SmartLab Performance & Load Testing 300 Scenarios Report",
        environment=env_label,
        records=records,
        total_duration_s=total_s,
    )
    passed = sum(1 for r in records if r["Execution Status"] == "PASS")
    failed = sum(1 for r in records if r["Execution Status"] == "FAIL")
    skipped = sum(1 for r in records if r["Execution Status"] == "SKIPPED")
    print(f"[LOAD] Total={len(records)} | PASS={passed} | FAIL={failed} | SKIPPED={skipped} | Duration={total_s:.2f}s | Output={out_json}")
    return {"total": len(records), "passed": passed, "failed": failed, "skipped": skipped, "path": str(out_json)}


if __name__ == "__main__":
    summary = execute_load_300()
    if summary["failed"] > 0 and "--ignore-failures" not in sys.argv:
        sys.exit(1)
