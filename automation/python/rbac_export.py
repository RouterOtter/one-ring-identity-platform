cat <<'EOF' > ~/orip-automation/scripts/rbac_export.py
import csv
import datetime
import json
import os
import ssl
import sys
import urllib.error
import urllib.request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTAINER_URL = os.environ.get("PORTAINER_URL", "https://10.10.1.30:9443").rstrip("/")
TOKEN = os.environ.get("PORTAINER_TOKEN")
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


def write_csv(dated_path: str, latest_path: str, fieldnames: list, rows: list):
    for path in (dated_path, latest_path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)


def main():
    users = api_get("/api/users")
    teams = api_get("/api/teams")
    memberships = api_get("/api/team_memberships")

    user_lookup = {u.get("Id"): u for u in users}
    team_lookup = {t.get("Id"): t for t in teams}

    user_rows = []
    for u in sorted(users, key=lambda x: x.get("Id", 0)):
        role_num = u.get("Role")
        role_label = "admin" if role_num == 1 else ("standard" if role_num == 2 else str(role_num))
        user_rows.append({
            "UserID": u.get("Id"),
            "Username": u.get("Username", ""),
            "Role": role_label,
        })

    team_rows = []
    for t in sorted(teams, key=lambda x: x.get("Id", 0)):
        team_rows.append({
            "TeamID": t.get("Id"),
            "TeamName": t.get("Name", ""),
        })

    membership_rows = []
    orphan_count = 0
    for m in sorted(memberships, key=lambda x: x.get("Id", 0)):
        uid = m.get("UserID")
        tid = m.get("TeamID")
        user_obj = user_lookup.get(uid)
        team_obj = team_lookup.get(tid)
        username = user_obj.get("Username", "") if user_obj else ""
        team_name = team_obj.get("Name", "") if team_obj else ""
        is_orphan = user_obj is None
        if is_orphan:
            orphan_count += 1
        membership_rows.append({
            "MembershipID": m.get("Id"),
            "TeamID": tid,
            "TeamName": team_name,
            "UserID": uid,
            "Username": username,
            "Role": "leader" if m.get("Role") == 1 else "member",
            "Status": "ORPHAN" if is_orphan else "active",
        })

    os.makedirs(REPORTS_DIR, exist_ok=True)
    today = datetime.date.today().isoformat()

    write_csv(
        os.path.join(REPORTS_DIR, f"rbac_users_{today}.csv"),
        os.path.join(REPORTS_DIR, "latest_users.csv"),
        ["UserID", "Username", "Role"],
        user_rows,
    )
    write_csv(
        os.path.join(REPORTS_DIR, f"rbac_teams_{today}.csv"),
        os.path.join(REPORTS_DIR, "latest_teams.csv"),
        ["TeamID", "TeamName"],
        team_rows,
    )
    write_csv(
        os.path.join(REPORTS_DIR, f"rbac_memberships_{today}.csv"),
        os.path.join(REPORTS_DIR, "latest_memberships.csv"),
        ["MembershipID", "TeamID", "TeamName", "UserID", "Username", "Role", "Status"],
        membership_rows,
    )

    print(
        f"Exported snapshots for {today}: "
        f"{len(user_rows)} users, {len(team_rows)} teams, "
        f"{len(membership_rows)} memberships ({orphan_count} orphan(s))."
    )


if __name__ == "__main__":
    main()
EOF
