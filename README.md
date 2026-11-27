# Website Uptime Monitor

A polished desktop website-monitoring dashboard built with Python and CustomTkinter. It checks website availability, records HTTP status and response time, and stores a local monitoring history.

## Features

- Modern dark dashboard with sidebar navigation and KPI cards
- Add, remove and monitor multiple websites
- Check one website or all saved websites
- HTTP status, availability and response-time measurements
- Response-time chart based on recent checks
- Recent activity feed
- Automatic checks at a configurable interval
- CSV export of monitoring history
- Background HTTP checks so the interface remains responsive
- Local JSON storage; no account or cloud service required

## Requirements

- Python 3.10 or later
- Tkinter (included with most standard Windows Python installations)

## Setup on Windows

Open PowerShell in the project folder:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

If PowerShell blocks activation, you can skip activation and run:

```powershell
python -m pip install -r requirements.txt
python main.py
```

## Usage

1. Click **Add website** and enter a URL such as `https://www.python.org`.
2. Select a website in the monitor table.
3. Use **Check selected** or **Run all checks**.
4. Enable **Auto-monitor** and choose an interval to repeat checks.
5. Use **Export CSV** to save the history.

## Monitoring notes

- An HTTP response confirms that a server was reachable. A 4xx response is shown as reachable but indicates an HTTP-level issue; 5xx responses are marked as down/unhealthy.
- Some sites block automated requests or may respond differently to monitoring clients.
- Response time includes the time required to receive the initial response and can vary with DNS, TLS, network conditions and server load.
- Website list and history are stored locally in `uptime_data.json`.
- This is a desktop learning/portfolio project, not a production-grade distributed monitoring platform.

## Technology

Python 3, CustomTkinter, `urllib`, `threading`, JSON and CSV.
