# CampaignPulse Studio — Social Media Content & KPI Analytics

**Live Interactive Demo:** https://jyothi0313.github.io/campaign-pulse-studio/

A full-stack **Python + SQLite + HTML/CSS/JS** web application for planning social media campaigns, generating A/B opening hooks, calculating marketing KPIs (Save Rate, 3-Second Hold Rate, CTR, CPC), and exporting CSV campaign reports.

## Tech Stack
- **Backend:** Python (`http.server`, `sqlite3`, `csv`) — zero external runtime dependencies
- **Frontend:** Responsive HTML5/CSS3/Vanilla JS dashboard (`docs/index.html`, with client-side `localStorage` fallback when deployed statically on GitHub Pages)
- **Database:** SQLite (`campaigns.db`)
- **Tests:** `python -m unittest discover -s tests`

## Quick Start (Local Backend)
```bash
python app.py
# Open http://127.0.0.1:8081
```
