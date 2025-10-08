# tracker.py
import os
import sqlite3
import time
import urllib.parse
from flask import Flask, request, send_file, redirect, abort

app = Flask(__name__)
DB_PATH = "tracking.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS opens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipient_id TEXT NOT NULL,
            campaign TEXT,
            event_type TEXT NOT NULL CHECK(event_type IN ('open', 'click')),
            target_url TEXT,
            ip_address TEXT,
            user_agent TEXT,
            timestamp REAL NOT NULL
        )
    """)
    conn.commit()
    conn.close()

@app.before_first_request
def setup():
    init_db()

def is_safe_url(url):
    if not url:
        return False
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ('http', 'https'):
        return False
    return True

@app.route('/track')
def track_open():
    recipient_id = request.args.get('id', '').strip()
    campaign = request.args.get('campaign', '').strip()

    if not recipient_id or len(recipient_id) > 128:
        abort(400)

    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO opens (recipient_id, campaign, event_type, ip_address, user_agent, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
        (recipient_id, campaign, 'open', request.remote_addr, request.headers.get('User-Agent', ''), time.time())
    )
    conn.commit()
    conn.close()

    return send_file('pixel.png', mimetype='image/png')

@app.route('/click')
def track_click():
    recipient_id = request.args.get('id', '').strip()
    campaign = request.args.get('campaign', '').strip()
    url = request.args.get('url', '').strip()

    if not recipient_id or len(recipient_id) > 128:
        abort(400)
    if not url or len(url) > 2048:
        abort(400)
    if not is_safe_url(url):
        abort(400)

    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO opens (recipient_id, campaign, event_type, target_url, ip_address, user_agent, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (recipient_id, campaign, 'click', url, request.remote_addr, request.headers.get('User-Agent', ''), time.time())
    )
    conn.commit()
    conn.close()

    return redirect(url)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)