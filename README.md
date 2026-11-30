# SNM SysDiag

**SNM SysDiag** is a lightweight, local real-time system hardware diagnostics and telemetry web application built with **Python (Flask)**, **psutil**, **GPUtil**, **Tailwind CSS**, and **Chart.js**.

Designed as a low-overhead alternative to heavy background monitoring suites, it runs locally on Windows and delivers real-time CPU, RAM, GPU, storage, network, and process telemetry directly in your browser.

---

## Features

- **Real-Time Telemetry Dashboard (`/dashboard`)**
  - **CPU Monitor:** Overall CPU load percentage, processor brand detection (`py-cpuinfo`), and a live per-logical-core utilization grid.
  - **GPU Monitor:** Detailed NVIDIA GPU telemetry via `nvidia-smi` (with `GPUtil` fallback) — utilization, temperature (with >75°C alert pulse), power draw, fan speed, driver version, and VRAM usage.
  - **System Memory (RAM):** Live percentage and GB used/total progress bar.
  - **Storage Volumes & I/O:** Fixed local drive capacities/free space and live read/write throughput (MB/s).
  - **Network & Uptime:** Live download/upload speeds and system uptime.
  - **Live Usage Chronology:** Real-time CPU & GPU load chart powered by Chart.js (polling `/get_data` every 1.5 seconds).
- **Startup Hardware Score (0–100)**
  - Calculated once at startup (`run_startup_benchmark`) and cached for consistent capability rating:
    - **CPU Score (Max 40 pts):** Single-core prime calculation micro-benchmark (primes up to 50,000), Intel/Ryzen generation parsing, and logical core scaling.
    - **GPU Score (Max 30 pts):** Series/tier parsing (RTX/GTX/RX) and onboard VRAM footprint.
    - **RAM Score (Max 30 pts):** Tiered scoring based on total physical memory (`>=64 GB`, `>=32 GB`, `>=16 GB`, `>=8 GB`).
- **System Utilities**
  - **Task Manager & Process Killer:** Displays top 5 CPU-consuming processes with PID and an **End Task** button (`POST /kill_process/<pid>`).
  - **System Optimizer:** Cleans user `%TEMP%` and `C:\Windows\Temp` safely (skipping locked files) and triggers Python garbage collection (`POST /optimize_system`).
  - **Export Diagnostic Report:** Downloads a formatted `sysdiag_report.txt` snapshot (`GET /generate_report`).
  - **Mini OSD Overlay (`/osd`):** Compact floating overlay window displaying CPU, RAM, GPU load/temp, and Disk I/O.
  - **Dark / Light Mode:** Built-in theme toggle persisted via `localStorage`.

---

## Tech Stack

- **Backend:** Python 3.8+, Flask, `psutil`, `GPUtil`, `py-cpuinfo`
- **Frontend:** HTML5, Tailwind CSS (CDN), Chart.js (CDN)
- **Packaging & Launch:** `Launch.bat` (Windows auto-installer/launcher) & PyInstaller (`app.spec`)

---

## Project Structure

```text
SNM SysDiag/
├── app.py                 # Flask server, hardware telemetry, benchmark & system actions
├── requirements.txt       # Python dependencies
├── Launch.bat             # Windows launcher script (installs deps & starts server)
├── app.spec               # PyInstaller configuration for standalone .exe build
└── templates/
    ├── index.html         # Home / landing page
    ├── dashboard.html     # Live telemetry & task manager dashboard
    ├── osd.html           # Mini On-Screen Display overlay
    ├── specs.html         # Technical architecture & scoring details
    ├── docs.html          # User manual & troubleshooting FAQ
    └── about.html         # Project vision & creator info
```

---

## Requirements

- **OS:** Windows 10 / Windows 11
- **Python:** Python 3.8 or higher (with `Add Python to PATH` enabled)
- **GPU Telemetry (Optional):** NVIDIA GPU with `nvidia-smi` available in system `PATH` or standard `NVSMI` directory

---

## Quick Start

### Option 1: Windows Launcher (`Launch.bat`)
1. Clone or download this repository.
2. Double-click **`Launch.bat`**.
3. The script will install dependencies from `requirements.txt`, start the Flask server on `http://127.0.0.1:5000/`, and open it automatically in your default browser.

### Option 2: Manual Setup
```bash
git clone https://github.com/ShikshaNand/SNM-SysDiag.git
cd SNM-SysDiag
pip install -r requirements.txt
python app.py
```
Then open `http://127.0.0.1:5000/` in your browser (if it does not open automatically).

### Option 3: Build Standalone Executable (`.exe`)
```bash
pyinstaller app.spec
```
The bundled executable will be generated in the `dist/` directory.

---

## Routes & Endpoints

| Method | Route | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Home page |
| `GET` | `/dashboard` | Live hardware telemetry dashboard |
| `GET` | `/osd` | Compact Mini OSD overlay |
| `GET` | `/docs` | User documentation & FAQ |
| `GET` | `/specs` | Technical specs & scoring algorithm |
| `GET` | `/about` | Project vision & creator details |
| `GET` | `/get_data` | JSON hardware telemetry & score endpoint |
| `POST` | `/kill_process/<pid>` | Terminate a process by PID |
| `POST` | `/optimize_system` | Purge temp directories & run GC |
| `GET` | `/generate_report` | Download `sysdiag_report.txt` report |

---

## Note on Hosting

Because **SNM SysDiag** reads local OS hardware metrics (`psutil`, `nvidia-smi`, Windows disk drives, and running processes) directly from the machine running the Python server, it is intended to run **locally on your Windows PC** rather than on cloud/serverless platforms like Vercel.

---

## License

MIT License — developed by **S.N.M.**
