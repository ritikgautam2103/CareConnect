# CareConnect — Better Doctors. Healthier You.

AI-powered doctor discovery, symptom categorization, and multi-factor doctor ranking platform across India.

## Project Structure

- `backend/` — Python (FastAPI + Uvicorn + SQLite) backend API & AI Ranking Engine
- `frontend/` — HTML, CSS, JS multilingual frontend (`English`, `हिन्दी`, `বাংলা`, `தமிழ்`, `मराठी`, `తెలుగు`)
- `careconnect.db` — Auto-initialized SQLite database with pre-seeded verified Indian doctors & reviews
- `host.py` — One-command Python local host runner (auto-opens `http://localhost:8000`, supports `--lan` for offline hotspot demos)
- `hosts` — Optional local domain mapping file (`127.0.0.1 careconnect.local`) for offline presentations
- `run_local.sh` / `run_local.bat` — Offline-safe localhost launchers (`http://localhost:8000`)
- `prepare_offline.sh` / `prepare_offline.bat` — One-time wheel cache setup for zero-Wi-Fi presentations

---

## Run on Localhost (`http://localhost:8000`)

### Option A: One-Command Launch
- **Python Host Runner:** `python host.py` *(auto-opens `http://localhost:8000`; use `python host.py --lan` for offline local Wi-Fi/hotspot sharing)*
- **Linux / macOS:** `bash run_local.sh`
- **Windows:** double-click or run `run_local.bat`

### Custom Offline Domain (`careconnect.local`) via `hosts` File
If you want a branded URL during your offline presentation instead of `localhost`:
1. Open the included **`hosts`** file in the project root (`127.0.0.1 careconnect.local`).
2. Append its lines to your system hosts file:
   - **Windows:** `C:\Windows\System32\drivers\etc\hosts` (Notepad as Administrator)
   - **Linux / macOS:** `/etc/hosts` (`sudo tee -a /etc/hosts < hosts`)
3. Open **`http://careconnect.local:8000`** offline in any browser.

### Option B: Manual Terminal Launch
```bash
python -m venv .venv
# On Linux / macOS:
source .venv/bin/activate
# On Windows (Command Prompt):
# .venv\Scripts\activate

pip install -r backend/requirements.txt
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Visit **http://localhost:8000** (or **http://localhost:8000/docs** for interactive Swagger API docs).

---

## Running Offline at Localhost (For Live Presentation)

CareConnect is engineered to run **100% offline** with **zero external internet dependencies**:
- **Zero External CDNs / Fonts:** All CSS, JavaScript, multilingual dictionaries, and brand images (`frontend/assets/careconnect-brand-logo.png`) are served locally.
- **Local AI Engine:** Symptom categorization, disease likelihood estimation, and 5-pillar doctor ranking run locally inside `backend/ai_engine.py`.
- **Local Database:** All 31+ doctors, reviews, bookings, and user accounts live locally in `careconnect.db` (SQLite).

### Step 1 — Prepare Once Before Going Offline (While Connected to Wi-Fi)
Run the preparation script once on your presentation laptop:
- **Linux / macOS:** `bash prepare_offline.sh`
- **Windows:** double-click `prepare_offline.bat`

This creates `.venv` and caches all required Python wheels inside `offline_packages/`.

### Step 2 — Launch Completely Offline During Your Presentation
Disconnect Wi-Fi / Ethernet and start the local server:
- **Linux / macOS:** `bash run_local.sh`
- **Windows:** double-click `run_local.bat`

`run_local.sh` and `run_local.bat` detect the existing `.venv` (or `offline_packages/`) and skip internet `pip` calls, booting immediately at:
- **App URL:** `http://localhost:8000`
- **API Docs:** `http://localhost:8000/docs`

### Step 3 — Live Presentation Demo Script & Credentials
1. **Patient Experience (Demo Button):** Click **Demo Patient** (`patient@careconnect.in` / `patient123`), enter symptoms in the AI bar (e.g. *"High fever with severe body ache"*), test **Specialization / Fee (₹) / City** filters, and inspect the AI disease likelihood & 5-pillar ranking score.
2. **Multilingual Switch:** Use the header 🌐 selector to switch live between **English, हिन्दी, বাংলা, தமிழ், मराठी, తెలుగు**.
3. **Doctor Onboarding (Demo Button):** Log out, click **Demo Doctor** (`doctor@careconnect.in` / `doctor123`), open **For Doctors (Join)**, and submit a new doctor profile (enters as `Pending Official Verification`).
4. **Official Admin Verification & Review Moderation:** Log out, select **🛡️ Admin**, and sign in with:
   - **Email:** `admin@careconnect.in`
   - **Password:** `admin123`
   - **Official Admin Security Code:** `CARECONNECT-ADMIN-2026`
   Verify the newly added doctor profile (`Verify Real ✓`) and demonstrate deleting/moderating a patient review.
