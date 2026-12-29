cat <<'EOF' > ~/orip-automation/scripts/rbac_report_html.py
import datetime
import html
import json
import os
import ssl
import sys
import urllib.error
import urllib.request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTAINER_URL = os.environ.get("PORTAINER_URL", "https://10.10.1.30:9443").rstrip("/")
TOKEN = os.environ.get("PORTAINER_TOKEN")
MODEL_PATH = os.environ.get(
    "RBAC_MODEL_PATH", os.path.join(BASE_DIR, "config", "role_mappings.json")
)
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

if not TOKEN:
    print("ERROR: PORTAINER_TOKEN is not set.", file=sys.stderr)
    sys.exit(1)

ctx = ssl.create_default_context()
if os.environ.get("PORTAINER_INSECURE", "1") == "1":
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE


def api_get(path: str):
    req = urllib.request.Request(
        f"{PORTAINER_URL}{path}",
        headers={"X-API-Key": TOKEN},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"ERROR: GET {path} returned HTTP {e.code}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: GET {path} failed: {e}", file=sys.stderr)
        sys.exit(1)


def badge(label: str, kind: str) -> str:
    return f'<span class="badge {kind}">{html.escape(label)}</span>'


def main():
    with open(MODEL_PATH, "r", encoding="utf-8") as f:
        desired = json.load(f)

    users = api_get("/api/users")
    teams = api_get("/api/teams")
    memberships = api_get("/api/team_memberships")

    user_id_to_name = {u.get("Id"): u.get("Username") for u in users}
    team_id_to_name = {t.get("Id"): t.get("Name") for t in teams}

    actual_teams = {name: {} for name in team_id_to_name.values()}
    orphans = []

    for m in memberships:
        uid = m.get("UserID")
        tid = m.get("TeamID")
        role = "leader" if m.get("Role") == 1 else "member"
        team_name = team_id_to_name.get(tid, f"TeamID:{tid}")
        username = user_id_to_name.get(uid)
        if not username:
            orphans.append((m.get("Id"), uid, team_name, role))
            continue
        actual_teams.setdefault(team_name, {})[username] = role

    desired_teams = desired.get("teams", {})
    findings = []

    for team_name in sorted(set(desired_teams) | set(actual_teams)):
        if team_name not in actual_teams:
            findings.append(("MISSING-TEAM", team_name, "-", "Exists in model, missing in Portainer", "warn"))
        want = desired_teams.get(team_name, {}).get("members", {})
        have = actual_teams.get(team_name, {})
        for username in sorted(set(want) | set(have)):
            if want.get(username) and not have.get(username):
                findings.append(("ADD", team_name, username, f"Expected role: {want[username]}", "warn"))
            elif have.get(username) and not want.get(username):
                findings.append(("REMOVE", team_name, username, f"Current role: {have[username]}", "warn"))
            elif want.get(username) != have.get(username):
                findings.append(
                    ("ROLE", team_name, username, f"{have.get(username)} -> {want.get(username)}", "warn")
                )

    for mid, uid, team_name, role in sorted(orphans, key=lambda x: (str(x[1]), x[2])):
        findings.append(
            ("ORPHAN", team_name, f"UserID {uid}", f"Membership ID {mid}, role: {role}", "bad")
        )

    total = len(findings)
    status_text = "CLEAN — No drift or orphans" if total == 0 else f"ATTENTION — {total} finding(s)"
    status_kind = "ok" if total == 0 else ("bad" if any(f[4] == "bad" for f in findings) else "warn")
    generated_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if findings:
        rows_html = "\n".join(
            f"<tr><td>{badge(kind, css)}</td><td>{html.escape(team)}</td>"
            f"<td>{html.escape(user)}</td><td>{html.escape(detail)}</td></tr>"
            for kind, team, user, detail, css in findings
        )
    else:
        rows_html = (
            '<tr><td colspan="4" class="empty">All Portainer team memberships match '
            "config/role_mappings.json with zero orphans.</td></tr>"
        )

    doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>ORIP Portainer RBAC Report</title>
  <style>
    body {{ font-family: system-ui, Segoe UI, Arial, sans-serif; background: #0f172a; color: #e2e8f0; margin: 2rem; }}
    .card {{ max-width: 920px; margin: 0 auto; background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 1.5rem; }}
    h1 {{ margin: 0 0 0.25rem; font-size: 1.4rem; }}
    .meta {{ color: #94a3b8; font-size: 0.9rem; margin-bottom: 1.25rem; }}
    .stats {{ display: flex; gap: 0.75rem; flex-wrap: wrap; margin-bottom: 1.25rem; }}
    .stat {{ background: #0f172a; border: 1px solid #334155; border-radius: 8px; padding: 0.75rem 1rem; min-width: 140px; }}
    .stat .num {{ font-size: 1.3rem; font-weight: 700; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ text-align: left; padding: 0.65rem 0.75rem; border-bottom: 1px solid #334155; font-size: 0.92rem; }}
    th {{ color: #94a3b8; font-weight: 600; }}
    .badge {{ display: inline-block; padding: 0.15rem 0.55rem; border-radius: 999px; font-size: 0.78rem; font-weight: 700; }}
    .ok {{ background: #14532d; color: #86efac; }}
    .warn {{ background: #713f12; color: #fde047; }}
    .bad {{ background: #7f1d1d; color: #fca5a5; }}
    .empty {{ text-align: center; color: #94a3b8; padding: 1.5rem; }}
  </style>
</head>
<body>
  <div class="card">
    <h1>ORIP Portainer RBAC Status</h1>
    <div class="meta">Read-only snapshot &bull; Generated {html.escape(generated_at)} &bull; {badge(status_text, status_kind)}</div>
    <div class="stats">
      <div class="stat"><div>Users</div><div class="num">{len(users)}</div></div>
      <div class="stat"><div>Teams</div><div class="num">{len(teams)}</div></div>
      <div class="stat"><div>Memberships</div><div class="num">{len(memberships)}</div></div>
      <div class="stat"><div>Findings</div><div class="num">{total}</div></div>
    </div>
    <table>
      <thead>
        <tr><th>Type</th><th>Team</th><th>Account / ID</th><th>Details</th></tr>
      </thead>
      <tbody>
        {rows_html}
      </tbody>
    </table>
  </div>
</body>
</html>
"""

    os.makedirs(REPORTS_DIR, exist_ok=True)
    dated_path = os.path.join(REPORTS_DIR, f"rbac_report_{datetime.date.today().isoformat()}.html")
    latest_path = os.path.join(REPORTS_DIR, "latest.html")

    for path in (dated_path, latest_path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(doc)

    print(f"Wrote {latest_path} and {dated_path} ({total} finding(s)).")


if __name__ == "__main__":
    main()
EOF
