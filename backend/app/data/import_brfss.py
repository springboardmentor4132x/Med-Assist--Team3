"""Import a small, reproducible CDC BRFSS population reference snapshot.

Run from backend: python -m app.data.import_brfss [--source downloaded.json]
No survey prevalence is converted into a patient's probability or triage score.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

OUTPUT = Path(__file__).resolve().parent / "brfss" / "reference_2023.json"
SOURCE_PAGE = "https://data.cdc.gov/Behavioral-Risk-Factors/Behavioral-Risk-Factor-Surveillance-System-BRFSS-P/dttw-5yxu"
QUERY_URL = "https://data.cdc.gov/resource/dttw-5yxu.json?" + urlencode({
    "$where": "year='2023' AND locationabbr='US' AND break_out='Overall'",
    "$limit": "1000", "$order": "questionid,responseid",
})
SELECTORS = {
    "current_smoking": ("_RFSMOK3", "Yes"),
    "physical_inactivity": ("_TOTINDA", "No"),
    "heavy_drinking": ("_RFDRHV8", "Meet criteria for heavy drinking"),
    "diabetes": ("DIABETE4", "Yes"),
    "hypertension": ("_RFHYPE6", "Yes"),
    "current_asthma": ("_CASTHM1", "Yes"),
}


def build_reference(raw: bytes) -> dict:
    records = json.loads(raw)
    indicators = {}
    for key, (question_id, response) in SELECTORS.items():
        matches = [row for row in records if row.get("year") == "2023" and row.get("locationabbr") == "US"
                   and row.get("break_out") == "Overall" and row.get("questionid") == question_id
                   and row.get("response") == response and row.get("data_value_type") == "Crude Prevalence"]
        if len(matches) != 1:
            raise ValueError(f"Missing or ambiguous BRFSS indicator: {key}")
        row = matches[0]
        value = float(row["data_value"])
        footnote = row.get("data_value_footnote", "")
        if not 0 <= value <= 100 or (footnote and footnote != "** Median value reported with no confidence intervals."):
            raise ValueError(f"Invalid or suppressed BRFSS value: {key}")
        indicators[key] = {
            "topic": row["topic"], "question": row["question"], "question_id": question_id,
            "response": response, "percent": value,
            "states_in_summary": int(row["sample_size"]),
            "confidence_limit_low": row.get("confidence_limit_low"),
            "confidence_limit_high": row.get("confidence_limit_high"),
            "source_footnote": footnote,
        }
    return {
        "source": "CDC BRFSS Prevalence & Trends", "source_url": SOURCE_PAGE,
        "query_url": QUERY_URL, "source_sha256": hashlib.sha256(raw).hexdigest(),
        "retrieved_at": datetime.now(timezone.utc).isoformat(), "year": 2023,
        "geography": "United States (state/territory median summary)",
        "population": "Surveyed U.S. adults aged 18 and older; not a local patient reference range",
        "statistic": "State/territory median prevalence, not an individual probability or a weighted national estimate",
        "license": "ODbL-1.0 (as listed by data.gov)", "license_url": "https://opendatacommons.org/licenses/odbl/1-0/",
        "use": "Descriptive population context only; never used as patient risk weights",
        "indicators": indicators,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    if args.source:
        raw = args.source.read_bytes()
    else:
        with urlopen(QUERY_URL, timeout=45) as response:
            raw = response.read()
    reference = build_reference(raw)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(reference, indent=2) + "\n", encoding="utf-8")
    print(f"Imported {len(reference['indicators'])} verified BRFSS indicators")


if __name__ == "__main__":
    main()
