"""
SQLite Database layer for CareConnect.
Stores verified doctors, patient reviews, and consultation booking requests.
Can be swapped for MongoDB (see requirements.txt) via the repository functions below.
"""

import hashlib
import hmac
import os
import secrets
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "careconnect.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialty TEXT NOT NULL,
            specialized_diseases TEXT NOT NULL,
            qualification TEXT NOT NULL,
            experience_years INTEGER NOT NULL,
            patients_treated INTEGER NOT NULL,
            fees INTEGER NOT NULL,
            clinic_name TEXT NOT NULL,
            address TEXT NOT NULL,
            city TEXT NOT NULL,
            locality TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            phone TEXT NOT NULL,
            email TEXT DEFAULT '',
            languages TEXT NOT NULL,
            availability TEXT NOT NULL,
            rating REAL DEFAULT 4.5,
            review_count INTEGER DEFAULT 0,
            verified INTEGER DEFAULT 1,
            created_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id INTEGER NOT NULL,
            patient_name TEXT NOT NULL,
            rating INTEGER NOT NULL,
            comment TEXT NOT NULL,
            condition_treated TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY (doctor_id) REFERENCES doctors(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS consultations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id INTEGER NOT NULL,
            patient_name TEXT NOT NULL,
            patient_phone TEXT NOT NULL,
            symptoms TEXT NOT NULL,
            preferred_date TEXT NOT NULL,
            status TEXT DEFAULT 'Confirmed',
            created_at TEXT NOT NULL,
            FOREIGN KEY (doctor_id) REFERENCES doctors(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('patient', 'doctor', 'admin')),
            phone TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )

    conn.commit()

    # Seed initial doctors if empty
    cur.execute("SELECT COUNT(*) FROM doctors")
    count = cur.fetchone()[0]
    if count == 0:
        seed_initial_data(conn)

    # Seed demo Patient, Doctor & Admin accounts if empty
    cur.execute("SELECT COUNT(*) FROM users")
    u_count = cur.fetchone()[0]
    if u_count == 0:
        seed_demo_users(conn)

    conn.close()


def hash_password(password: str, salt: Optional[str] = None) -> str:
    s = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), s.encode("utf-8"), 100000)
    return f"{s}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        s, hex_dk = stored_hash.split("$", 1)
        expected = hash_password(password, s)
        return hmac.compare_digest(expected, stored_hash)
    except Exception:
        return False


def seed_demo_users(conn: sqlite3.Connection) -> None:
    now = datetime.utcnow().isoformat()
    demo_users = [
        ("Aarav Sharma", "patient@careconnect.in", hash_password("patient123"), "patient", "+91-98390-10001", now),
        ("Dr. Rajeshwar Mishra", "doctor@careconnect.in", hash_password("doctor123"), "doctor", "+91-98390-11221", now),
        ("CareConnect Admin", "admin@careconnect.in", hash_password("admin123"), "admin", "+91-98390-99999", now),
    ]
    conn.cursor().executemany(
        """
        INSERT INTO users (full_name, email, password_hash, role, phone, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        demo_users,
    )
    conn.commit()


def seed_initial_data(conn: sqlite3.Connection) -> None:
    now = datetime.utcnow().isoformat()
    doctors_seed = [
        # --- LUCKNOW DOCTORS (rich local coverage across specialties & budgets) ---
        (
            "Dr. Rajeshwar Mishra",
            "General Medicine & Infectious Diseases",
            "Fever, Dengue, Typhoid, Malaria, Viral Infection, Chikungunya, Weakness, Seasonal Flu, Headache",
            "MBBS, MD (General Medicine) - KGMU Lucknow",
            18,
            24500,
            400,
            "Awadh Care Polyclinic",
            "B-14, Vibhuti Khand, Gomti Nagar, Lucknow, UP 226010",
            "Lucknow",
            "Gomti Nagar",
            26.8545,
            81.0085,
            "+91-98390-11221",
            "dr.mishra@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 9:30 AM - 2:00 PM, 5:30 PM - 8:30 PM",
            4.8,
            184,
            1,
            now,
        ),
        (
            "Dr. Ananya Verma",
            "General Medicine & Infectious Diseases",
            "Viral Fever, Cold, Cough, Body Ache, Typhoid, Stomach Flu, Fatigue, Blood Pressure",
            "MBBS, DNB (Internal Medicine)",
            9,
            9200,
            250,
            "Janata Swasthya Kendra",
            "22, Ashok Marg, Hazratganj, Lucknow, UP 226001",
            "Lucknow",
            "Hazratganj",
            26.8492,
            80.9498,
            "+91-94150-33412",
            "ananya.verma@careconnect.in",
            "Hindi, English",
            "Mon-Sun: 10:00 AM - 6:00 PM",
            4.6,
            96,
            1,
            now,
        ),
        (
            "Dr. Arvind Kumar Srivastava",
            "Cardiology",
            "Chest Pain, High Blood Pressure, Hypertension, Heart Disease, Angina, Palpitations, Cholesterol, Arrhythmia",
            "MBBS, MD, DM (Cardiology) - SGPGI",
            22,
            31000,
            900,
            "Gomti Heart & Vascular Institute",
            "Plot 8, Viraj Khand, Gomti Nagar, Lucknow, UP 226010",
            "Lucknow",
            "Gomti Nagar",
            26.8448,
            81.0160,
            "+91-98391-55001",
            "dr.srivastava@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 10:00 AM - 4:00 PM",
            4.9,
            242,
            1,
            now,
        ),
        (
            "Dr. Farhan Siddiqui",
            "Cardiology",
            "Hypertension, Chest Discomfort, Breathlessness, ECG Evaluation, Cardiac Prevention, High Cholesterol",
            "MBBS, MD, DNB (Cardiology)",
            12,
            11800,
            550,
            "City Heart Clinic",
            "Sector G, Aliganj, Near Kapoorthala Crossing, Lucknow, UP 226024",
            "Lucknow",
            "Aliganj",
            26.8935,
            80.9460,
            "+91-99350-77410",
            "farhan.cardio@careconnect.in",
            "Hindi, Urdu, English",
            "Mon-Sat: 11:00 AM - 2:30 PM, 6:00 PM - 8:30 PM",
            4.7,
            118,
            1,
            now,
        ),
        (
            "Dr. Meenakshi Tiwari",
            "Pulmonology & Respiratory Care",
            "Asthma, Chronic Cough, Bronchitis, Tuberculosis, Pneumonia, Shortness of Breath, Wheezing, Allergy",
            "MBBS, MD (Pulmonary Medicine)",
            14,
            15400,
            500,
            "Swastha Breath & Chest Clinic",
            "C-42, Sector 14, Indira Nagar, Lucknow, UP 226016",
            "Lucknow",
            "Indira Nagar",
            26.8780,
            80.9942,
            "+91-94501-88920",
            "meenakshi.pulmo@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 10:00 AM - 1:30 PM, 5:00 PM - 8:00 PM",
            4.8,
            132,
            1,
            now,
        ),
        (
            "Dr. Vivek Tandon",
            "Gastroenterology & Hepatology",
            "Stomach Pain, Acidity, Gastritis, Jaundice, Fatty Liver, Ulcer, Diarrhea, Constipation, IBS, Hepatitis",
            "MBBS, MD, DM (Gastroenterology)",
            16,
            19800,
            700,
            "Lucknow Gastro & Liver Centre",
            "112, Mahatma Gandhi Marg, Hazratganj, Lucknow, UP 226001",
            "Lucknow",
            "Hazratganj",
            26.8452,
            80.9440,
            "+91-98392-44123",
            "vivek.gastro@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 11:00 AM - 5:00 PM",
            4.8,
            165,
            1,
            now,
        ),
        (
            "Dr. Shalini Gupta",
            "Endocrinology & Diabetology",
            "Diabetes, High Blood Sugar, Thyroid, Hypothyroidism, PCOS, Hormonal Imbalance, Obesity, Insulin Resistance",
            "MBBS, MD, DM (Endocrinology)",
            13,
            16200,
            600,
            "Madhumeh & Thyroid Care Clinic",
            "B-1/18, Mahanagar Extension, Lucknow, UP 226006",
            "Lucknow",
            "Mahanagar",
            26.8760,
            80.9595,
            "+91-99190-22114",
            "shalini.endo@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 9:30 AM - 2:00 PM, 5:00 PM - 7:30 PM",
            4.7,
            141,
            1,
            now,
        ),
        (
            "Dr. Pradeep Chaturvedi",
            "Orthopedics",
            "Knee Pain, Back Pain, Arthritis, Slip Disc, Fracture, Joint Swelling, Sciatica, Shoulder Pain",
            "MBBS, MS (Orthopedics)",
            19,
            22300,
            500,
            "Awadh Bone & Joint Hospital",
            "14, Kanpur Road, Alambagh, Lucknow, UP 226005",
            "Lucknow",
            "Alambagh",
            26.8140,
            80.9052,
            "+91-98380-66541",
            "pradeep.ortho@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 10:00 AM - 3:00 PM, 6:00 PM - 8:30 PM",
            4.7,
            159,
            1,
            now,
        ),
        (
            "Dr. Neha Agarwal",
            "Dermatology",
            "Skin Rash, Fungal Infection, Acne, Eczema, Psoriasis, Hair Fall, Allergy, Ringworm, Pigmentation",
            "MBBS, MD (Dermatology, Venereology & Leprology)",
            10,
            13500,
            450,
            "DermaGlow Skin & Hair Clinic",
            "3/21, Patrakar Puram, Gomti Nagar, Lucknow, UP 226010",
            "Lucknow",
            "Gomti Nagar",
            26.8520,
            80.9960,
            "+91-97940-12009",
            "neha.derm@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 11:00 AM - 7:00 PM",
            4.8,
            174,
            1,
            now,
        ),
        (
            "Dr. Sanjay Saxena",
            "Neurology",
            "Migraine, Severe Headache, Vertigo, Dizziness, Seizures, Epilepsy, Nerve Pain, Paralysis, Stroke Recovery",
            "MBBS, MD, DM (Neurology)",
            17,
            18100,
            800,
            "NeuroCare Lucknow Clinic",
            "56, Rana Pratap Marg, Hazratganj, Lucknow, UP 226001",
            "Lucknow",
            "Hazratganj",
            26.8475,
            80.9525,
            "+91-94151-99881",
            "sanjay.neuro@careconnect.in",
            "Hindi, English",
            "Mon-Fri: 10:30 AM - 4:30 PM, Sat: 10:30 AM - 2:00 PM",
            4.9,
            148,
            1,
            now,
        ),
        (
            "Dr. Ritu Bajpai",
            "Pediatrics",
            "Child Fever, Infant Cough, Vaccination, Child Nutrition, Pediatric Diarrhea, Newborn Care, Tonsils",
            "MBBS, MD (Pediatrics)",
            15,
            26000,
            400,
            "LittleSteps Child Clinic",
            "D-18, Ashiyana Colony, Lucknow, UP 226012",
            "Lucknow",
            "Ashiyana",
            26.7895,
            80.9205,
            "+91-98395-41002",
            "ritu.peds@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 9:30 AM - 1:30 PM, 5:00 PM - 8:00 PM",
            4.9,
            210,
            1,
            now,
        ),
        (
            "Dr. Kavita Singh",
            "Gynecology & Obstetrics",
            "Pregnancy Care, Irregular Periods, PCOD, Pelvic Pain, Prenatal Checkup, UTI, Menopause",
            "MBBS, MS (Obstetrics & Gynecology)",
            14,
            17200,
            500,
            "Matritva Women's Wellness",
            "Sector H, Aliganj, Lucknow, UP 226024",
            "Lucknow",
            "Aliganj",
            26.8975,
            80.9430,
            "+91-94500-51234",
            "kavita.gyn@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 10:30 AM - 2:30 PM, 5:30 PM - 8:00 PM",
            4.8,
            167,
            1,
            now,
        ),
        (
            "Dr. Alok Pandey",
            "ENT (Ear, Nose & Throat)",
            "Ear Pain, Sore Throat, Sinusitis, Tonsillitis, Hearing Loss, Nasal Congestion, Vertigo",
            "MBBS, MS (ENT)",
            11,
            12400,
            350,
            "Surya ENT & Sinus Centre",
            "18, Chowk Main Road, Lucknow, UP 226003",
            "Lucknow",
            "Chowk",
            26.8668,
            80.9110,
            "+91-99352-33210",
            "alok.ent@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 10:00 AM - 2:00 PM, 5:00 PM - 8:00 PM",
            4.6,
            92,
            1,
            now,
        ),
        (
            "Dr. Rohit Malhotra",
            "Ophthalmology",
            "Blurry Vision, Red Eyes, Cataract, Glaucoma, Eye Pain, Dry Eyes, Conjunctivitis",
            "MBBS, MS (Ophthalmology)",
            16,
            21500,
            400,
            "Drishti Netralaya",
            "4/11, Vishal Khand, Gomti Nagar, Lucknow, UP 226010",
            "Lucknow",
            "Gomti Nagar",
            26.8510,
            81.0010,
            "+91-98390-88776",
            "rohit.eye@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 9:30 AM - 6:00 PM",
            4.8,
            154,
            1,
            now,
        ),
        (
            "Dr. Pooja Awasthi",
            "Psychiatry & Mental Health",
            "Anxiety, Depression, Insomnia, Panic Attack, Stress, OCD, Mood Disorders",
            "MBBS, MD (Psychiatry)",
            9,
            7800,
            600,
            "Manas Mind Care Clinic",
            "21, Sapru Marg, Hazratganj, Lucknow, UP 226001",
            "Lucknow",
            "Hazratganj",
            26.8485,
            80.9480,
            "+91-99180-45011",
            "pooja.mind@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 11:00 AM - 6:30 PM",
            4.7,
            88,
            1,
            now,
        ),
        (
            "Dr. Harishankar Yadav",
            "Nephrology & Urology",
            "Kidney Stone, Urinary Tract Infection, Burning Urination, Kidney Disease, High Creatinine, Prostate",
            "MBBS, MS, MCh (Urology)",
            15,
            14900,
            650,
            "Gomti Kidney & Stone Clinic",
            "19, Sector 8, Indira Nagar, Lucknow, UP 226016",
            "Lucknow",
            "Indira Nagar",
            26.8750,
            80.9980,
            "+91-94153-77220",
            "harish.uro@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 10:00 AM - 3:00 PM",
            4.7,
            119,
            1,
            now,
        ),
        (
            "Dr. Swati Kapoor",
            "Dentistry",
            "Toothache, Bleeding Gums, Cavity, Root Canal, Wisdom Tooth, Dental Cleaning, Jaw Pain",
            "BDS, MDS (Endodontics)",
            8,
            8500,
            300,
            "SmileBright Dental Studio",
            "B-8, Mahanagar, Lucknow, UP 226006",
            "Lucknow",
            "Mahanagar",
            26.8772,
            80.9570,
            "+91-98398-10203",
            "swati.dental@careconnect.in",
            "Hindi, English",
            "Mon-Sun: 10:00 AM - 8:00 PM",
            4.8,
            127,
            1,
            now,
        ),

        # --- DELHI NCR DOCTORS ---
        (
            "Dr. Vikramaditya Nair",
            "Cardiology",
            "Chest Pain, Heart Attack Prevention, Hypertension, Coronary Artery Disease, Palpitations, Cholesterol",
            "MBBS, MD, DM (Cardiology) - AIIMS Delhi",
            24,
            38000,
            1200,
            "Saket Heart Care Centre",
            "Press Enclave Marg, Saket, New Delhi, DL 110017",
            "New Delhi",
            "Saket",
            28.5270,
            77.2110,
            "+91-98110-44551",
            "vikram.cardio@careconnect.in",
            "English, Hindi, Malayalam",
            "Mon-Sat: 9:30 AM - 4:30 PM",
            4.9,
            312,
            1,
            now,
        ),
        (
            "Dr. Sunita Bhardwaj",
            "General Medicine & Infectious Diseases",
            "Fever, Dengue, Viral Infection, Diabetes Screening, Thyroid, Headache, Body Ache, Typhoid",
            "MBBS, MD (Internal Medicine)",
            14,
            19500,
            500,
            "Delhi Polyclinic & Diagnostics",
            "Block G, Connaught Place, New Delhi, DL 110001",
            "New Delhi",
            "Connaught Place",
            28.6320,
            77.2180,
            "+91-98101-77234",
            "sunita.med@careconnect.in",
            "Hindi, English, Punjabi",
            "Mon-Sat: 9:00 AM - 7:00 PM",
            4.7,
            178,
            1,
            now,
        ),
        (
            "Dr. Manish Khurana",
            "Orthopedics",
            "Back Pain, Knee Arthritis, Sports Injury, Fracture, Cervical Spondylosis, Joint Pain",
            "MBBS, MS (Orthopedics)",
            16,
            21000,
            700,
            "Dwarka Ortho & Spine Clinic",
            "Sector 12, Dwarka, New Delhi, DL 110078",
            "New Delhi",
            "Dwarka",
            28.5915,
            77.0430,
            "+91-98990-12345",
            "manish.ortho@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 10:00 AM - 2:00 PM, 5:30 PM - 8:30 PM",
            4.8,
            143,
            1,
            now,
        ),
        (
            "Dr. Priya Deshmukh",
            "Dermatology",
            "Eczema, Acne, Fungal Skin Infection, Hair Fall, Allergy, Psoriasis",
            "MBBS, MD (Dermatology)",
            11,
            14200,
            600,
            "ClearSkin Noida Clinic",
            "Sector 18, Noida, UP 201301",
            "Noida",
            "Sector 18",
            28.5708,
            77.3261,
            "+91-98180-66552",
            "priya.derm@careconnect.in",
            "Hindi, English, Marathi",
            "Mon-Sat: 10:30 AM - 7:00 PM",
            4.7,
            121,
            1,
            now,
        ),

        # --- MUMBAI DOCTORS ---
        (
            "Dr. Siddharth Kulkarni",
            "Cardiology",
            "Hypertension, Chest Tightness, Arrhythmia, Heart Failure Management, Cholesterol",
            "MBBS, MD, DM (Cardiology) - KEM Mumbai",
            20,
            29000,
            1100,
            "Bandra Cardiac & Wellness",
            "Hill Road, Bandra West, Mumbai, MH 400050",
            "Mumbai",
            "Bandra",
            19.0560,
            72.8310,
            "+91-98201-55321",
            "siddharth.cardio@careconnect.in",
            "English, Marathi, Hindi",
            "Mon-Sat: 10:00 AM - 5:00 PM",
            4.9,
            255,
            1,
            now,
        ),
        (
            "Dr. Ayesha Merchant",
            "General Medicine & Infectious Diseases",
            "Monsoon Fever, Malaria, Dengue, Viral Cough, Stomach Infection, Weakness",
            "MBBS, MD (General Medicine)",
            12,
            16800,
            450,
            "Andheri Health First Clinic",
            "Lokhandwala Complex, Andheri West, Mumbai, MH 400053",
            "Mumbai",
            "Andheri",
            19.1415,
            72.8260,
            "+91-98210-99112",
            "ayesha.med@careconnect.in",
            "English, Hindi, Gujarati, Marathi",
            "Mon-Sat: 9:30 AM - 2:00 PM, 5:00 PM - 8:30 PM",
            4.7,
            162,
            1,
            now,
        ),
        (
            "Dr. Rohan Joshi",
            "Gastroenterology & Hepatology",
            "Acidity, Gastritis, Liver Disease, Jaundice, IBS, Abdominal Pain, Constipation",
            "MBBS, MD, DM (Gastroenterology)",
            14,
            15900,
            850,
            "Dadar Digestive Care",
            "Shivaji Park, Dadar West, Mumbai, MH 400028",
            "Mumbai",
            "Dadar",
            19.0269,
            72.8380,
            "+91-98204-22449",
            "rohan.gastro@careconnect.in",
            "Marathi, English, Hindi",
            "Mon-Sat: 11:00 AM - 6:00 PM",
            4.8,
            139,
            1,
            now,
        ),

        # --- BENGALURU DOCTORS ---
        (
            "Dr. Karthik Subramanian",
            "Endocrinology & Diabetology",
            "Type 2 Diabetes, Thyroid Disorders, PCOS, Prediabetes, Metabolic Syndrome",
            "MBBS, MD, DM (Endocrinology) - NIMHANS/St. John's",
            15,
            21400,
            750,
            "Koramangala Sugar & Thyroid Clinic",
            "80 Feet Road, 4th Block, Koramangala, Bengaluru, KA 560034",
            "Bengaluru",
            "Koramangala",
            12.9355,
            77.6248,
            "+91-98450-11889",
            "karthik.endo@careconnect.in",
            "English, Kannada, Tamil, Hindi",
            "Mon-Sat: 9:30 AM - 5:30 PM",
            4.9,
            204,
            1,
            now,
        ),
        (
            "Dr. Deepika Rao",
            "Pulmonology & Respiratory Care",
            "Asthma, Allergic Rhinitis, Chronic Cough, Sleep Apnea, Bronchitis, Breathing Difficulty",
            "MBBS, MD (Respiratory Medicine)",
            11,
            12900,
            650,
            "Indiranagar Chest & Allergy Care",
            "100 Feet Road, Indiranagar, Bengaluru, KA 560038",
            "Bengaluru",
            "Indiranagar",
            12.9780,
            77.6405,
            "+91-99001-44332",
            "deepika.pulmo@careconnect.in",
            "English, Kannada, Hindi, Telugu",
            "Mon-Sat: 10:00 AM - 6:00 PM",
            4.8,
            135,
            1,
            now,
        ),

        # --- HYDERABAD, CHENNAI, KOLKATA, PUNE, JAIPUR ---
        (
            "Dr. Srinivas Reddy",
            "General Medicine & Infectious Diseases",
            "Dengue, Viral Fever, Typhoid, Diabetes Check, Hypertension, Fatigue",
            "MBBS, MD (General Medicine)",
            16,
            23400,
            400,
            "Banjara Hills Family Clinic",
            "Road No. 12, Banjara Hills, Hyderabad, TS 500034",
            "Hyderabad",
            "Banjara Hills",
            17.4126,
            78.4398,
            "+91-98480-77661",
            "srinivas.med@careconnect.in",
            "Telugu, English, Hindi",
            "Mon-Sat: 9:00 AM - 2:00 PM, 5:30 PM - 8:30 PM",
            4.8,
            188,
            1,
            now,
        ),
        (
            "Dr. Lakshmi Narayanan",
            "Neurology",
            "Migraine, Headache, Stroke Care, Epilepsy, Neuropathy, Vertigo",
            "MBBS, MD, DM (Neurology)",
            19,
            22000,
            800,
            "Chennai Neuro Sciences Centre",
            "G.N. Chetty Road, T. Nagar, Chennai, TN 600017",
            "Chennai",
            "T Nagar",
            13.0425,
            80.2360,
            "+91-98401-22334",
            "lakshmi.neuro@careconnect.in",
            "Tamil, English",
            "Mon-Sat: 10:00 AM - 5:00 PM",
            4.9,
            196,
            1,
            now,
        ),
        (
            "Dr. Subhajit Chatterjee",
            "Gastroenterology & Hepatology",
            "Gastritis, Acidity, Stomach Ulcer, Liver Care, Diarrhea, Jaundice",
            "MBBS, MD, DM (Gastroenterology)",
            17,
            20500,
            600,
            "Bengal Gastro Clinic",
            "Sector I, Salt Lake, Kolkata, WB 700064",
            "Kolkata",
            "Salt Lake",
            22.5872,
            88.4150,
            "+91-98300-65432",
            "subhajit.gastro@careconnect.in",
            "Bengali, English, Hindi",
            "Mon-Sat: 10:00 AM - 3:00 PM, 6:00 PM - 8:00 PM",
            4.8,
            172,
            1,
            now,
        ),
        (
            "Dr. Snehal Patwardhan",
            "Gynecology & Obstetrics",
            "PCOD, Pregnancy Care, Irregular Periods, Fertility Guidance, Pelvic Pain",
            "MBBS, MS (OBGYN)",
            13,
            15800,
            550,
            "Koregaon Women's Care",
            "Lane 7, Koregaon Park, Pune, MH 411001",
            "Pune",
            "Koregaon Park",
            18.5365,
            73.8942,
            "+91-98220-11990",
            "snehal.gyn@careconnect.in",
            "Marathi, English, Hindi",
            "Mon-Sat: 10:00 AM - 6:00 PM",
            4.8,
            151,
            1,
            now,
        ),
        (
            "Dr. Mahendra Rathore",
            "Orthopedics",
            "Joint Pain, Knee Replacement Consult, Back Pain, Arthritis, Fracture",
            "MBBS, MS (Orthopedics)",
            21,
            27400,
            500,
            "PinkCity Ortho Care",
            "JLN Marg, Malviya Nagar, Jaipur, RJ 302017",
            "Jaipur",
            "Malviya Nagar",
            26.8555,
            75.8235,
            "+91-98290-33445",
            "mahendra.ortho@careconnect.in",
            "Hindi, English",
            "Mon-Sat: 9:30 AM - 2:30 PM, 5:30 PM - 8:00 PM",
            4.8,
            189,
            1,
            now,
        ),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO doctors (
            name, specialty, specialized_diseases, qualification,
            experience_years, patients_treated, fees, clinic_name,
            address, city, locality, lat, lon, phone, email,
            languages, availability, rating, review_count, verified, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        doctors_seed,
    )

    # Seed sample authentic patient reviews
    sample_reviews = [
        (1, "Amitabh S.", 5, "Diagnosed dengue early and guided exact hydration and CBC monitoring. Very calm and honest fee.", "Dengue / High Fever", now),
        (1, "Priyanka D.", 5, "Very experienced doctor in Gomti Nagar. Explains reports patiently without unnecessary tests.", "Viral Fever", now),
        (2, "Rakesh M.", 5, "Affordable ₹250 consultation right in Hazratganj. Cured my persistent viral fever in 3 days.", "Viral Fever & Cough", now),
        (3, "Suresh K.", 5, "Top cardiologist in Lucknow. Managed my father's high BP and chest pain safely.", "Hypertension & Chest Pain", now),
        (5, "Neha T.", 5, "Best pulmonologist for asthma. My breathing improved within a week of her inhaler plan.", "Asthma", now),
        (6, "Vikas P.", 5, "Solved my chronic acidity and fatty liver issues with clear diet and medicine guidance.", "Acidity & Gastritis", now),
        (8, "Harsh V.", 5, "Saved me from unnecessary surgery for slip disc through proper physiotherapy and medication.", "Back Pain / Slip Disc", now),
    ]
    cur.executemany(
        """
        INSERT INTO reviews (doctor_id, patient_name, rating, comment, condition_treated, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        sample_reviews,
    )
    conn.commit()


def list_doctors() -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM doctors ORDER BY rating DESC, experience_years DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_doctor(doctor_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM doctors WHERE id = ?", (doctor_id,)).fetchone()
    if not row:
        conn.close()
        return None
    doc = dict(row)
    reviews = conn.execute(
        "SELECT * FROM reviews WHERE doctor_id = ? ORDER BY id DESC", (doctor_id,)
    ).fetchall()
    doc["reviews"] = [dict(rv) for rv in reviews]
    conn.close()
    return doc


def create_doctor(data: Dict[str, Any]) -> Dict[str, Any]:
    conn = get_connection()
    now = datetime.utcnow().isoformat()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO doctors (
            name, specialty, specialized_diseases, qualification,
            experience_years, patients_treated, fees, clinic_name,
            address, city, locality, lat, lon, phone, email,
            languages, availability, rating, review_count, verified, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data["name"],
            data["specialty"],
            data["specialized_diseases"],
            data["qualification"],
            int(data["experience_years"]),
            int(data["patients_treated"]),
            int(data["fees"]),
            data["clinic_name"],
            data["address"],
            data["city"],
            data["locality"],
            float(data["lat"]),
            float(data["lon"]),
            data["phone"],
            data.get("email", ""),
            data.get("languages", "Hindi, English"),
            data["availability"],
            4.5,  # Initial baseline rating for newly onboarded doctors until reviews arrive
            0,
            int(data.get("verified", 0)),
            now,
        ),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return get_doctor(new_id)  # type: ignore


def add_review(doctor_id: int, patient_name: str, rating: int, comment: str, condition_treated: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    doc = conn.execute("SELECT id, rating, review_count FROM doctors WHERE id = ?", (doctor_id,)).fetchone()
    if not doc:
        conn.close()
        return None

    now = datetime.utcnow().isoformat()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO reviews (doctor_id, patient_name, rating, comment, condition_treated, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (doctor_id, patient_name, rating, comment, condition_treated, now),
    )

    # Recompute doctor's rating from actual reviews + prior baseline if seeded
    old_count = doc["review_count"] or 0
    old_rating = doc["rating"] or 4.5
    new_count = old_count + 1
    new_rating = round(((old_rating * old_count) + rating) / new_count, 2)

    cur.execute(
        "UPDATE doctors SET rating = ?, review_count = ? WHERE id = ?",
        (new_rating, new_count, doctor_id),
    )
    conn.commit()
    conn.close()
    return get_doctor(doctor_id)


def create_consultation(
    doctor_id: int, patient_name: str, patient_phone: str, symptoms: str, preferred_date: str
) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    doc = conn.execute("SELECT id, name, clinic_name, address, fees FROM doctors WHERE id = ?", (doctor_id,)).fetchone()
    if not doc:
        conn.close()
        return None
    now = datetime.utcnow().isoformat()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO consultations (doctor_id, patient_name, patient_phone, symptoms, preferred_date, status, created_at)
        VALUES (?, ?, ?, ?, ?, 'Confirmed', ?)
        """,
        (doctor_id, patient_name, patient_phone, symptoms, preferred_date, now),
    )
    booking_id = cur.lastrowid
    conn.commit()
    conn.close()
    return {
        "booking_id": booking_id,
        "doctor_id": doctor_id,
        "doctor_name": doc["name"],
        "clinic_name": doc["clinic_name"],
        "address": doc["address"],
        "fees": doc["fees"],
        "patient_name": patient_name,
        "preferred_date": preferred_date,
        "status": "Confirmed",
    }


# --- User & Auth Repository ---

def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE lower(email) = lower(?)", (email.strip(),)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute(
        "SELECT id, full_name, email, role, phone, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def create_user(full_name: str, email: str, password: str, role: str, phone: str = "") -> Dict[str, Any]:
    conn = get_connection()
    now = datetime.utcnow().isoformat()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO users (full_name, email, password_hash, role, phone, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (full_name.strip(), email.strip().lower(), hash_password(password), role, phone.strip(), now),
    )
    uid = cur.lastrowid
    conn.commit()
    conn.close()
    return get_user_by_id(uid)  # type: ignore


# --- Admin Management Repository ---

def get_admin_overview() -> Dict[str, Any]:
    conn = get_connection()
    doctors = [dict(r) for r in conn.execute("SELECT * FROM doctors ORDER BY id DESC").fetchall()]
    users = [
        dict(r)
        for r in conn.execute(
            "SELECT id, full_name, email, role, phone, created_at FROM users ORDER BY id DESC"
        ).fetchall()
    ]
    consultations = [
        dict(r)
        for r in conn.execute(
            """
            SELECT c.*, d.name AS doctor_name, d.specialty AS doctor_specialty, d.fees AS doctor_fees
            FROM consultations c
            LEFT JOIN doctors d ON c.doctor_id = d.id
            ORDER BY c.id DESC
            """
        ).fetchall()
    ]
    reviews = [
        dict(r)
        for r in conn.execute(
            """
            SELECT r.*, d.name AS doctor_name, d.specialty AS doctor_specialty
            FROM reviews r
            LEFT JOIN doctors d ON r.doctor_id = d.id
            ORDER BY r.id DESC
            """
        ).fetchall()
    ]
    pending_count = sum(1 for d in doctors if not d.get("verified"))
    conn.close()
    return {
        "stats": {
            "doctors_count": len(doctors),
            "pending_doctors_count": pending_count,
            "users_count": len(users),
            "bookings_count": len(consultations),
            "reviews_count": len(reviews),
        },
        "doctors": doctors,
        "users": users,
        "consultations": consultations,
        "reviews": reviews,
    }


def delete_review(review_id: int) -> bool:
    conn = get_connection()
    row = conn.execute("SELECT id, doctor_id FROM reviews WHERE id = ?", (review_id,)).fetchone()
    if not row:
        conn.close()
        return False
    doc_id = row["doctor_id"]
    cur = conn.cursor()
    cur.execute("DELETE FROM reviews WHERE id = ?", (review_id,))

    # Recalculate doctor's rating & review count from remaining reviews
    rem = conn.execute(
        "SELECT COUNT(*) AS cnt, AVG(rating) AS avg_r FROM reviews WHERE doctor_id = ?", (doc_id,)
    ).fetchone()
    cnt = rem["cnt"] or 0
    avg_r = round(float(rem["avg_r"]), 2) if cnt > 0 and rem["avg_r"] is not None else 4.5
    cur.execute("UPDATE doctors SET rating = ?, review_count = ? WHERE id = ?", (avg_r, cnt, doc_id))

    conn.commit()
    conn.close()
    return True


def toggle_doctor_verified(doctor_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute("SELECT id, verified FROM doctors WHERE id = ?", (doctor_id,)).fetchone()
    if not row:
        conn.close()
        return None
    new_val = 0 if row["verified"] else 1
    conn.execute("UPDATE doctors SET verified = ? WHERE id = ?", (new_val, doctor_id))
    conn.commit()
    conn.close()
    return get_doctor(doctor_id)


def delete_doctor(doctor_id: int) -> bool:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM reviews WHERE doctor_id = ?", (doctor_id,))
    cur.execute("DELETE FROM consultations WHERE doctor_id = ?", (doctor_id,))
    cur.execute("DELETE FROM doctors WHERE id = ?", (doctor_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def update_consultation_status(booking_id: int, status: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE consultations SET status = ? WHERE id = ?", (status, booking_id))
    if cur.rowcount == 0:
        conn.close()
        return None
    conn.commit()
    row = conn.execute("SELECT * FROM consultations WHERE id = ?", (booking_id,)).fetchone()
    conn.close()
    return dict(row) if row else None
