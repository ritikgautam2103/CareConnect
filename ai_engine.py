"""
CareConnect AI Symptom Categorization & Doctor Ranking Engine.
- Categorizes free-text diseases or symptoms into medical categories and estimates condition likelihoods.
- Ranks doctors based on specialty match, years of experience, patients treated, public reviews, fees, and distance.
- Generates personalized 'Whom to Choose' AI guidance for the patient.
"""

import math
import re
from typing import Any, Dict, List, Optional, Tuple
from .geo_utils import haversine_km


DISEASE_KNOWLEDGE_BASE: List[Dict[str, Any]] = [
    {
        "specialty": "General Medicine & Infectious Diseases",
        "category_label": "Fever, Viral & Infectious Diseases",
        "keywords": [
            "fever", "high fever", "bukhar", "dengue", "malaria", "typhoid",
            "viral", "chikungunya", "chills", "shivering", "body ache", "weakness",
            "fatigue", "flu", "influenza", "cold", "infection", "thakan", "kamzori",
            "jwar", "tap", "covid"
        ],
        "conditions": [
            {"name": "Viral Fever / Seasonal Influenza", "base_prob": 62, "triggers": ["fever", "cold", "body ache", "weakness", "flu", "bukhar"]},
            {"name": "Dengue / Vector-Borne Fever", "base_prob": 54, "triggers": ["high fever", "dengue", "body ache", "joint", "rash", "chills", "bukhar"]},
            {"name": "Typhoid / Bacterial Infection", "base_prob": 44, "triggers": ["typhoid", "fever", "stomach", "weakness", "headache", "chills"]},
        ],
        "suggested_tests": ["Complete Blood Count (CBC)", "Dengue NS1 Antigen", "Typhoid Widal / Blood Culture", "Malaria Rapid Test"],
        "urgency": "Prompt (Consult within 24 hours if fever persists > 2 days)",
        "red_flags": ["platelet drop", "bleeding", "confusion", "persistent vomiting", "unconscious"],
    },
    {
        "specialty": "Cardiology",
        "category_label": "Heart, Chest & Blood Pressure",
        "keywords": [
            "chest pain", "chest tightness", "heart", "dil", "blood pressure", "bp",
            "high bp", "hypertension", "palpitation", "palpitations", "fast heartbeat",
            "cholesterol", "angina", "cardiac", "heart attack", "breathless", "left arm pain"
        ],
        "conditions": [
            {"name": "Hypertension (High Blood Pressure)", "base_prob": 68, "triggers": ["bp", "high bp", "blood pressure", "hypertension", "headache"]},
            {"name": "Angina / Coronary Artery Evaluation", "base_prob": 52, "triggers": ["chest pain", "chest tightness", "heart", "angina", "left arm pain", "breathless"]},
            {"name": "Cardiac Arrhythmia / Palpitations", "base_prob": 46, "triggers": ["palpitation", "palpitations", "fast heartbeat", "heart", "dil"]},
        ],
        "suggested_tests": ["12-Lead ECG", "Echocardiogram (2D Echo)", "Lipid Profile", "Troponin-I (if acute chest pain)"],
        "urgency": "Urgent (Seek immediate emergency care for severe chest pain, sweating, or radiating arm pain)",
        "red_flags": ["chest pain", "crushing", "left arm", "sweating", "fainting", "heart attack"],
    },
    {
        "specialty": "Pulmonology & Respiratory Care",
        "category_label": "Lungs, Breathing & Chest Care",
        "keywords": [
            "cough", "khansi", "asthma", "wheezing", "breathing", "shortness of breath",
            "bronchitis", "pneumonia", "tuberculosis", "tb", "chest congestion",
            "mucus", "phlegm", "saans", "dama", "allergy"
        ],
        "conditions": [
            {"name": "Acute Bronchitis / Respiratory Infection", "base_prob": 64, "triggers": ["cough", "khansi", "chest congestion", "phlegm", "mucus", "bronchitis"]},
            {"name": "Bronchial Asthma / Allergic Airway", "base_prob": 58, "triggers": ["asthma", "wheezing", "breathing", "shortness of breath", "saans", "dama"]},
            {"name": "Pneumonia / Lower Respiratory Check", "base_prob": 38, "triggers": ["pneumonia", "fever", "cough", "breathing", "tb", "tuberculosis"]},
        ],
        "suggested_tests": ["Chest X-Ray", "Spirometry (Lung Function Test)", "Pulse Oximetry", "Sputum / CBC"],
        "urgency": "Prompt (Urgent if oxygen saturation < 94% or severe breathlessness)",
        "red_flags": ["blue lips", "cannot breathe", "severe breathlessness", "coughing blood"],
    },
    {
        "specialty": "Gastroenterology & Hepatology",
        "category_label": "Stomach, Digestion & Liver Care",
        "keywords": [
            "stomach", "stomach pain", "pet dard", "acidity", "gas", "gastritis",
            "acid reflux", "heartburn", "jaundice", "piliya", "liver", "fatty liver",
            "diarrhea", "loose motion", "constipation", "ulcer", "ibs", "vomiting",
            "nausea", "bloating", "abdomen", "pet"
        ],
        "conditions": [
            {"name": "Gastritis / Acid Reflux (GERD)", "base_prob": 69, "triggers": ["acidity", "gas", "gastritis", "heartburn", "stomach", "pet dard", "bloating"]},
            {"name": "Acute Gastroenteritis / Stomach Infection", "base_prob": 54, "triggers": ["diarrhea", "loose motion", "vomiting", "stomach pain", "nausea"]},
            {"name": "Hepatitis / Fatty Liver / Jaundice Screening", "base_prob": 42, "triggers": ["jaundice", "piliya", "liver", "fatty liver"]},
        ],
        "suggested_tests": ["Liver Function Test (LFT)", "Ultrasound Whole Abdomen", "Stool Routine", "H. Pylori Test"],
        "urgency": "Routine to Prompt (Prompt if severe abdominal pain, yellow eyes, or dehydration)",
        "red_flags": ["vomiting blood", "black stool", "severe abdominal", "yellow eyes"],
    },
    {
        "specialty": "Endocrinology & Diabetology",
        "category_label": "Diabetes, Thyroid & Hormones",
        "keywords": [
            "diabetes", "sugar", "blood sugar", "madhumeh", "thyroid", "hypothyroid",
            "hyperthyroid", "pcos", "hormone", "insulin", "frequent urination",
            "excessive thirst", "weight gain", "weight loss", "hba1c"
        ],
        "conditions": [
            {"name": "Type 2 Diabetes / Prediabetes", "base_prob": 72, "triggers": ["diabetes", "sugar", "blood sugar", "madhumeh", "frequent urination", "excessive thirst", "hba1c"]},
            {"name": "Thyroid Disorder (Hypo/Hyperthyroidism)", "base_prob": 60, "triggers": ["thyroid", "hypothyroid", "hyperthyroid", "weight gain", "weight loss", "fatigue"]},
            {"name": "PCOS / Hormonal Metabolic Imbalance", "base_prob": 45, "triggers": ["pcos", "hormone", "weight gain"]},
        ],
        "suggested_tests": ["HbA1c", "Fasting & Post-Prandial Blood Sugar", "Thyroid Profile (TSH, T3, T4)"],
        "urgency": "Routine (Prompt if blood sugar > 300 mg/dL or dizziness)",
        "red_flags": ["unconscious", "ketones", "fruity breath"],
    },
    {
        "specialty": "Neurology",
        "category_label": "Brain, Nerves, Headache & Spine",
        "keywords": [
            "migraine", "headache", "sir dard", "sar dard", "vertigo", "chakkar",
            "dizziness", "seizure", "epilepsy", "fits", "nerve", "numbness",
            "tingling", "paralysis", "stroke", "memory", "tremor", "dimag"
        ],
        "conditions": [
            {"name": "Migraine / Tension Headache", "base_prob": 68, "triggers": ["migraine", "headache", "sir dard", "sar dard"]},
            {"name": "Vertigo / Vestibular Dizziness", "base_prob": 52, "triggers": ["vertigo", "chakkar", "dizziness"]},
            {"name": "Peripheral Neuropathy / Nerve Compression", "base_prob": 45, "triggers": ["nerve", "numbness", "tingling", "tremor"]},
        ],
        "suggested_tests": ["Neurological Exam", "MRI / CT Brain (if advised)", "Vitamin B12 & D3 Levels"],
        "urgency": "Prompt (Emergency if sudden face droop, slurred speech, or one-sided weakness)",
        "red_flags": ["paralysis", "slurred speech", "one side weak", "seizure", "stroke", "sudden worst headache"],
    },
    {
        "specialty": "Orthopedics",
        "category_label": "Bones, Joints, Knee & Back Pain",
        "keywords": [
            "knee pain", "back pain", "kamar dard", "ghutna", "joint pain", "arthritis",
            "fracture", "haddi", "bone", "slip disc", "sciatica", "shoulder pain",
            "neck pain", "sprain", "swelling joint", "orthopedic"
        ],
        "conditions": [
            {"name": "Osteoarthritis / Joint Degeneration", "base_prob": 64, "triggers": ["knee pain", "ghutna", "joint pain", "arthritis", "swelling joint"]},
            {"name": "Lumbar Spondylosis / Slip Disc / Sciatica", "base_prob": 58, "triggers": ["back pain", "kamar dard", "slip disc", "sciatica", "neck pain"]},
            {"name": "Ligament Sprain / Bone Fracture", "base_prob": 45, "triggers": ["fracture", "haddi", "sprain", "shoulder pain"]},
        ],
        "suggested_tests": ["Digital X-Ray", "Vitamin D3 & Calcium", "MRI Spine / Knee (if nerve radiation)"],
        "urgency": "Routine to Prompt (Urgent if trauma/suspected fracture)",
        "red_flags": ["unable to walk", "bone deformity", "loss of bladder control"],
    },
    {
        "specialty": "Dermatology",
        "category_label": "Skin, Hair & Allergy Care",
        "keywords": [
            "skin", "rash", "khujli", "itching", "eczema", "psoriasis", "fungal",
            "ringworm", "daad", "acne", "pimples", "hair fall", "baal", "allergy",
            "hives", "pigmentation", "dandruff"
        ],
        "conditions": [
            {"name": "Fungal Skin Infection (Tinea / Ringworm)", "base_prob": 65, "triggers": ["fungal", "ringworm", "daad", "itching", "khujli", "rash"]},
            {"name": "Contact Dermatitis / Eczema / Skin Allergy", "base_prob": 58, "triggers": ["eczema", "allergy", "rash", "itching", "hives", "skin"]},
            {"name": "Acne Vulgaris / Alopecia (Hair Fall)", "base_prob": 52, "triggers": ["acne", "pimples", "hair fall", "baal", "dandruff"]},
        ],
        "suggested_tests": ["Dermatological Examination", "KOH Fungal Scraping", "IgE Allergy Panel"],
        "urgency": "Routine (Urgent if facial/throat swelling with rash)",
        "red_flags": ["throat swelling", "difficulty swallowing", "blistering all over"],
    },
    {
        "specialty": "Pediatrics",
        "category_label": "Child & Infant Healthcare",
        "keywords": [
            "child", "baby", "infant", "kid", "baccha", "pediatric", "newborn",
            "vaccination", "child fever", "toddler", "son", "daughter"
        ],
        "conditions": [
            {"name": "Pediatric Viral Fever / Upper Respiratory Infection", "base_prob": 66, "triggers": ["child", "baby", "baccha", "child fever", "kid", "toddler"]},
            {"name": "Childhood Nutrition / Growth & Immunization Check", "base_prob": 48, "triggers": ["vaccination", "newborn", "infant", "pediatric"]},
        ],
        "suggested_tests": ["Pediatric Assessment", "CBC (if fever > 48h)", "Growth Chart Review"],
        "urgency": "Prompt (Urgent for infants < 3 months with fever or lethargy)",
        "red_flags": ["infant fever", "not feeding", "lethargic", "fast breathing"],
    },
    {
        "specialty": "Gynecology & Obstetrics",
        "category_label": "Women's Health & Pregnancy Care",
        "keywords": [
            "pregnancy", "pregnant", "period", "periods", "irregular periods", "pcod",
            "pelvic", "menstrual", "menopause", "prenatal", "gynec", "women", "uti"
        ],
        "conditions": [
            {"name": "PCOD / Menstrual Irregularity", "base_prob": 64, "triggers": ["period", "periods", "irregular periods", "pcod", "menstrual"]},
            {"name": "Antenatal / Pregnancy Consultation", "base_prob": 60, "triggers": ["pregnancy", "pregnant", "prenatal"]},
            {"name": "Pelvic Inflammatory / Urinary Tract Check", "base_prob": 45, "triggers": ["pelvic", "uti", "menopause"]},
        ],
        "suggested_tests": ["Pelvic Ultrasound", "Hormonal Profile (LH/FSH/TSH)", "Urine Routine & Culture"],
        "urgency": "Routine to Prompt (Urgent for severe pelvic pain or heavy bleeding in pregnancy)",
        "red_flags": ["heavy bleeding", "severe pelvic pain", "fainting"],
    },
    {
        "specialty": "ENT (Ear, Nose & Throat)",
        "category_label": "Ear, Nose, Throat & Sinus",
        "keywords": [
            "ear", "ear pain", "kaan", "throat", "sore throat", "gala", "tonsil",
            "tonsils", "sinus", "sinusitis", "hearing", "nose", "nasal", "snoring"
        ],
        "conditions": [
            {"name": "Acute Pharyngitis / Tonsillitis", "base_prob": 66, "triggers": ["throat", "sore throat", "gala", "tonsil", "tonsils"]},
            {"name": "Allergic Rhinitis / Sinusitis", "base_prob": 58, "triggers": ["sinus", "sinusitis", "nose", "nasal"]},
            {"name": "Otitis Media (Ear Infection)", "base_prob": 52, "triggers": ["ear", "ear pain", "kaan", "hearing"]},
        ],
        "suggested_tests": ["ENT Otoscopy / Throat Exam", "X-Ray / CT Paranasal Sinuses", "Audiometry"],
        "urgency": "Routine to Prompt",
        "red_flags": ["cannot swallow", "neck swelling"],
    },
    {
        "specialty": "Ophthalmology",
        "category_label": "Eye & Vision Care",
        "keywords": [
            "eye", "ankh", "aankh", "vision", "blurry", "cataract", "motiyabind",
            "glaucoma", "red eye", "conjunctivitis", "itchy eyes", "glasses"
        ],
        "conditions": [
            {"name": "Refractive Error / Digital Eye Strain", "base_prob": 64, "triggers": ["vision", "blurry", "glasses", "eye", "ankh", "aankh"]},
            {"name": "Allergic / Infective Conjunctivitis", "base_prob": 56, "triggers": ["red eye", "conjunctivitis", "itchy eyes"]},
            {"name": "Cataract / Glaucoma Screening", "base_prob": 44, "triggers": ["cataract", "motiyabind", "glaucoma"]},
        ],
        "suggested_tests": ["Visual Acuity & Refraction", "Slit-Lamp Eye Exam", "Intraocular Pressure Check"],
        "urgency": "Prompt (Urgent for sudden vision loss or eye trauma)",
        "red_flags": ["sudden vision loss", "severe eye pain"],
    },
    {
        "specialty": "Psychiatry & Mental Health",
        "category_label": "Mental Health, Stress & Sleep",
        "keywords": [
            "anxiety", "depression", "stress", "insomnia", "sleep", "neend",
            "panic", "panic attack", "ocd", "mood", "sad", "mental", "overthinking"
        ],
        "conditions": [
            {"name": "Generalized Anxiety / Stress Disorder", "base_prob": 66, "triggers": ["anxiety", "stress", "panic", "panic attack", "overthinking"]},
            {"name": "Sleep Disorder (Insomnia)", "base_prob": 55, "triggers": ["insomnia", "sleep", "neend"]},
            {"name": "Depressive / Mood Episode", "base_prob": 48, "triggers": ["depression", "sad", "mood"]},
        ],
        "suggested_tests": ["Clinical Mental Health Evaluation", "Thyroid & Vitamin B12/D3 Screening"],
        "urgency": "Prompt (Seek immediate crisis helpline support if experiencing self-harm thoughts)",
        "red_flags": ["self harm", "suicide"],
    },
    {
        "specialty": "Nephrology & Urology",
        "category_label": "Kidney, Urine & Stone Care",
        "keywords": [
            "kidney", "kidney stone", "pathri", "urine", "urination", "burning urine",
            "uti", "creatinine", "prostate", "blood in urine", "flank pain"
        ],
        "conditions": [
            {"name": "Urinary Tract Infection (UTI)", "base_prob": 65, "triggers": ["urine", "urination", "burning urine", "uti"]},
            {"name": "Renal Calculi (Kidney Stone)", "base_prob": 60, "triggers": ["kidney stone", "pathri", "flank pain", "blood in urine"]},
            {"name": "Chronic Kidney / Prostate Evaluation", "base_prob": 42, "triggers": ["kidney", "creatinine", "prostate"]},
        ],
        "suggested_tests": ["Urine Routine & Culture", "Ultrasound KUB (Kidney-Ureter-Bladder)", "Kidney Function Test (KFT)"],
        "urgency": "Prompt (Urgent if unable to pass urine or severe flank pain with fever)",
        "red_flags": ["unable to pass urine", "high fever with back pain"],
    },
    {
        "specialty": "Dentistry",
        "category_label": "Dental, Tooth & Gum Care",
        "keywords": [
            "tooth", "toothache", "daant", "dental", "gums", "bleeding gums",
            "cavity", "root canal", "wisdom tooth", "jaw pain"
        ],
        "conditions": [
            {"name": "Dental Caries (Cavity) / Pulpitis", "base_prob": 70, "triggers": ["tooth", "toothache", "daant", "cavity", "root canal"]},
            {"name": "Gingivitis / Gum Inflammation", "base_prob": 55, "triggers": ["gums", "bleeding gums"]},
            {"name": "Impacted Wisdom Tooth", "base_prob": 46, "triggers": ["wisdom tooth", "jaw pain"]},
        ],
        "suggested_tests": ["Dental Intraoral X-Ray (IOPA)", "Oral Examination"],
        "urgency": "Routine to Prompt (Urgent if facial swelling)",
        "red_flags": ["severe facial swelling"],
    },
]


def analyze_symptoms(query: str) -> Dict[str, Any]:
    """
    Categorize the user's symptoms or disease query into medical specialties,
    compute likely condition chances, urgency, red flags, and diagnostic tests.
    """
    q = (query or "").strip().lower()
    if not q:
        return {
            "primary_specialty": "General Medicine & Infectious Diseases",
            "secondary_specialties": [],
            "category_label": "General Healthcare Consultation",
            "matched_keywords": [],
            "condition_chances": [
                {"name": "General Health & Preventive Checkup", "probability": 75, "note": "Enter specific symptoms or a disease name for targeted analysis."}
            ],
            "suggested_tests": ["Complete Blood Count (CBC)", "Blood Pressure & Glucose Screening"],
            "urgency": "Routine",
            "red_flag_alert": None,
        }

    scored_categories: List[Tuple[int, Dict[str, Any], List[str]]] = []

    for cat in DISEASE_KNOWLEDGE_BASE:
        hits: List[str] = []
        score = 0
        for kw in cat["keywords"]:
            # Word boundary or multi-word phrase match
            if " " in kw:
                if kw in q:
                    score += 4
                    hits.append(kw)
            else:
                if re.search(rf"\b{re.escape(kw)}\b", q) or kw in q:
                    score += 3 if re.search(rf"\b{re.escape(kw)}\b", q) else 2
                    hits.append(kw)
        if score > 0:
            scored_categories.append((score, cat, hits))

    scored_categories.sort(key=lambda x: x[0], reverse=True)

    if not scored_categories:
        # Fallback to General Medicine
        fallback = DISEASE_KNOWLEDGE_BASE[0]
        return {
            "primary_specialty": fallback["specialty"],
            "secondary_specialties": ["Endocrinology & Diabetology", "Gastroenterology & Hepatology"],
            "category_label": "General Medicine Assessment",
            "matched_keywords": [],
            "condition_chances": [
                {"name": "General / Systemic Condition Evaluation", "probability": 60, "note": "Recommended starting with an MD General Physician for primary diagnosis."},
                {"name": "Viral or Lifestyle-Related Condition", "probability": 40, "note": "Further evaluation based on clinical history."},
            ],
            "suggested_tests": ["Complete Blood Count (CBC)", "Vital Signs & Metabolic Panel"],
            "urgency": "Routine to Prompt",
            "red_flag_alert": None,
        }

    top_score, primary_cat, top_hits = scored_categories[0]
    secondary_specialties = [c[1]["specialty"] for c in scored_categories[1:3]]

    # Calculate condition likelihoods
    condition_chances: List[Dict[str, Any]] = []
    for cond in primary_cat["conditions"]:
        trigger_hits = sum(1 for t in cond["triggers"] if t in q)
        prob = min(92, cond["base_prob"] + trigger_hits * 8)
        if trigger_hits == 0:
            prob = max(25, cond["base_prob"] - 15)
        condition_chances.append(
            {
                "name": cond["name"],
                "probability": prob,
                "note": f"Matched {trigger_hits} key indicator(s)" if trigger_hits else "Possible differential condition",
            }
        )

    # Include top condition from secondary specialty if multi-symptom query
    if len(scored_categories) > 1 and scored_categories[1][0] >= 3:
        sec_cat = scored_categories[1][1]
        sec_cond = sec_cat["conditions"][0]
        condition_chances.append(
            {
                "name": f"{sec_cond['name']} ({sec_cat['specialty']})",
                "probability": min(75, max(35, sec_cond["base_prob"] - 10)),
                "note": "Secondary overlapping symptom category",
            }
        )

    condition_chances.sort(key=lambda x: x["probability"], reverse=True)

    # Check red flags
    red_flag_hits = [rf for rf in primary_cat.get("red_flags", []) if rf in q]
    red_flag_alert = None
    if red_flag_hits:
        red_flag_alert = (
            f"Warning signs detected ({', '.join(red_flag_hits)}). "
            "If symptoms are severe or sudden, please visit the nearest hospital emergency room or call 108/112 immediately."
        )

    return {
        "primary_specialty": primary_cat["specialty"],
        "secondary_specialties": secondary_specialties,
        "category_label": primary_cat["category_label"],
        "matched_keywords": list(dict.fromkeys(top_hits)),
        "condition_chances": condition_chances[:4],
        "suggested_tests": primary_cat["suggested_tests"],
        "urgency": primary_cat["urgency"],
        "red_flag_alert": red_flag_alert,
    }


def rank_doctors(
    doctors: List[Dict[str, Any]],
    analysis: Dict[str, Any],
    query: str,
    user_lat: float,
    user_lon: float,
    min_fee: Optional[int] = None,
    max_fee: Optional[int] = None,
    specialty_filter: Optional[str] = None,
    city_filter: Optional[str] = None,
    strict_budget: bool = False,
    sort_by: str = "ai_score",
) -> Dict[str, Any]:
    """
    Rank doctors using CareConnect's 5-pillar weighted scoring:
    1. Specialty & Disease Match (30 pts)
    2. Proximity / Distance in km (22 pts)
    3. Experience & Patients Treated (20 pts)
    4. Public Reviews & Trust Score (15 pts)
    5. Fee Affordability vs User Budget (13 pts)
    """
    q_lower = (query or "").lower()
    primary_spec = analysis["primary_specialty"]
    secondary_specs = analysis.get("secondary_specialties", [])
    q_tokens = [t for t in re.findall(r"[a-z]{3,}", q_lower)]

    ranked: List[Dict[str, Any]] = []

    for doc in doctors:
        dist_km = haversine_km(user_lat, user_lon, doc["lat"], doc["lon"])
        fee = int(doc["fees"])

        if specialty_filter and specialty_filter.lower() != "all":
            if specialty_filter.lower() not in doc["specialty"].lower():
                continue

        if city_filter and city_filter.lower() != "all":
            if city_filter.lower() not in doc["city"].lower():
                continue

        if strict_budget:
            if min_fee and min_fee > 0 and fee < min_fee:
                continue
            if max_fee and max_fee > 0 and fee > max_fee:
                continue

        # 1. Specialty & Disease Relevance (0..30)
        doc_spec = doc["specialty"]
        doc_diseases = doc["specialized_diseases"].lower()
        if doc_spec == primary_spec:
            spec_score = 24.0
        elif doc_spec in secondary_specs:
            spec_score = 16.0
        elif doc_spec == "General Medicine & Infectious Diseases":
            spec_score = 11.0
        else:
            spec_score = 3.0

        disease_hits = sum(1 for tok in q_tokens if tok in doc_diseases)
        disease_bonus = min(6.0, disease_hits * 2.0)
        relevance_pts = round(min(30.0, spec_score + disease_bonus), 1)

        # 2. Proximity / Distance (0..22)
        # < 3 km => ~22, 10 km => ~18, 30 km => ~12, 200+ km => ~2
        if dist_km <= 2.0:
            proximity_pts = 22.0
        elif dist_km <= 15.0:
            proximity_pts = round(22.0 - (dist_km - 2.0) * 0.45, 1)
        elif dist_km <= 60.0:
            proximity_pts = round(16.15 - (dist_km - 15.0) * 0.2, 1)
        else:
            proximity_pts = round(max(1.5, 7.15 * math.exp(-(dist_km - 60.0) / 350.0)), 1)

        # 3. Experience & Patients Treated (0..20)
        exp_pts = min(11.0, (doc["experience_years"] / 22.0) * 11.0)
        pat_pts = min(9.0, (math.log10(max(10, doc["patients_treated"])) / 4.6) * 9.0)
        experience_pts = round(exp_pts + pat_pts, 1)

        # 4. Public Reviews & Trust Rating (0..15)
        rating_norm = max(0.0, (float(doc["rating"]) - 3.0) / 2.0)  # 3.0..5.0 -> 0..1
        rev_conf = min(1.0, (doc["review_count"] + 5) / 100.0)
        review_pts = round(rating_norm * 11.5 + rev_conf * 3.5, 1)

        # 5. Fee Affordability (0..13)
        if max_fee and max_fee > 0:
            if fee <= max_fee:
                # Within budget: lower fee gets slightly higher affordability score
                ratio = fee / max_fee
                fee_pts = round(13.0 - ratio * 2.5, 1)
            else:
                over_ratio = (fee - max_fee) / max_fee
                fee_pts = round(max(1.0, 9.5 - over_ratio * 8.0), 1)
        else:
            # Without specified cap, moderately reward accessible fees
            fee_pts = round(max(4.0, 13.0 - (fee / 1500.0) * 7.0), 1)

        total_score = round(relevance_pts + proximity_pts + experience_pts + review_pts + fee_pts, 1)
        total_score = min(99.0, max(15.0, total_score))

        # Budget badge
        within_min = True if (not min_fee or min_fee <= 0 or fee >= min_fee) else False
        within_max = True if (not max_fee or max_fee <= 0 or fee <= max_fee) else False
        within_budget = within_min and within_max

        ranked.append(
            {
                **doc,
                "distance_km": dist_km,
                "within_budget": within_budget,
                "ai_score": total_score,
                "score_breakdown": {
                    "specialty_match": round((relevance_pts / 30.0) * 100),
                    "proximity": round((proximity_pts / 22.0) * 100),
                    "experience_and_patients": round((experience_pts / 20.0) * 100),
                    "public_reviews": round((review_pts / 15.0) * 100),
                    "fee_affordability": round((fee_pts / 13.0) * 100),
                },
            }
        )

    # Sort based on user preference or AI Score
    if sort_by == "distance":
        ranked.sort(key=lambda d: (d["distance_km"], -d["ai_score"]))
    elif sort_by == "fees_low":
        ranked.sort(key=lambda d: (d["fees"], -d["ai_score"]))
    elif sort_by == "experience":
        ranked.sort(key=lambda d: (-d["experience_years"], -d["patients_treated"]))
    elif sort_by == "rating":
        ranked.sort(key=lambda d: (-d["rating"], -d["review_count"]))
    else:
        ranked.sort(key=lambda d: (-d["ai_score"], d["distance_km"]))

    # Assign ranks and build AI "Whom to Choose" recommendation
    for idx, doc in enumerate(ranked, start=1):
        doc["rank"] = idx

    recommendation = build_whom_to_choose(ranked, analysis, max_fee)

    return {
        "doctors": ranked,
        "recommendation": recommendation,
        "total_matched": len(ranked),
    }


def build_whom_to_choose(
    ranked: List[Dict[str, Any]],
    analysis: Dict[str, Any],
    max_fee: Optional[int],
) -> Dict[str, Any]:
    """Generate human-friendly AI guidance explaining which doctor the patient should choose and why."""
    if not ranked:
        return {
            "headline": "No doctors matched within your strict budget filter.",
            "summary": "Try increasing your maximum consultation fee or turning off strict budget filtering to view nearby specialists.",
            "top_pick_id": None,
            "nearest_pick_id": None,
            "budget_pick_id": None,
        }

    # Filter to relevant specialty when available for clearer badges
    primary_spec = analysis["primary_specialty"]
    relevant_pool = [d for d in ranked if d["specialty"] == primary_spec] or ranked

    top_pick = ranked[0]
    nearest_pick = min(relevant_pool, key=lambda d: d["distance_km"])
    budget_pick = min(relevant_pool, key=lambda d: d["fees"])

    budget_note = (
        f"fits comfortably within your ₹{max_fee} budget"
        if (max_fee and top_pick["within_budget"])
        else (f"is slightly above your ₹{max_fee} cap (₹{top_pick['fees']})" if max_fee else f"charges ₹{top_pick['fees']}")
    )

    summary_parts = [
        f"For your condition ({analysis['category_label']}), **{top_pick['name']}** ({top_pick['qualification']}) is our #1 AI-recommended specialist with a **{top_pick['ai_score']}/100 CareConnect Score**.",
        f"They bring **{top_pick['experience_years']} years of experience**, have treated **{top_pick['patients_treated']:,}+ patients**, hold a **{top_pick['rating']}★** rating ({top_pick['review_count']} reviews), are **{top_pick['distance_km']} km** away, and their consultation fee (₹{top_pick['fees']}) {budget_note}.",
    ]

    if nearest_pick["id"] != top_pick["id"]:
        summary_parts.append(
            f"If you want the closest visit right now, **{nearest_pick['name']}** is only **{nearest_pick['distance_km']} km** away in {nearest_pick['locality']} (₹{nearest_pick['fees']})."
        )
    if budget_pick["id"] not in (top_pick["id"], nearest_pick["id"]):
        summary_parts.append(
            f"For the most economical specialist option, **{budget_pick['name']}** offers consultations at **₹{budget_pick['fees']}**."
        )

    return {
        "headline": f"Recommended: {top_pick['name']} ({top_pick['specialty']})",
        "summary": " ".join(summary_parts),
        "top_pick_id": top_pick["id"],
        "nearest_pick_id": nearest_pick["id"],
        "budget_pick_id": budget_pick["id"],
    }
