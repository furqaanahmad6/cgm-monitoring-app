# Enhanced CGM Analyzer

A Streamlit app for analyzing Continuous Glucose Monitoring (CGM) data with advanced pattern detection, clinical-style summaries, and optional AI interpretations.

> Disclaimer: This tool is for information and documentation support only. It is not medical advice. Always consult a qualified healthcare professional for medical decisions.

## Features
- Dawn phenomenon detection (≥20 mg/dL rise between 2–8 AM)
- Post‑meal spike detection (≥25–50 mg/dL increase within 1–2 hours after meals)
- Daily metrics: Time in Range (70–180), CV, mean, hypo/hyper events
- Interactive plots: full timeline and hourly patterns with meal/dawn highlights
- Optional AI clinical interpretation (OpenAI/GitHub Models)
- CPT 95251 support: data-hours check, sign & bill note, PDF report export

## Quick start (Windows)
You can launch the app in two ways.

### Option A — One‑click
- Double‑click `run_cgm_app.bat`.
- Your browser will open at http://localhost:8501

### Option B — Manual
From this folder (`new-cgm-app`) in PowerShell:

```powershell
# 1) Activate the included virtual environment
.\cgm_env\Scripts\Activate.ps1

# 2) (Optional) Install/refresh dependencies
pip install -r requirements.txt

# 3) Run the Streamlit app
python -m streamlit run app.py
```

When finished, press Ctrl+C in the terminal to stop the app. To deactivate the venv: `deactivate`.

## Expected data format
Upload a JSON file with a `graphData` array. Each entry should contain:
- `Timestamp`: ISO date/time string (e.g., `2025-08-01T07:15:00`)
- `ValueInMgPerDl`: numeric glucose value

Example:
```json
{
  "graphData": [
    { "Timestamp": "2025-07-01T02:00:00", "ValueInMgPerDl": 95 },
    { "Timestamp": "2025-07-01T02:05:00", "ValueInMgPerDl": 97 }
  ]
}
```

## AI interpretation (optional)
The app can generate clinical‑style text using OpenAI APIs, including GitHub Models. Set an API key before use.

- PowerShell (current session only):
```powershell
$env:OPENAI_API_KEY = "<your_api_key>"
```
- Recommended: store the key securely (e.g., Windows user env vars) and avoid committing secrets.
- In code, API keys should be read from the environment. If you see a hard‑coded key in `services/ai_interpreter.py`, remove it and rely on the `OPENAI_API_KEY` environment variable instead.
- GitHub Models tokens (start with `ghp_`) use `gpt-4o-mini` via the GitHub endpoint and typically allow ~50 requests/day.

If no key is set, the app will still run but AI features will be disabled.

## PDF billing report
- PDF export requires `reportlab` (already listed in `requirements.txt`).
- If unavailable, the app falls back to a text report you can copy.

## Troubleshooting
- Port already in use (8501): close other Streamlit apps or run `python -m streamlit run app.py --server.port 8502`.
- “AI interpreter not available”: ensure `OPENAI_API_KEY` is set and restart the app/terminal.
- “PDF generation not available”: install deps inside your active venv: `pip install -r requirements.txt`.
- Batch script recursion: if `run_cgm_app.bat` restarts itself after exit, remove any trailing self‑invocation lines at the bottom of the file.

## Project structure
```
new-cgm-app/
├─ app.py                 # Streamlit UI and workflow
├─ services/
│  ├─ cgm_processor.py    # Metrics, dawn/spike detection, trends
│  ├─ ai_interpreter.py   # Optional AI summaries (OpenAI/GitHub Models)
│  └─ pdf_generator.py    # PDF billing report utils
├─ data/                  # (optional) Your sample data files
├─ requirements.txt       # Python dependencies
├─ run_cgm_app.bat        # Windows launcher
└─ cgm_env/               # Local virtual environment (Windows)
```

## Development
- Python 3.10+ recommended.
- Keep dependency versions pinned in `requirements.txt` for reproducibility.
- Consider adding tests for processors in `services/` if you extend logic.

## License
Add your license here (e.g., MIT).
