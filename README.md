# CampaignPulse Studio — Social Media Content & KPI Analytics

A full-stack **Python + SQLite + HTML/CSS/JS** web application for planning social media campaigns, generating A/B opening hooks, calculating marketing KPIs (Save Rate, 3-Second Hold Rate, CTR, CPC), and exporting CSV campaign reports.

## Tech Stack
- **Backend:** Python (`http.server`, `sqlite3`, `csv`) — zero external runtime dependencies
- **Frontend:** Responsive HTML5/CSS3/Vanilla JS dashboard (`@container` responsive tables, accessible `:user-invalid` forms)
- **Database:** SQLite (`campaigns.db`)
- **Tests:** `python -m unittest discover -s tests`

## Quick Start
```bash
python app.py
# Open http://127.0.0.1:8081
```
