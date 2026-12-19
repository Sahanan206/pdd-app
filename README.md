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
| Python 3.9+ | Run the web application |
| Android Studio (Hedgehog or later) | Open and run the Android project |
| Git | Clone this repository |

### Clone the repository

```bash
git clone https://github.com/Sahanan206/pdd-app.git
cd pdd-app
```

---

## Running the Web Application

```bash
cd web

# Create and activate a virtual environment (recommended)
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the app
streamlit run app.py
```

The app opens at `http://localhost:8501` in your default browser.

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
