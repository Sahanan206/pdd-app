import http from 'k6/http';
import ws from 'k6/ws';
import { check, group, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const BASE_URL = __ENV.SMARTLAB_URL || 'http://127.0.0.1:8501';
const WS_URL = BASE_URL.replace(/^http/, 'ws') + '/_stcore/stream';

export const healthLatency = new Trend('smartlab_health_latency_ms');
export const rootLatency = new Trend('smartlab_root_latency_ms');
export const wsHandshakeLatency = new Trend('smartlab_ws_handshake_ms');
export const errorRate = new Rate('smartlab_errors');

export const options = {
  scenarios: {
    baseline_smoke: {
      executor: 'constant-vus',
      vus: 5,
      duration: '15s',
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<500'],
    smartlab_errors: ['rate<0.01'],
  },
};

export default function () {
  group('Baseline HTTP Probes', () => {
    const h = http.get(`${BASE_URL}/_stcore/health`);
    healthLatency.add(h.timings.duration);
    const okH = check(h, {
      'health status 200': (r) => r.status === 200,
      'health body ok': (r) => r.body && r.body.trim() === 'ok',
    });

    const c = http.get(`${BASE_URL}/_stcore/host-config`);
    const okC = check(c, {
      'host-config 200': (r) => r.status === 200,
      'has allowedOrigins': (r) => r.body && r.body.includes('allowedOrigins'),
    });

    const root = http.get(`${BASE_URL}/`);
    rootLatency.add(root.timings.duration);
    const okR = check(root, {
      'root status 200': (r) => r.status === 200,
      'root html content': (r) => r.body && r.body.includes('<!DOCTYPE html>'),
    });

    errorRate.add(!(okH && okC && okR));
  });

  group('WebSocket Stream Handshake', () => {
    const t0 = Date.now();
    const res = ws.connect(WS_URL, {}, (socket) => {
      socket.on('open', () => {
        wsHandshakeLatency.add(Date.now() - t0);
        socket.close();
      });
    });
    check(res, { 'ws status 101': (r) => r && r.status === 101 });
  });

  sleep(0.2);
}
