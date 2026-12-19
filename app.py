"""
CampaignPulse Studio — Backend & SQLite Analytics Engine
Author: Jyothi PB
"""
from __future__ import annotations

import csv
import io
import json
import sqlite3
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DEFAULT_DB = BASE_DIR / "campaigns.db"

HOOK_FORMULAS = {
    "contrarian": [
        "Stop posting {topic} like a brochure—here is why {audience} scroll past it.",
        "Most {audience} get {topic} backwards. Fix these 3 things before your next post.",
    ],
    "problem_solution": [
        "Struggling to turn {topic} views into real leads for {audience}? Try this 3-step funnel.",
        "Low saves on {topic}? Use this exact hook + CTA structure this week.",
    ],
    "checklist": [
        "3 non-negotiable {topic} checks every {audience} should run before hitting publish.",
        "Save this {topic} cheat sheet: 4 high-retention formats working right now.",
    ],
}


def init_db(db_path: Path = DEFAULT_DB) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand TEXT NOT NULL,
            platform TEXT NOT NULL,
            format TEXT NOT NULL,
            hook TEXT NOT NULL,
            cta TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Planned',
            impressions INTEGER NOT NULL DEFAULT 0,
            reach INTEGER NOT NULL DEFAULT 0,
            saves INTEGER NOT NULL DEFAULT 0,
            three_sec_views INTEGER NOT NULL DEFAULT 0,
            clicks INTEGER NOT NULL DEFAULT 0,
            spend_inr REAL NOT NULL DEFAULT 0.0,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    conn.commit()
    return conn


def seed_sample_data(conn: sqlite3.Connection) -> None:
    count = conn.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0]
    if count > 0:
        return
    samples = [
        (
            "Pathway to Trade Australia",
            "Instagram Reel",
            "9:16 Video",
            "Stuck picking expensive degrees? Trades are booming across Sydney & Perth.",
            "Comment ROADMAP for our 2026-27 guide",
            "Published",
            14200,
            11800,
            490,
            5400,
            310,
            1200.0,
        ),
        (
            "Godspeed Accountants",
            "Instagram Post",
            "1:1 Carousel",
            "Driving Uber or working on an ABN? Do not miss GST from dollar one.",
            "Book tax review at godspeedaccountants.com",
            "Published",
            8600,
            7100,
            340,
            0,
            195,
            800.0,
        ),
        (
            "Campus Tech Club",
            "LinkedIn",
            "Document PDF",
            "How our 3rd-sem team shipped an SIH web prototype in 48 hours.",
            "Save and share with your hackathon team",
            "Scheduled",
            3200,
            2750,
            128,
            0,
            84,
            0.0,
        ),
    ]
    conn.executemany(
        """
        INSERT INTO campaigns
        (brand, platform, format, hook, cta, status, impressions, reach, saves, three_sec_views, clicks, spend_inr)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        samples,
    )
    conn.commit()


def compute_kpis(row: dict[str, Any]) -> dict[str, Any]:
    impressions = max(0, int(row.get("impressions", 0)))
    reach = max(0, int(row.get("reach", 0)))
    saves = max(0, int(row.get("saves", 0)))
    three_sec = max(0, int(row.get("three_sec_views", 0)))
    clicks = max(0, int(row.get("clicks", 0)))
    spend = max(0.0, float(row.get("spend_inr", 0.0)))

    save_rate = round((saves / reach) * 100, 2) if reach > 0 else 0.0
    hold_rate = round((three_sec / impressions) * 100, 2) if impressions > 0 else 0.0
    ctr = round((clicks / impressions) * 100, 2) if impressions > 0 else 0.0
    cpc = round(spend / clicks, 2) if clicks > 0 and spend > 0 else 0.0

    enriched = dict(row)
    enriched.update(
        {
            "save_rate_pct": save_rate,
            "hold_rate_pct": hold_rate,
            "ctr_pct": ctr,
            "cpc_inr": cpc,
        }
    )
    return enriched


def list_campaigns(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM campaigns ORDER BY id DESC").fetchall()
    return [compute_kpis(dict(r)) for r in rows]


def create_campaign(conn: sqlite3.Connection, payload: dict[str, Any]) -> dict[str, Any]:
    required = ("brand", "platform", "format", "hook", "cta")
    missing = [k for k in required if not str(payload.get(k, "")).strip()]
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(missing)}")

    cur = conn.execute(
        """
        INSERT INTO campaigns
        (brand, platform, format, hook, cta, status, impressions, reach, saves, three_sec_views, clicks, spend_inr)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            str(payload["brand"]).strip(),
            str(payload["platform"]).strip(),
            str(payload["format"]).strip(),
            str(payload["hook"]).strip(),
            str(payload["cta"]).strip(),
            str(payload.get("status", "Planned")).strip() or "Planned",
            max(0, int(payload.get("impressions", 0))),
            max(0, int(payload.get("reach", 0))),
            max(0, int(payload.get("saves", 0))),
            max(0, int(payload.get("three_sec_views", 0))),
            max(0, int(payload.get("clicks", 0))),
            max(0.0, float(payload.get("spend_inr", 0.0))),
        ),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM campaigns WHERE id = ?", (cur.lastrowid,)).fetchone()
    return compute_kpis(dict(row))


def delete_campaign(conn: sqlite3.Connection, campaign_id: int) -> bool:
    cur = conn.execute("DELETE FROM campaigns WHERE id = ?", (campaign_id,))
    conn.commit()
    return cur.rowcount > 0


def summarize_analytics(conn: sqlite3.Connection) -> dict[str, Any]:
    items = list_campaigns(conn)
    total_impr = sum(x["impressions"] for x in items)
    total_reach = sum(x["reach"] for x in items)
    total_saves = sum(x["saves"] for x in items)
    total_clicks = sum(x["clicks"] for x in items)
    total_spend = round(sum(x["spend_inr"] for x in items), 2)
    return {
        "total_campaigns": len(items),
        "total_impressions": total_impr,
        "total_reach": total_reach,
        "total_saves": total_saves,
        "total_clicks": total_clicks,
        "total_spend_inr": total_spend,
        "avg_save_rate_pct": round((total_saves / total_reach) * 100, 2) if total_reach > 0 else 0.0,
        "avg_ctr_pct": round((total_clicks / total_impr) * 100, 2) if total_impr > 0 else 0.0,
    }


def generate_hooks(topic: str, audience: str, style: str = "all") -> list[dict[str, str]]:
    clean_topic = topic.strip() or "social media growth"
    clean_aud = audience.strip() or "early-stage startups"
    styles = HOOK_FORMULAS.keys() if style == "all" or style not in HOOK_FORMULAS else [style]
    results = []
    for st in styles:
        for tmpl in HOOK_FORMULAS[st]:
            results.append({"style": st, "hook": tmpl.format(topic=clean_topic, audience=clean_aud)})
    return results


def export_csv(conn: sqlite3.Connection) -> str:
    items = list_campaigns(conn)
    buf = io.StringIO()
    fields = [
        "id", "brand", "platform", "format", "hook", "cta", "status",
        "impressions", "reach", "saves", "three_sec_views", "clicks",
        "spend_inr", "save_rate_pct", "hold_rate_pct", "ctr_pct", "cpc_inr",
    ]
    writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(items)
    return buf.getvalue()


def make_handler(conn: sqlite3.Connection, static_dir: Path = STATIC_DIR):
    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, body: Any) -> None:
            raw = json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/api/campaigns":
                self._send_json(HTTPStatus.OK, {"campaigns": list_campaigns(conn)})
                return
            if parsed.path == "/api/analytics":
                self._send_json(HTTPStatus.OK, summarize_analytics(conn))
                return
            if parsed.path == "/api/export.csv":
                data = export_csv(conn).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/csv; charset=utf-8")
                self.send_header("Content-Disposition", "attachment; filename=campaigns.csv")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

            rel = "index.html" if parsed.path in ("/", "") else parsed.path.lstrip("/")
            target = (static_dir / rel).resolve()
            if not str(target).startswith(str(static_dir.resolve())) or not target.is_file():
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            ctype = "text/html; charset=utf-8" if target.suffix == ".html" else "text/plain; charset=utf-8"
            if target.suffix == ".css":
                ctype = "text/css; charset=utf-8"
            elif target.suffix == ".js":
                ctype = "application/javascript; charset=utf-8"
            content = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON"})
                return

            if parsed.path == "/api/campaigns":
                try:
                    created = create_campaign(conn, payload)
                except (ValueError, TypeError) as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                self._send_json(HTTPStatus.CREATED, created)
                return

            if parsed.path == "/api/hooks":
                hooks = generate_hooks(
                    str(payload.get("topic", "")),
                    str(payload.get("audience", "")),
                    str(payload.get("style", "all")),
                )
                self._send_json(HTTPStatus.OK, {"hooks": hooks})
                return

            self.send_error(HTTPStatus.NOT_FOUND)

        def do_DELETE(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path.startswith("/api/campaigns/"):
                try:
                    cid = int(parsed.path.rsplit("/", 1)[-1])
                except ValueError:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid ID"})
                    return
                ok = delete_campaign(conn, cid)
                self._send_json(HTTPStatus.OK if ok else HTTPStatus.NOT_FOUND, {"deleted": ok})
                return
            self.send_error(HTTPStatus.NOT_FOUND)

        def log_message(self, format: str, *args: Any) -> None:
            return

    return Handler


def run_server(port: int = 8081) -> None:
    conn = init_db()
    seed_sample_data(conn)
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(conn))
    print(f"CampaignPulse Studio running on http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
