from copy import deepcopy
from datetime import datetime, timezone

from app.models import HealthReport
from tests.report_helpers import login_headers, other_patient_headers, symptom_source


def saved_prediction(client, db_session, headers):
    source = symptom_source(client, headers)
    result = client.post('/api/v1/reports/disease-prediction', headers=headers,
                         json={'symptom_assessment_id': source['assessment_id']})
    assert result.status_code == 201
    report = db_session.get(HealthReport, result.json()['id'])
    report.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    db_session.commit()
    return report


def test_prediction_analytics_deduplicate_checks_filter_dates_and_skip_incomplete_reports(client, db_session):
    headers = login_headers(client)
    report = saved_prediction(client, db_session, headers)
    second_check = symptom_source(client, headers)
    for day, source_id in [(2, report.payload['sources'][0]['id']), (3, second_check['assessment_id']), (4, 999)]:
        payload = deepcopy(report.payload)
        payload['sources'][0]['id'] = source_id
        db_session.add(HealthReport(patient_id=1, generated_by=1, report_type='disease_prediction',
                                    title='Saved report', payload=payload, created_at=datetime(2026, 1, day, tzinfo=timezone.utc)))
    db_session.add(HealthReport(patient_id=1, generated_by=1, report_type='disease_prediction',
                                title='Incomplete report', payload={}, created_at=datetime(2026, 1, 2, tzinfo=timezone.utc)))
    db_session.commit()
    response = client.get('/api/v1/analytics/disease-predictions?start_date=2026-01-01&end_date=2026-01-03', headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert (data['saved_reports'], data['distinct_checks'], data['repeated_reports'], data['invalid_reports']) == (4, 2, 1, 1)
    assert sum(item['count'] for item in data['conditions']) == 2
    assert [item['count'] for item in data['daily']] == [0, 1, 1]
    assert response.headers['cache-control'] == 'private, no-store'
    assert data['scope'] == {'kind': 'patient', 'patient_id': 1}
    assert data['generated_at'].endswith('Z')
    assert any('not confirmed diagnoses' in note for note in data['notes'])


def test_analytics_patient_provider_and_platform_permissions(client, db_session):
    owner = login_headers(client)
    saved_prediction(client, db_session, owner)
    path = '/api/v1/analytics/disease-predictions?patient_id=1'
    assert client.get(path).status_code == 401
    assert client.get(path, headers=other_patient_headers(client)).status_code == 404
    doctor = login_headers(client, 'doctor')
    assert client.get(path, headers=doctor).status_code == 200
    assert client.get('/api/v1/analytics/disease-predictions', headers=doctor).status_code == 422
    assert client.get(path + '&scope=platform', headers=owner).status_code == 403
    clinic = login_headers(client, 'clinic')
    assert client.get('/api/v1/analytics/disease-predictions?scope=platform', headers=clinic).status_code == 403
    admin = login_headers(client, 'admin')
    result = client.get('/api/v1/analytics/disease-predictions?scope=platform&start_date=2026-01-01&end_date=2026-01-03', headers=admin)
    assert result.status_code == 200
    assert result.json()['distinct_checks'] == 1
    assert result.json()['scope']['patient_id'] is None
    assert client.get(path + '&scope=platform', headers=admin).status_code == 422


def test_analytics_dates_limits_and_honest_empty_period(client):
    headers = login_headers(client)
    path = '/api/v1/analytics/disease-predictions'
    for query in ['start_date=2026-02-01&end_date=2026-01-01', 'start_date=2020-01-01&end_date=2026-01-01',
                  'start_date=bad', 'end_date=9999-12-31', 'patient_id=0', 'scope=invalid']:
        assert client.get(path + '?' + query, headers=headers).status_code == 422
    response = client.get(path + '?start_date=2026-01-01&end_date=2026-01-01', headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data['conditions'] == [] and data['saved_reports'] == data['distinct_checks'] == 0
    assert data['daily'] == [{'date': '2026-01-01', 'count': 0}]
