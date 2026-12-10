import json
from types import SimpleNamespace

from sqlalchemy.exc import SQLAlchemyError

from app.services.performance_service import PerformanceStore, system_readiness
from tests.report_helpers import login_headers


def test_performance_percentiles_statuses_and_expiring_windows():
    now = [0.0]
    monitor = PerformanceStore(clock=lambda: now[0])
    for stamp, code, duration in [(10, 200, 10), (20, 401, 20), (30, 503, 100)]:
        now[0] = stamp
        monitor.record('GET', '/api/v1/reports/{report_id}', code, duration)
    now[0] = 60
    data = monitor.snapshot(1)
    assert data['requests'] == 3 and data['server_errors'] == data['client_errors'] == 1
    assert (data['mean_ms'], data['p50_ms'], data['p95_ms']) == (43.33, 20, 100)
    assert data['requests_per_minute'] == 3
    assert data['server_error_percent'] == 33.33
    now[0] = 100
    empty = monitor.snapshot(1)
    assert empty['requests'] == 0 and empty['p95_ms'] is None and empty['server_error_percent'] is None
    now[0] = 4000
    monitor.snapshot(60)
    assert len(monitor.samples) == 0


def test_sample_limit_is_visible_and_does_not_invent_a_request_rate():
    now = [0.0]
    monitor = PerformanceStore(clock=lambda: now[0], capacity=2)
    for stamp in (10, 20, 30):
        now[0] = stamp
        monitor.record('GET', '/api/v1/analytics/disease-predictions', 200, 10)
    data = monitor.snapshot(1)
    assert data['requests'] == 2 and data['capacity_drops_since_start'] == 1
    assert data['sample_limited'] is True and data['requests_per_minute'] is None


def test_monitoring_requires_admin_redacts_paths_and_does_not_count_itself(client):
    path = '/api/v1/analytics/system-performance'
    assert client.get(path).status_code == 401
    for role in ('patient', 'doctor', 'clinic'):
        assert client.get(path, headers=login_headers(client, role)).status_code == 403
    private_id = '72f92836-f96a-4b6c-8dcb-e17d0adca891'
    client.get('/api/v1/reports/' + private_id + '?secret=do-not-retain')
    client.get('/api/v1/unmatched-private-path?token=do-not-retain')
    admin = login_headers(client, 'admin')
    response = client.get(path, headers=admin)
    assert response.status_code == 200
    data = response.json()
    content = json.dumps(data)
    assert private_id not in content and 'do-not-retain' not in content and 'unmatched-private-path' not in content
    assert any(item['route'] == '/api/v1/reports/{report_id}' for item in data['endpoints'])
    assert not any('system-performance' in item['route'] for item in data['endpoints'])
    assert response.headers['cache-control'] == 'private, no-store'
    assert client.get(path, headers=admin).json()['requests'] == data['requests']
    assert client.get(path + '?window_minutes=61', headers=admin).status_code == 422


def test_readiness_failure_is_descriptive_without_leaking_exceptions_or_training(tmp_path):
    def broken(_statement):
        raise SQLAlchemyError('sensitive internal connection string')
    data = system_readiness(SimpleNamespace(execute=broken), artifacts_dir=tmp_path)
    assert data['status'] == 'degraded'
    assert data['database'] == data['model_artifacts'] == 'unavailable'
    assert data['model_name'] is None
    assert 'sensitive' not in json.dumps(data)
