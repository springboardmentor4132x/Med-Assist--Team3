"""Saved care activity and a separately attributed, offline population reference."""
from collections import Counter
from copy import deepcopy

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.models import HealthRiskAssessment, RecommendationPlan
from app.schemas.analytics import HealthcareInsights, PopulationReference
from app.schemas.risk_categorization import RiskCategorizationResponse
from app.services.analytics_service import AnalyticsQuery, counts, daily_counts, record_query
from app.services.brfss_service import load_brfss_reference


def healthcare_insights(db: Session, query: AnalyticsQuery) -> HealthcareInsights:
    total = full = legacy = uncategorized = invalid = emergency = plans = 0
    categories, specialists, days = Counter(), Counter(), Counter()
    risk_rows = record_query(HealthRiskAssessment, query, HealthRiskAssessment.user_id)
    for row in db.scalars(risk_rows.execution_options(yield_per=200)):
        total += 1
        context = row.input_context
        if not isinstance(context, dict):
            invalid += 1
            continue
        snapshot = context.get('assessment_snapshot')
        if snapshot is not None:
            try:
                risk = RiskCategorizationResponse.model_validate(snapshot)
            except ValidationError:
                invalid += 1
                continue
            full += 1
            categories[risk.risk_category] += 1
            emergency += int(risk.emergency_assessment.is_emergency)
        else:
            legacy += 1
            category = row.status.split(':', 1)[1].title() if row.status.startswith('categorized:') else None
            if category in ('Low', 'Moderate', 'High', 'Critical'):
                categories[category] += 1
            else:
                uncategorized += 1
    for row in db.scalars(record_query(RecommendationPlan, query, RecommendationPlan.user_id).execution_options(yield_per=200)):
        plans += 1
        specialists[row.recommended_specialist or 'Not recorded'] += 1
        days[row.created_at.date()] += 1
    reference = None
    reference_error = None
    try:
        raw = deepcopy(load_brfss_reference())
        raw['indicators'] = [{'id': key, **value} for key, value in raw['indicators'].items()]
        reference = PopulationReference.model_validate(raw)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        reference_error = 'The offline population reference is unavailable. Saved care activity is still shown.'
    return HealthcareInsights(**query.base([
        'Risk and care-plan counts describe saved records in this period, not unique patients, completed consultations, or health outcomes.',
        'Risk categories are taken from saved assessments. Incomplete legacy records are not assigned a category from a numerical score.',
        'Emergency flags count only full saved snapshots. Historical flags do not establish current emergency status.',
        'The separate CDC BRFSS reference uses 2023 survey data, does not follow these date filters, and is never used as an individual risk probability.',
    ]), risk_records=total, categorized_records=sum(categories.values()), full_risk_snapshots=full,
        legacy_risk_records=legacy, uncategorized_risk_records=uncategorized, invalid_risk_records=invalid,
        emergency_flags=emergency, care_plans=plans, risk_categories=counts(categories), specialists=counts(specialists),
        daily_care_plans=daily_counts(query, days), population_reference=reference, population_reference_error=reference_error)
