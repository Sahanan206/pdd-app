import http from 'k6/http';
import ws from 'k6/ws';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const BASE_URL = __ENV.SMARTLAB_URL || 'http://127.0.0.1:8501';
const WS_URL = BASE_URL.replace(/^http/, 'ws') + '/_stcore/stream';

export const loadErrorRate = new Rate('smartlab_load_errors');
export const endpointTrend = new Trend('smartlab_endpoint_duration_ms');

export const options = {
  scenarios: {
    sustained_load: {
      executor: 'ramping-vus',
      startVUs: 2,
      stages: [
        { duration: '10s', target: 15 },
        { duration: '20s', target: 15 },
        { duration: '10s', target: 0 },
      ],
      exec: 'mixedHttpFlow',
    },
    spike_burst: {
      executor: 'ramping-arrival-rate',
      startRate: 5,
      timeUnit: '1s',
      preAllocatedVUs: 30,
      maxVUs: 60,
      startTime: '15s',
      stages: [
        { target: 40, duration: '5s' },
        { target: 5, duration: '10s' },
      ],
      exec: 'healthBurstFlow',
    },
    websocket_session_churn: {
      executor: 'constant-arrival-rate',
      rate: 4,
      timeUnit: '1s',
      duration: '20s',
      preAllocatedVUs: 10,
      maxVUs: 25,
      startTime: '5s',
      exec: 'wsSessionFlow',
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.02'],
    http_req_duration: ['p(95)<750', 'p(99)<1500'],
    smartlab_load_errors: ['rate<0.02'],
  },
};

export function mixedHttpFlow() {
  const responses = http.batch([
    ['GET', `${BASE_URL}/`],
    ['GET', `${BASE_URL}/_stcore/health`],
    ['GET', `${BASE_URL}/_stcore/host-config`],
  ]);
  for (const r of responses) {
    endpointTrend.add(r.timings.duration);
    const ok = check(r, { 'batch status 200': (res) => res.status === 200 });
    loadErrorRate.add(!ok);
  }
  sleep(0.3);
}

export function healthBurstFlow() {
  const r = http.get(`${BASE_URL}/_stcore/health`);
  endpointTrend.add(r.timings.duration);
  const ok = check(r, { 'burst health 200': (res) => res.status === 200 });
  loadErrorRate.add(!ok);
}

export function wsSessionFlow() {
  const res = ws.connect(WS_URL, {}, (socket) => {
    socket.on('open', () => {
      socket.ping();
      sleep(0.1);
      socket.close();
    });
  });
  const ok = check(res, { 'ws 101': (r) => r && r.status === 101 });
  loadErrorRate.add(!ok);
}
