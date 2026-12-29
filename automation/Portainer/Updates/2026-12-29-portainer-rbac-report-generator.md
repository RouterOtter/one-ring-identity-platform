# ORIP Portainer RBAC Audit & HTML Report Generator (2026-12-29)

## Summary

Today we moved Portainer RBAC auditing on `RIVENDELL` (`10.10.1.30`) from raw CLI checks to a read-only, color-coded HTML report, resolved leftover OAuth orphan memberships, and verified a clean local viewing workflow on Windows.

- **Final RBAC state:** `CLEAN — No drift or orphans` (0 findings; 3 users, 4 teams, 2 memberships)
- **Token hygiene:** `PORTAINER_TOKEN` cleared after runs (`unset PORTAINER_TOKEN`)
- **Deferred host item:** Kernel reboot on `RIVENDELL` (`7.0.0-30-generic` → `7.0.0-48-generic`) remains pending for a future maintenance window

---

## What Happened (Plain-English Recap)

Think of Portainer team access like a coat check:
- **Users** (`oripadmin`, `gandalf`, `frodobaggins`) = people
- **Teams** = coat racks
- **Memberships** = claim tickets linking a person to a team
- **Orphans** = old tickets pointing to a user ID that no longer exists

Recreating `gandalf` and `frodobaggins` via OAuth assigned them new user IDs (`4` and `5`), leaving stale membership records for `UserID 2` and `UserID 3` (`Id: 1` and `Id: 2`). After confirming those stale records via the API and removing them, re-running the read-only diff brought drift down to **0 findings** and saved `~/orip-automation/reports/rbac_diff_2026-12-29.txt`.

---

## Changes Made Today

1. **Added the read-only HTML report generator (`~/orip-automation/scripts/rbac_report_html.py`)**
   - Queries Portainer read-only endpoints (`/api/users`, `/api/teams`, `/api/team_memberships`) using `PORTAINER_TOKEN` and compares against `config/role_mappings.json`.
   - Flags drift (`MISSING-TEAM`, `ADD`, `REMOVE`, `ROLE`) in yellow and orphaned memberships (`ORPHAN`) in red.
   - Escapes dynamic values with `html.escape()` and includes no delete/sync buttons so cleanup stays intentional.
   - Writes both `~/orip-automation/reports/latest.html` and a dated `rbac_report_2026-12-29.html`.
2. **Generated & validated the baseline report**
   - Compiled with `python3 -m py_compile ~/orip-automation/scripts/rbac_report_html.py`.
   - Executed with `read -s` token prompting, immediately ran `unset PORTAINER_TOKEN`, and confirmed both `.html` files (2,201 bytes) plus `rbac_diff_2026-12-29.txt` (106 bytes) in `~/orip-automation/reports/`.
3. **Fixed report viewing on Windows (`SHIRE-WS01` / Desktop)**
   - Avoided leaving a permanent HTTP server running; `127.0.0.1:8088` inside `SHIRE-WS01` failed because loopback points to the VM itself rather than `RIVENDELL`.
   - Caught the shell-context pitfall where running `scp ... "$env:USERPROFILE\..."` inside the `oripadmin@rivendell` SSH session wrote a literal Windows-named file on Linux instead of copying to Windows.
   - Removed any stray local copy on `RIVENDELL`, pulled `latest.html` from **Windows PowerShell** to `C:\Users\Administrator\Desktop\portainer-rbac-latest.html`, and verified the green `CLEAN` card in the browser.

---

## Current Repository & Report Layout

```text
~/orip-automation/
├── config/
│   └── role_mappings.json
├── reports/
│   ├── latest.html
│   ├── rbac_report_2026-12-29.html
│   └── rbac_diff_2026-12-29.txt
└── scripts/
    ├── rbac_diff.py
    └── rbac_report_html.py
