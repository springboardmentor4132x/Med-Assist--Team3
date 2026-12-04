# Risk assessment method and validation scope

The history/lifestyle score is `educational_rule_index_v1`, a provisional rule index, not a disease probability. Its API explicitly returns `clinical_validation: false`; the UI displays this limitation. Integrating BRFSS does not clinically validate the index.

The score is the sum of these nonnegative contributions:

| Factor | Points | Cap |
|---|---:|---:|
| Distinct reported symptom IDs | 5 each | 25 |
| Distinct saved chronic conditions | 10 each | 30 |
| Distinct saved family-history entries | 5 each | 15 |
| Current smoking | 10 | |
| Heavy alcohol consumption | 5 | |
| Sedentary physical activity | 5 | 20 for all lifestyle factors |

Case and whitespace duplicates do not increase the index. Maximum possible contribution is 90. The output remains bounded at 100 for compatibility. Index tiers are Low (0-30), Moderate (31-60), High (61-80), and Very High (81-100). Disease predictions are recorded as context with zero additional baseline points.

The unified Module 4 category combines severity (30%), history/lifestyle (25%), emergency evaluation (30%), and disease-label urgency (15%). These weights are application rules, not statistically estimated parameters. Acute emergency red flags and critical vital signs override the weighted score. The unified categories Low/Moderate/High/Critical are distinct from baseline index tiers. They must not be interpreted as a calibrated medical risk model.

The CDC BRFSS snapshot supplies descriptive state/territory median prevalence values alongside the relevant saved history factors. It does not change the index, determine acute emergencies, or claim a patient's individual risk. Source years, jurisdiction counts and caveats remain visible. Risk records retain the method identifier and source-response checksum for auditability.

Software validation covers boundedness, explained contributions, duplicate inputs, saved-history integration, authenticated persistence, BRFSS schema/suppression checks, emergency overrides, and an integrated Modules 1-5 API flow. The regression suite also verifies that frontend failures remain visible and no Moderate category is invented when the risk API fails.

There is no patient outcome dataset or external clinical validation study in this repository. Sensitivity, specificity, clinical calibration and recommendation effectiveness therefore cannot be claimed. Appropriate clinical outcomes, external validation and professional review would be required to replace the provisional status. BRFSS population medians cannot supply that missing evidence.
