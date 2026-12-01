"""Clinical Treatment, Preventive Care, Lifestyle, and Follow-Up Knowledge Base (Module 5).

Covers all standardized clinical diseases and organ-system categories in MedAssist AI
to power evidence-aligned preliminary healthcare recommendations, safety screening,
preventive care, nutrition/lifestyle therapy, and follow-up escalation guidance.
"""

from __future__ import annotations

from typing import TypedDict


class ConditionAdvisoryProfile(TypedDict):
    specialist: str
    secondary_specialists: list[str]
    supportive_care: list[str]
    contraindication_notes: list[str]
    preventive_care: list[str]
    screenings: list[str]
    vaccinations: list[str]
    nutrition_hydration: list[str]
    activity_rest: list[str]
    when_to_consult: list[str]
    monitoring_checklist: list[str]


CONDITION_ADVISORY_MAP: dict[str, ConditionAdvisoryProfile] = {
    "Diabetes": {
        "specialist": "Endocrinologist",
        "secondary_specialists": ["General Physician", "Ophthalmologist", "Clinical Dietitian"],
        "supportive_care": [
            "Maintain consistent blood glucose monitoring (fasting and 2-hour post-prandial logs).",
            "Follow prescribed oral hypoglycemic or insulin therapy strictly without skipping doses.",
            "Inspect feet daily for cuts, blisters, or numbness to prevent diabetic foot ulcers.",
        ],
        "contraindication_notes": [
            "Avoid unmonitored fasting or abrupt dietary elimination if taking sulfonylureas or insulin (hypoglycemia risk).",
            "Use caution with systemic corticosteroids, which can markedly spike blood glucose levels.",
        ],
        "preventive_care": [
            "Schedule annual dilated retinal eye exams and comprehensive foot neuropathy checks.",
            "Keep skin hydrated and treat minor skin abrasions promptly to reduce infection risk.",
        ],
        "screenings": ["HbA1c every 3–6 months", "Annual Urine Albumin-to-Creatinine Ratio (uACR)", "Annual Fasting Lipid Profile"],
        "vaccinations": ["Annual Influenza vaccine", "Pneumococcal vaccine", "Hepatitis B vaccination series"],
        "nutrition_hydration": [
            "Prioritize low-glycemic, high-fiber whole grains, non-starchy vegetables, and lean proteins.",
            "Limit refined sugars, sweetened beverages, and high-saturated-fat processed foods.",
            "Stay well hydrated with water (2–2.5L/day unless fluid-restricted) to prevent hyperosmolar dehydration.",
        ],
        "activity_rest": [
            "Target at least 150 minutes/week of moderate aerobic exercise (e.g., brisk walking 30 min/day).",
            "Include 2 days/week of light resistance training and avoid prolonged sitting (>30 min intervals).",
        ],
        "when_to_consult": [
            "Recurrent fasting glucose > 250 mg/dL or < 70 mg/dL with shakiness/confusion.",
            "Fruity-smelling breath, persistent vomiting, rapid breathing, or extreme drowsiness (DKA warning).",
            "New blurred vision, non-healing foot wound, or numbness in extremities.",
        ],
        "monitoring_checklist": [
            "Morning fasting blood glucose reading",
            "Post-meal glucose (2 hours after largest meal)",
            "Daily foot skin inspection & hydration intake",
        ],
    },
    "Hypertension": {
        "specialist": "Cardiologist / General Physician",
        "secondary_specialists": ["Nephrologist", "Clinical Dietitian"],
        "supportive_care": [
            "Record seated home blood pressure twice daily (morning and evening) after 5 minutes of rest.",
            "Take prescribed antihypertensive medications at the same time each day; never stop abruptly (rebound risk).",
        ],
        "contraindication_notes": [
            "Avoid over-the-counter oral decongestants (pseudoephedrine/phenylephrine) which raise blood pressure.",
            "Limit high-dose NSAID painkillers (ibuprofen/diclofenac) as they can impair BP control and kidney perfusion.",
        ],
        "preventive_care": [
            "Reduce dietary sodium intake below 1,500–2,000 mg/day and avoid pickled/canned salty foods.",
            "Manage chronic stress through structured breathing exercises or mindfulness.",
        ],
        "screenings": ["Annual Serum Creatinine / eGFR", "Baseline 12-lead ECG", "Annual Fasting Lipid & Glucose Profile"],
        "vaccinations": ["Annual Influenza vaccine"],
        "nutrition_hydration": [
            "Follow a DASH-aligned eating pattern rich in potassium (spinach, bananas, legumes), fruits, and low-fat dairy.",
            "Eliminate added table salt; use herbs, lemon, garlic, and spices for flavoring.",
        ],
        "activity_rest": [
            "Engage in 30–40 minutes of moderate aerobic activity (walking, cycling, swimming) 5 days/week.",
            "Aim for 7–8 hours of restorative sleep nightly; screen for sleep apnea if daytime fatigue persists.",
        ],
        "when_to_consult": [
            "Blood pressure reading >= 180/120 mmHg even without symptoms.",
            "Chest pain, shortness of breath, sudden severe headache, blurred vision, or facial/arm weakness.",
        ],
        "monitoring_checklist": [
            "Morning & evening seated blood pressure (mmHg)",
            "Resting heart rate (bpm)",
            "Daily salt/sodium intake awareness & medication adherence",
        ],
    },
    "Bronchial Asthma": {
        "specialist": "Pulmonologist",
        "secondary_specialists": ["Allergist / Immunologist", "General Physician"],
        "supportive_care": [
            "Keep a prescribed rescue bronchodilator (short-acting beta-agonist inhaler) accessible at all times.",
            "Use a spacer device with metered-dose inhalers to maximize airway deposition and rinse mouth after steroid inhalers.",
            "Monitor Peak Expiratory Flow (PEF) daily if an asthma action plan is active.",
        ],
        "contraindication_notes": [
            "Avoid non-selective beta-blockers and use caution with aspirin/NSAIDs if aspirin-exacerbated respiratory disease is suspected.",
            "Avoid exposure to tobacco smoke, incense, strong perfumes, and dusty environments.",
        ],
        "preventive_care": [
            "Use allergen-proof mattress/pillow covers and wash bedding weekly in hot water to control dust mites.",
            "Track personal triggers (pollen counts, cold dry air, pet dander, viral infections).",
        ],
        "screenings": ["Spirometry with bronchodilator response every 6–12 months", "Allergy skin/IgE panel if triggered by environment"],
        "vaccinations": ["Annual Influenza vaccine", "Pneumococcal vaccination (per physician guidance)"],
        "nutrition_hydration": [
            "Stay well hydrated with warm fluids to keep airway mucus thin and easier to clear.",
            "Maintain an anti-inflammatory diet rich in vitamin D, omega-3 fatty acids, and fresh produce.",
        ],
        "activity_rest": [
            "Rest during acute wheezing flares; once controlled, perform light warm-ups before exercise.",
            "Practice pursed-lip and diaphragmatic breathing techniques to ease expiratory airflow.",
        ],
        "when_to_consult": [
            "Rescue inhaler needed more than twice weekly or providing relief for less than 4 hours.",
            "Difficulty speaking full sentences, bluish lips, SpO2 < 94%, or worsening nighttime coughing.",
        ],
        "monitoring_checklist": [
            "Rescue inhaler puffs used in last 24h",
            "Nighttime awakening due to cough or wheezing",
            "Oxygen saturation (SpO2) if pulse oximeter is available",
        ],
    },
    "Pneumonia": {
        "specialist": "Pulmonologist / Internal Medicine Physician",
        "secondary_specialists": ["General Physician", "Infectious Disease Specialist"],
        "supportive_care": [
            "Seek prompt clinical evaluation for chest auscultation, pulse oximetry, and targeted antibiotic or antiviral therapy if bacterial/viral etiology is confirmed.",
            "Do not self-discontinue prescribed antibiotics early even if fever resolves within 48 hours.",
            "Use cool-mist humidification and gentle upright positioning to support lung expansion.",
        ],
        "contraindication_notes": [
            "Avoid cough-suppressant syrups (codeine/dextromethorphan) when productive phlegm is present, as mucus clearance is needed.",
            "Verify antibiotic allergies (e.g., Penicillin/Macrolide sensitivity) prior to starting antimicrobials.",
        ],
        "preventive_care": [
            "Practice respiratory etiquette (masking around vulnerable household members, frequent handwashing).",
            "Perform gentle deep-breathing/incentive spirometry exercises during recovery to prevent atelectasis.",
        ],
        "screenings": ["Chest X-ray follow-up in 6 weeks for persistent symptoms or smokers >50 yrs", "Pulse oximetry monitoring"],
        "vaccinations": ["Pneumococcal conjugate/polysaccharide vaccine (post-recovery)", "Annual Influenza & COVID-19 vaccines"],
        "nutrition_hydration": [
            "Drink 2.5–3L of water, broths, or warm electrolyte solutions daily to mobilize thick respiratory secretions.",
            "Eat small, frequent protein-rich meals to sustain immune recovery.",
        ],
        "activity_rest": [
            "Prioritize strict bed rest while febrile; resume light walking gradually only after 48 hours fever-free.",
            "Sleep slightly elevated (30–45°) to ease chest discomfort and breathing.",
        ],
        "when_to_consult": [
            "Fever fails to improve after 48–72 hours of treatment or rises > 39.5°C.",
            "Shortness of breath at rest, pleuritic chest pain, SpO2 < 92%, confusion, or coughing blood.",
        ],
        "monitoring_checklist": [
            "Body temperature every 6 hours",
            "Resting respiratory rate & SpO2 percentage",
            "Sputum color change & fluid intake volume",
        ],
    },
    "Malaria": {
        "specialist": "Infectious Disease Specialist / General Physician",
        "secondary_specialists": ["Internal Medicine Physician"],
        "supportive_care": [
            "Obtain immediate parasitological confirmation (rapid diagnostic test or peripheral blood smear) before initiating antimalarial therapy.",
            "Use weight-based antipyretics (paracetamol/acetaminophen) and tepid sponging during fever spikes.",
        ],
        "contraindication_notes": [
            "Avoid NSAIDs (ibuprofen, aspirin) until Dengue co-infection and thrombocytopenia are ruled out (bleeding risk).",
            "Screen for G6PD deficiency before primaquine/tafenoquine administration if indicated.",
        ],
        "preventive_care": [
            "Sleep under insecticide-treated mosquito bed nets (ITNs) and apply EPA-approved DEET/picaridin repellents.",
            "Eliminate stagnant water containers around residential areas and wear long-sleeved protective clothing at dusk/dawn.",
        ],
        "screenings": ["Complete Blood Count (Platelets & Hemoglobin)", "Peripheral Blood Smear / RDT", "Liver & Renal Function Tests if severe"],
        "vaccinations": ["Consult travel/infectious disease clinic for chemoprophylaxis before visiting endemic zones"],
        "nutrition_hydration": [
            "Ensure aggressive oral hydration (ORS, coconut water, clear soups) to counter sweat/vomiting fluid losses.",
            "Include easily digestible carbohydrates and iron/folate-rich foods during convalescence.",
        ],
        "activity_rest": [
            "Maintain strict physical rest during cyclical rigors and fever paroxysms.",
            "Avoid strenuous exertion for 1–2 weeks post-clearance to prevent splenic injury or relapse fatigue.",
        ],
        "when_to_consult": [
            "Confusion, extreme drowsiness, seizures, severe vomiting (unable to keep fluids down).",
            "Jaundice (yellow eyes), dark urine, difficulty breathing, or bleeding gums.",
        ],
        "monitoring_checklist": [
            "Peak temperature & rigor timing",
            "Urine output volume and color",
            "Ability to tolerate oral fluids & medications",
        ],
    },
    "Dengue": {
        "specialist": "Internal Medicine / Infectious Disease Physician",
        "secondary_specialists": ["General Physician"],
        "supportive_care": [
            "Manage fever strictly with paracetamol (acetaminophen) at physician-advised intervals and tepid sponge baths.",
            "Monitor daily Complete Blood Count (Platelets & Hematocrit) starting Day 3 of fever, especially during defervescence.",
        ],
        "contraindication_notes": [
            "CRITICAL: Strictly AVOID aspirin, ibuprofen, diclofenac, and other NSAIDs due to severe gastrointestinal bleeding and platelet dysfunction risk.",
            "Avoid unnecessary intramuscular injections while platelet counts may be falling.",
        ],
        "preventive_care": [
            "Prevent daytime Aedes mosquito bites using window screens, repellents, and protective clothing.",
            "Empty flower pots, coolers, and rooftop containers every 48 hours to disrupt mosquito breeding.",
        ],
        "screenings": ["NS1 Antigen (Days 1–5) or Dengue IgM/IgG", "Daily Platelet Count & Hematocrit trend", "Liver Transaminases (AST/ALT)"],
        "vaccinations": ["Consult infectious disease physician regarding local dengue vaccination eligibility"],
        "nutrition_hydration": [
            "Maintain high oral fluid intake (2.5–3.5L/day of Oral Rehydration Solution, coconut water, fresh fruit juices, soups).",
            "Eat light, soft, non-spicy foods; avoid red/dark-colored drinks that can mimic GI bleeding.",
        ],
        "activity_rest": [
            "Complete bed rest during acute febrile and critical recovery phases (Days 1–7).",
        ],
        "when_to_consult": [
            "Severe abdominal pain, persistent vomiting (>3 episodes in 24h), mucosal bleeding (nose/gums), or black tarry stools.",
            "Sudden drop in temperature accompanied by cold clammy extremities, restlessness, or dizziness (plasma leakage warning).",
        ],
        "monitoring_checklist": [
            "Platelet count & hematocrit daily trend",
            "Urine frequency (should urinate every 4–6 hours)",
            "Check for tiny red skin spots (petechiae) or gum bleeding",
        ],
    },
    "Heart Attack": {
        "specialist": "Interventional Cardiologist (Emergency Department)",
        "secondary_specialists": ["Cardiac Rehabilitation Specialist"],
        "supportive_care": [
            "EMERGENCY PROTOCOL: Activate Emergency Medical Services (112 / 911 / 108) immediately. Time to reperfusion is critical.",
            "Chew 300mg non-enteric aspirin immediately if advised by dispatch and no known aspirin allergy or active bleeding.",
            "Post-discharge recovery requires supervised cardiac rehabilitation and dual-antiplatelet/statin adherence.",
        ],
        "contraindication_notes": [
            "Do NOT drive yourself to the hospital and avoid physical exertion.",
            "Do NOT take sildenafil/phosphodiesterase inhibitors alongside nitrates (severe hypotension risk).",
        ],
        "preventive_care": [
            "Strict tobacco cessation, blood pressure control (<130/80 mmHg), and LDL cholesterol management.",
            "Manage diabetes and stress rigorously with scheduled cardiology follow-up.",
        ],
        "screenings": ["Immediate 12-lead ECG & Serial High-Sensitivity Troponin I/T", "Echocardiogram", "Coronary Angiography"],
        "vaccinations": ["Annual Influenza vaccine (reduces post-MI cardiovascular mortality)"],
        "nutrition_hydration": [
            "Long-term Mediterranean / cardiac-protective diet low in trans fats, sodium (<1,500mg/day), and refined sugars.",
        ],
        "activity_rest": [
            "Immediate complete rest during acute event; only resume graded exercise under structured Cardiac Rehab supervision.",
        ],
        "when_to_consult": [
            "IMMEDIATELY for any crushing chest pain, pressure, jaw/left-arm pain, cold sweats, or sudden shortness of breath.",
        ],
        "monitoring_checklist": [
            "Immediate Emergency Transport Verification",
            "Exact time of chest pain onset",
            "Blood pressure & heart rate logs post-stabilization",
        ],
    },
    "GERD": {
        "specialist": "Gastroenterologist / General Physician",
        "secondary_specialists": ["Clinical Dietitian"],
        "supportive_care": [
            "Remain upright for at least 2–3 hours after meals before lying down.",
            "Elevate the head of the bed by 6–8 inches using wedge pillows or bed risers to reduce nocturnal reflux.",
        ],
        "contraindication_notes": [
            "Avoid NSAIDs on an empty stomach and limit caffeine, peppermint, chocolate, and carbonated beverages that relax the esophageal sphincter.",
        ],
        "preventive_care": [
            "Wear loose-fitting waistbands and avoid late-night heavy dinners.",
            "Achieve healthy weight management if central adiposity worsens reflux pressure.",
        ],
        "screenings": ["Upper GI Endoscopy (EGD) if alarm symptoms persist or chronic >5 years", "H. pylori testing if dyspepsia overlaps"],
        "vaccinations": ["Routine adult preventive schedule"],
        "nutrition_hydration": [
            "Eat 4–5 smaller portioned meals instead of large fatty or spicy meals.",
            "Sip plain water between meals; limit citrus juices, tomatoes, fried foods, and alcohol.",
        ],
        "activity_rest": [
            "Take gentle post-meal walks (15 mins); avoid heavy core crunches or bending immediately after eating.",
        ],
        "when_to_consult": [
            "Difficulty or pain when swallowing (dysphagia), unintentional weight loss, vomiting blood, or black tarry stools.",
            "Chest discomfort accompanied by sweating or arm pain (must rule out cardiac origin first).",
        ],
        "monitoring_checklist": [
            "Heartburn frequency & timing relative to meals",
            "Trigger food diary",
            "Response to lifestyle/antacid measures over 14 days",
        ],
    },
    "Migraine": {
        "specialist": "Neurologist / Headache Specialist",
        "secondary_specialists": ["General Physician", "Ophthalmologist"],
        "supportive_care": [
            "Rest in a quiet, darkened room with a cool compress over the forehead or temples at aura/pain onset.",
            "Administer physician-prescribed acute migraine therapy early in the attack before central sensitization develops.",
        ],
        "contraindication_notes": [
            "Limit acute analgesics/triptans to <10 days per month to avoid Medication-Overuse Headache (rebound headache).",
            "Avoid vasoconstricting triptans/ergots in uncontrolled hypertension or coronary artery disease.",
        ],
        "preventive_care": [
            "Maintain a headache diary tracking triggers (sleep irregularity, skipped meals, bright glare, dehydration, hormonal shifts).",
        ],
        "screenings": ["Neurological exam; Brain MRI/CT only if atypical focal deficits or 'worst-ever' onset"],
        "vaccinations": ["Routine adult immunizations"],
        "nutrition_hydration": [
            "Avoid skipping meals (stabilize blood glucose) and hydrate steadily throughout the day.",
            "Identify personal food triggers (aged cheese, red wine, MSG, artificial sweeteners).",
        ],
        "activity_rest": [
            "Enforce consistent wake and sleep schedules even on weekends; limit prolonged screen glare.",
        ],
        "when_to_consult": [
            "Sudden 'thunderclap' headache peaking within seconds, high fever with stiff neck, weakness/slurred speech, or vision loss.",
            "Migraines occurring >4–6 days/month (candidate for daily preventive therapy).",
        ],
        "monitoring_checklist": [
            "Headache attack frequency, duration, and aura presence",
            "Number of acute pain-relief medication days per month",
        ],
    },
    "COVID-19": {
        "specialist": "General Physician / Pulmonologist",
        "secondary_specialists": ["Infectious Disease Specialist"],
        "supportive_care": [
            "Confirm with rapid antigen or RT-PCR assay; contact physician early if high-risk (age >60, chronic illness) for antiviral eligibility within 5 days.",
            "Monitor resting and post-walk oxygen saturation twice daily via pulse oximeter.",
        ],
        "contraindication_notes": [
            "Avoid unprescribed systemic steroids in mild disease without hypoxia; follow evidence-based supportive dosing.",
        ],
        "preventive_care": [
            "Isolate from household members per local public health guidance; wear well-fitting N95/KN95 masks in shared spaces and ventilate rooms.",
        ],
        "screenings": ["Daily SpO2 oximetry", "CRP / D-dimer / Chest imaging only if respiratory symptoms worsen"],
        "vaccinations": ["Stay up to date with recommended COVID-19 booster vaccines post-recovery"],
        "nutrition_hydration": [
            "Prioritize warm fluids, electrolytes, balanced protein, zinc, and vitamin C/D-rich whole foods.",
        ],
        "activity_rest": [
            "Rest deeply during active viral phase; pace return to exercise gradually over 2–4 weeks post-recovery.",
        ],
        "when_to_consult": [
            "SpO2 drops to <= 94%, worsening shortness of breath, persistent chest pressure, new confusion, or inability to stay awake.",
        ],
        "monitoring_checklist": [
            "SpO2 (%) twice daily + 6-minute gentle walk check if borderline",
            "Fever trend & day-of-illness count",
        ],
    },
    "Urinary Tract Infection": {
        "specialist": "General Physician / Urologist",
        "secondary_specialists": ["Gynecologist (if recurrent in women)"],
        "supportive_care": [
            "Provide a clean-catch midstream urine sample for urinalysis and culture sensitivity before starting targeted antibiotics.",
            "Complete the full antibiotic course to prevent ascending kidney infection (pyelonephritis) or bacterial resistance.",
        ],
        "contraindication_notes": [
            "Avoid delaying medical care if fever, flank pain, or pregnancy is present.",
        ],
        "preventive_care": [
            "Never delay urination when urge arises; ensure complete bladder emptying.",
            "Practice proper urogenital hygiene and void promptly after sexual activity.",
        ],
        "screenings": ["Urinalysis & Urine Culture", "Renal/Bladder Ultrasound if recurrent infections (>=3/year)"],
        "vaccinations": ["Routine preventive schedule"],
        "nutrition_hydration": [
            "Drink 2.5–3L of plain water daily to flush bacteria from the urinary tract.",
            "Temporarily limit bladder irritants such as coffee, alcohol, spicy foods, and citrus.",
        ],
        "activity_rest": [
            "Use a warm heating pad over the lower abdomen for pelvic discomfort and prioritize light rest.",
        ],
        "when_to_consult": [
            "High fever, chills, nausea/vomiting, or lower back/flank pain (signs of kidney involvement).",
            "Visible blood in urine or symptoms failing to ease after 48 hours of antibiotics.",
        ],
        "monitoring_checklist": [
            "Pain/burning level on urination",
            "Daily water intake volume & urine clarity",
            "Presence of fever or flank tenderness",
        ],
    },
}

CATEGORY_ADVISORY_DEFAULTS: dict[str, ConditionAdvisoryProfile] = {
    "Cardiovascular": CONDITION_ADVISORY_MAP["Hypertension"],
    "Respiratory": CONDITION_ADVISORY_MAP["Bronchial Asthma"],
    "Respiratory / Infectious": CONDITION_ADVISORY_MAP["COVID-19"],
    "Infectious": CONDITION_ADVISORY_MAP["Malaria"],
    "Endocrine": CONDITION_ADVISORY_MAP["Diabetes"],
    "Gastrointestinal": CONDITION_ADVISORY_MAP["GERD"],
    "Neurological": CONDITION_ADVISORY_MAP["Migraine"],
    "Hepatic": {
        "specialist": "Hepatologist / Gastroenterologist",
        "secondary_specialists": ["General Physician"],
        "supportive_care": [
            "Seek prompt evaluation for liver function panel (Bilirubin, AST, ALT, ALP) and viral hepatitis serology.",
            "Rest adequately to reduce metabolic stress on hepatic parenchyma during recovery.",
        ],
        "contraindication_notes": [
            "STRICT: Avoid ALL alcohol, herbal supplements, and unnecessary acetaminophen/paracetamol or hepatotoxic drugs.",
        ],
        "preventive_care": [
            "Ensure strict food and water hygiene (boiled/filtered water) and avoid sharing razors/needles.",
        ],
        "screenings": ["Liver Function Test (LFT)", "Hepatitis A/B/C/E Viral Panel", "Abdominal Ultrasound"],
        "vaccinations": ["Hepatitis A & Hepatitis B vaccines (for susceptible/recovered patients per clinician)"],
        "nutrition_hydration": [
            "Consume small, frequent, low-fat, carbohydrate-balanced meals and clean oral fluids.",
            "Avoid deep-fried, oily, and heavy high-fat foods during acute liver inflammation.",
        ],
        "activity_rest": [
            "Prioritize physical rest while bilirubin and liver enzymes remain elevated.",
        ],
        "when_to_consult": [
            "Severe confusion/sleepiness (hepatic encephalopathy), easy bruising/bleeding, abdominal swelling, or persistent vomiting.",
        ],
        "monitoring_checklist": [
            "Urine & stool color changes",
            "Appetite & tolerance of oral fluids",
            "Follow-up LFT enzyme trends",
        ],
    },
    "Renal / Urological": CONDITION_ADVISORY_MAP["Urinary Tract Infection"],
    "Musculoskeletal": {
        "specialist": "Rheumatologist / Orthopedic Specialist",
        "secondary_specialists": ["Physiotherapist", "General Physician"],
        "supportive_care": [
            "Alternate warm compresses (for morning stiffness) and cold packs (for acute joint swelling) for 15–20 minutes.",
            "Consult a physician for inflammatory markers (ESR, CRP, Rheumatoid Factor, Uric Acid) and imaging before prolonged analgesia.",
        ],
        "contraindication_notes": [
            "Use caution with long-term oral NSAIDs if history of hypertension, peptic ulcer, or kidney disease exists.",
        ],
        "preventive_care": [
            "Maintain ergonomic joint posture and healthy body weight to offload weight-bearing knees and hips.",
        ],
        "screenings": ["Inflammatory & Autoimmune Joint Panel", "Bone Mineral Density / Vitamin D screening"],
        "vaccinations": ["Routine adult vaccines; pneumococcal/flu vaccines strongly advised if taking immunosuppressants"],
        "nutrition_hydration": [
            "Follow an anti-inflammatory diet rich in fatty fish/flaxseed (omega-3s), turmeric, leafy greens, and vitamin D/calcium.",
        ],
        "activity_rest": [
            "Perform low-impact range-of-motion exercises (swimming, gentle stretching, walking); avoid high-impact joint jarring during flares.",
        ],
        "when_to_consult": [
            "Single hot, red, acutely swollen joint with fever (must rule out septic arthritis immediately).",
            "Joint stiffness lasting >60 minutes every morning or progressive joint deformity.",
        ],
        "monitoring_checklist": [
            "Morning stiffness duration (minutes)",
            "Affected joint swelling/warmth count",
        ],
    },
    "Immunological": {
        "specialist": "Allergist / Immunologist",
        "secondary_specialists": ["Dermatologist", "General Physician"],
        "supportive_care": [
            "Identify and immediately remove exposure to suspected food, drug, or environmental allergens.",
            "Use cool oatmeal baths, fragrance-free barrier emollients, and physician-approved antihistamines for mild hives/itching.",
        ],
        "contraindication_notes": [
            "Keep an emergency Epinephrine auto-injector accessible if prior severe allergic reactions or throat swelling occurred.",
        ],
        "preventive_care": [
            "Keep a strict allergen exposure log and wear a medical alert ID for severe drug/food allergies.",
        ],
        "screenings": ["Targeted Specific IgE / Allergy Patch Testing"],
        "vaccinations": ["Inform vaccinators of prior anaphylactic reactions before any immunization"],
        "nutrition_hydration": [
            "Read food ingredient labels carefully for hidden cross-reactive allergens; maintain good hydration.",
        ],
        "activity_rest": [
            "Avoid hot showers or strenuous heat exposure during active hives/urticaria flares.",
        ],
        "when_to_consult": [
            "IMMEDIATELY if lip/tongue/throat swelling, hoarse voice, wheezing, dizziness, or fainting occurs (Anaphylaxis).",
        ],
        "monitoring_checklist": [
            "Skin rash/hives spread tracking",
            "Any airway tightness or voice change",
        ],
    },
    "General": {
        "specialist": "General Physician / Primary Care Doctor",
        "secondary_specialists": ["Internal Medicine Physician"],
        "supportive_care": [
            "Schedule a primary care clinical evaluation for comprehensive physical examination and baseline vital assessment.",
            "Log symptom progression, fever spikes, and any newly emerging signs over the next 24–48 hours.",
        ],
        "contraindication_notes": [
            "Do not initiate left-over antibiotics or high-dose pain medications without medical confirmation of cause.",
        ],
        "preventive_care": [
            "Maintain consistent hand hygiene, clean drinking water, and routine preventive check-ups.",
        ],
        "screenings": ["Annual Complete Blood Count (CBC), Metabolic Panel, Lipid & Thyroid Screen"],
        "vaccinations": ["Keep Annual Influenza and standard adult booster vaccines up to date"],
        "nutrition_hydration": [
            "Focus on balanced whole foods (lean protein, vegetables, whole grains) and 2–2.5L daily hydration.",
        ],
        "activity_rest": [
            "Ensure 7–9 hours of quality sleep and avoid overexertion while symptomatic.",
        ],
        "when_to_consult": [
            "Persistent fever > 3 days, unexplained weight loss, severe pain, difficulty breathing, or neurological symptoms.",
        ],
        "monitoring_checklist": [
            "Daily temperature & energy level log",
            "Hydration & sleep duration",
        ],
    },
}


def resolve_advisory_profile(
    predicted_disease: str | None = None,
    disease_category: str | None = None,
) -> tuple[str, ConditionAdvisoryProfile]:
    """Resolve the best matching condition advisory profile or category fallback."""
    if predicted_disease:
        clean_disease = predicted_disease.strip()
        if clean_disease in CONDITION_ADVISORY_MAP:
            return clean_disease, CONDITION_ADVISORY_MAP[clean_disease]
        for key, prof in CONDITION_ADVISORY_MAP.items():
            if key.lower() == clean_disease.lower():
                return key, prof

    if disease_category:
        clean_cat = disease_category.strip()
        if clean_cat in CATEGORY_ADVISORY_DEFAULTS:
            return clean_cat, CATEGORY_ADVISORY_DEFAULTS[clean_cat]
        for cat_key, prof in CATEGORY_ADVISORY_DEFAULTS.items():
            if cat_key.lower() == clean_cat.lower():
                return cat_key, prof

    return "General Clinical Care", CATEGORY_ADVISORY_DEFAULTS["General"]
