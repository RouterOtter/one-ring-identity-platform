cat <<'EOF' > rbac_sync.py
#!/usr/bin/env python3

import os
import json
import ssl
import urllib.request

PORTAINER_URL = "https://10.10.1.30:9443"
API_TOKEN = os.environ.get("PORTAINER_TOKEN")

if not API_TOKEN:
    raise SystemExit("ERROR: PORTAINER_TOKEN is missing")

# Lab only: Portainer currently uses a self-signed certificate.
SSL_CONTEXT = ssl._create_unverified_context()


def api_get(endpoint):
    request = urllib.request.Request(
        PORTAINER_URL + endpoint,
        headers={"X-API-Key": API_TOKEN}
    )

    with urllib.request.urlopen(
        request,
        context=SSL_CONTEXT,
        timeout=15
    ) as response:
        return json.load(response)


def main():
    print("ORIP RBAC Automation")
    print("--------------------")

    users = api_get("/api/users")
    teams = api_get("/api/teams")
    memberships = api_get("/api/team_memberships")

    user_lookup = {
        user["Id"]: user["Username"]
        for user in users
    }

    team_lookup = {
        team["Id"]: team["Name"]
        for team in teams
    }

    print("\nUsers:")
    for user in users:
        print(f"  {user['Username']}")

    print("\nTeams:")
    for team in teams:
        print(f"  {team['Name']}")

    print("\nExisting Team Memberships:")
    for membership in memberships:
        username = user_lookup.get(
            membership["UserID"], "Unknown"
        )
        teamname = team_lookup.get(
            membership["TeamID"], "Unknown"
        )
        print(f"  {username} -> {teamname}")

    print("\nRead-only validation complete.")
    print("No permissions were changed.")


if __name__ == "__main__":
    main()
EOF
chmod +x rbac_sync.py
