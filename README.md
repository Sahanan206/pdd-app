# SmartLab

A biotechnology digital laboratory system built as two complementary applications: a **Streamlit web application** and an **Android mobile application** that wraps the web app via a native WebView.

---

## Project Overview

SmartLab provides a set of calculation and simulation tools aimed at biotechnology students and laboratory workers. It covers buffer preparation, scientific unit conversion, culture media planning, and theoretical microbial growth modelling. The web application runs in any browser; the Android application delivers the same experience natively on Android devices by embedding the web app inside a full-screen WebView.

---

## Main Objectives

- Reduce manual calculation errors in common laboratory preparation tasks.
- Provide accessible, educational biotechnology tools with a clean, professional interface.
- Make the same toolset available on both desktop (web) and mobile (Android) platforms.

---

## Web Application Features

Built with **Streamlit** (`web/app.py`):

| Module | Description |
|---|---|
| **Overview** | Dashboard showing all available modules with metric summary cards. |
| **Buffer Preparation** | Estimates acid and conjugate-base masses for a monoprotic buffer using the Henderson–Hasselbalch equation. Accepts target pH, pKa, concentration, volume, and molecular weights. Outputs molar ratios and estimated masses; exports results as CSV. |
| **Unit Converter** | Converts common laboratory units across five categories: Mass, Volume, Length, Amount, and Concentration. |
| **Media Preparation** | Calculates the mass of dehydrated culture medium required for a given preparation volume and concentration. Supports LB Broth, Nutrient Broth, Nutrient Agar, and custom media. Exports a media preparation record as CSV. |
| **Microbial Growth Simulator** | Models theoretical logistic growth curves with adjustable initial OD600, carrying capacity, specific growth rate, and simulation duration. Plots the curve interactively with Plotly and exports time-series data as CSV. |

---

## Android Application Features

Built with **Android (Java/Kotlin)**, package `com.sahana.smartlab`:

- Full-screen WebView that loads the SmartLab Streamlit web application.
- JavaScript and DOM storage enabled for full Streamlit compatibility.
- WebView state saved and restored on orientation change.
- Back-navigation support: navigates WebView history before exiting the app.
- Uses the `INTERNET` permission; supports cleartext traffic for local development (connects to `http://10.0.2.2:8501` — the Android emulator loopback to the host machine).
- GitHub Actions uses `adb reverse` and builds the test APK with `SMARTLAB_WEB_URL=http://127.0.0.1:8501` so the emulator can reach the Streamlit server reliably.

---

## Technologies Used

**Web**
- Python 3
- Streamlit
- NumPy
- Pandas
- Plotly

**Android**
- Kotlin / Java
- Android SDK (minSdk 24, targetSdk 37)
- AndroidX AppCompat, Navigation, Lifecycle, RecyclerView
- Material Components
- Gradle (Kotlin DSL)

---

## Repository Structure

```
pdd-app/
├── mobile/                  # Android Studio project
│   ├── app/
│   │   ├── build.gradle.kts
│   │   └── src/main/
│   │       ├── AndroidManifest.xml
│   │       ├── java/com/sahana/smartlab/
│   │       │   └── MainActivity.kt
│   │       └── res/
│   ├── build.gradle.kts
│   ├── settings.gradle.kts
│   ├── gradle.properties
│   ├── gradlew
│   └── gradlew.bat
│
├── web/                     # Streamlit web application
│   ├── app.py
│   └── requirements.txt
│
├── .gitignore
└── README.md
```

---

## Installation

### Prerequisites

| Tool | Purpose |
|---|---|
| Python 3.11+ | Run the web app, Supabase client, and calculation API |
| Android Studio (Hedgehog or later) | Open and run the Android project |
| Git | Clone this repository |

### Clone the repository

```bash
git clone https://github.com/Sahanan206/pdd-app.git
cd pdd-app
```

---

## Running the Web Application

From the repository root, create a virtual environment and install the shared
web/API/Supabase dependencies:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe" -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r web/requirements.txt
```

The local `web/.streamlit/secrets.toml` contains the Supabase project URL and
publishable anon key. Keep that file ignored by Git. To configure another machine,
copy `web/.streamlit/secrets.toml.example` and enter the project URL and anon key.

Run the API and web app together from PowerShell after setup:

```powershell
./run_smartlab.ps1
```

This starts the API on port `8001` and Streamlit on port `8502`. Open
`http://localhost:8502`. Stop both with:

```powershell
./stop_smartlab.ps1
```

The API health check is `http://127.0.0.1:8001/health`.

## Shared Calculation API

The web app and Android WebView can share the SmartLab JSON API. It provides
buffer calculations, unit conversions, media mass calculations, and logistic
growth simulations. API documentation is available at `/docs` while the service
is running.

For local development, `run_smartlab.ps1` starts the API on port `8001`. GitHub Actions
uses port `8000`. API routes are under `/api/v1`; for example,
`POST /api/v1/calculations/media` accepts `{"concentration_g_l": 25, "volume_l": 0.5}`.
Streamlit calls this API server-side, so the Android WebView does not need direct API
access or browser CORS configuration.

### Supabase sign-in and calculation history

The redesign uses Supabase Auth for sign-in, account creation, and password recovery.
Calculation requests go to FastAPI. History reads and writes use the signed-in user's
Supabase session and the owner-scoped Row Level Security policies in
`backend/supabase_schema.sql`. Run that SQL in the Supabase SQL Editor to create or
refresh the table policies. The web app never needs the service-role key. After a
calculation, choose **Save latest result to history**; history is scoped to the signed-in
Supabase account. The Android app is a WebView wrapper, so it uses the same web, API,
and authenticated Supabase flow.

To rebuild the debug APK for the local Streamlit port, run from `mobile/`:

```powershell
./gradlew.bat assembleDebug -PSMARTLAB_WEB_URL=http://10.0.2.2:8502
```

---

## Running the Android Application

1. Open **Android Studio**.
2. Choose **File → Open** and select the `mobile/` folder.
3. Wait for Gradle to sync.
4. Start the SmartLab web application on your host machine (see above) so it is reachable at `http://10.0.2.2:8501` from the Android emulator.
5. Run the app on an Android emulator or a connected physical device (Android 7.0 / API 24 or higher).

> **Note:** The Android app connects to `http://10.0.2.2:8501` by default, which maps to `localhost` on the host machine when using the Android emulator. You can override this at build time with `-PSMARTLAB_WEB_URL=<url>`. For a physical device, use your machine's local IP address.

---

## QA Automation in GitHub Actions

The **QA Automation Pipeline** runs only the Appium Android, Selenium web, and performance/load suites on pushes to `main` or `develop`, pull requests to `main`, and manual workflow dispatches. Each suite has its own job and produces a 300-case Excel workbook with an executive summary and detailed test-case sheet.

To download the workbooks, open the completed workflow run in **Actions** and download the **Appium Android Test Report**, **Selenium Automation Test Report**, or **Performance Load Test Report** artifact. The pipeline also checks that all three reports contain 300 passing cases.

---

## Disclaimer

SmartLab tools are for **educational use only**. All calculations are estimates. Verify results against manufacturer instructions, approved laboratory SOPs, and experimental measurements before preparing any materials or drawing biological conclusions.
