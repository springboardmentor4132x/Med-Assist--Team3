from datetime import datetime, timezone

from app.models import HealthRiskAssessment, RecommendationPlan
from tests.report_helpers import login_headers, other_patient_headers


def test_insights_separate_full_legacy_uncategorized_and_corrupt_risk_records(client, db_session):
    headers = login_headers(client)
    assessed = client.post('/api/v1/risk/categorize', headers=headers, json={'symptoms': ['cough'], 'vitals': {'spo2': 88}})
    assert assessed.status_code == 200
    row = db_session.get(HealthRiskAssessment, assessed.json()['assessment_id'])
    row.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for status, context in [('categorized:high', {}), ('calculation_pending_validation', {}), ('categorized:low', {'assessment_snapshot': {}})]:
        db_session.add(HealthRiskAssessment(user_id=1, status=status, risk_score=0, input_context=context, created_at=datetime(2026, 1, 2, tzinfo=timezone.utc)))
    db_session.add(RecommendationPlan(user_id=1, predicted_disease='Example condition', risk_category='High', recommended_specialist='General Physician', follow_up_window='Recorded window', plan_payload={}, created_at=datetime(2026, 1, 2, tzinfo=timezone.utc)))
    db_session.commit()
    result = client.get('/api/v1/analytics/healthcare-insights?start_date=2026-01-01&end_date=2026-01-03', headers=headers)
    assert result.status_code == 200
    data = result.json()
    assert (data['risk_records'], data['full_risk_snapshots'], data['legacy_risk_records'], data['invalid_risk_records']) == (4, 1, 2, 1)
    assert data['uncategorized_risk_records'] == 1
    assert data['emergency_flags'] == 1
    assert {item['key']: item['count'] for item in data['risk_categories']} == {'Critical': 1, 'High': 1}
    assert data['care_plans'] == 1
    assert data['specialists'][0]['label'] == 'General Physician'
    assert [item['count'] for item in data['daily_care_plans']] == [0, 1, 0]
    assert result.headers['cache-control'] == 'private, no-store'


def test_insights_permissions_and_separate_population_reference(client):
    path = '/api/v1/analytics/healthcare-insights?patient_id=1&start_date=2020-01-01&end_date=2020-01-02'
    assert client.get(path).status_code == 401
    assert client.get(path, headers=other_patient_headers(client)).status_code == 404
    result = client.get(path, headers=login_headers(client, 'doctor'))
    assert result.status_code == 200
    data = result.json()
    assert data['risk_records'] == data['care_plans'] == 0
    reference = data['population_reference']
    assert reference['year'] == 2023 and len(reference['indicators']) == 6
    assert 'median' in reference['statistic']
    assert all(item['source_footnote'] for item in reference['indicators'])
    assert client.get('/api/v1/analytics/healthcare-insights?scope=platform', headers=login_headers(client, 'admin')).status_code == 200


def test_missing_population_reference_does_not_hide_saved_activity(client, monkeypatch):
    def unavailable():
        raise OSError('missing bundled data')
    monkeypatch.setattr('app.services.healthcare_analytics_service.load_brfss_reference', unavailable)
    result = client.get('/api/v1/analytics/healthcare-insights', headers=login_headers(client))
    assert result.status_code == 200
    assert result.json()['population_reference'] is None
    assert 'unavailable' in result.json()['population_reference_error']
    assert result.json()['risk_records'] == 0
