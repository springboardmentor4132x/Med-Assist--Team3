from copy import deepcopy
from datetime import datetime, timezone

from app.models import SymptomSubmission
from tests.report_helpers import login_headers, other_patient_headers, symptom_source


def test_symptom_trends_count_once_per_check_use_highest_severity_and_fill_zero_days(client, db_session):
    headers = login_headers(client)
    source = symptom_source(client, headers)
    row = db_session.get(SymptomSubmission, source['assessment_id'])
    symptom = row.symptoms[0]
    row.symptoms = [symptom, {**symptom, 'severity': 'severe'}]
    row.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for day, symptoms in [(3, [symptom]), (2, [{'symptom_id': 'cough'}]), (4, [symptom])]:
        db_session.add(SymptomSubmission(user_id=1, symptoms=deepcopy(symptoms), created_at=datetime(2026, 1, day, tzinfo=timezone.utc)))
    db_session.commit()
    result = client.get('/api/v1/analytics/symptom-trends?start_date=2026-01-01&end_date=2026-01-03', headers=headers)
    assert result.status_code == 200
    data = result.json()
    assert (data['saved_checks'], data['valid_checks'], data['invalid_checks'], data['symptom_mentions']) == (3, 2, 1, 2)
    assert data['symptoms'] == [{'key': 'cough', 'label': symptom['name'], 'count': 2}]
    assert {item['key']: item['count'] for item in data['severities']} == {'moderate': 1, 'severe': 1}
    assert [item['count'] for item in data['daily']] == [1, 0, 1]
    assert result.headers['cache-control'] == 'private, no-store'
    assert client.get('/api/v1/analytics/symptom-trends?patient_id=1', headers=other_patient_headers(client)).status_code == 404


def test_symptom_trends_empty_provider_and_platform_views(client):
    path = '/api/v1/analytics/symptom-trends?start_date=2026-01-01&end_date=2026-01-02'
    assert client.get(path).status_code == 401
    doctor = login_headers(client, 'doctor')
    result = client.get(path + '&patient_id=1', headers=doctor)
    assert result.status_code == 200
    assert result.json()['symptoms'] == []
    assert [item['count'] for item in result.json()['daily']] == [0, 0]
    assert client.get(path + '&scope=platform', headers=doctor).status_code == 403
    assert client.get(path + '&scope=platform', headers=login_headers(client, 'admin')).status_code == 200
