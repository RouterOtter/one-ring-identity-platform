# `rbac_report_html.py` — What it does and what it is about

`scripts/rbac_report_html.py` is a **read-only** Python script that checks Portainer team access against your desired rulebook (`config/role_mappings.json`) and turns the result into a clean HTML status card. It never edits, adds, or deletes Portainer permissions.

---

## How It Works (Step by Step)

1. **Loads settings and checks auth**
   - Reads `PORTAINER_URL` (defaults to `https://10.10.1.30:9443`), `PORTAINER_TOKEN`, `RBAC_MODEL_PATH` (defaults to `config/role_mappings.json`), and `PORTAINER_INSECURE` (defaults to `1` for self-signed lab TLS).
   - Exits early with an error if `PORTAINER_TOKEN` is not set.

2. **Fetches live Portainer data (read-only)**
   - Calls `GET /api/users`, `GET /api/teams`, and `GET /api/team_memberships` using the `X-API-Key` header.

3. **Finds orphaned memberships**
   - Maps Portainer `UserID` values to usernames and `TeamID` values to team names.
   - If a membership references a `UserID` that no longer exists (for example, after recreating an OAuth user), it records an **`ORPHAN`** finding.

4. **Compares desired vs. actual access (drift)**
   - Checks every team and member in `config/role_mappings.json` against Portainer's live memberships:
     - `MISSING-TEAM`: Team exists in your JSON model but not in Portainer.
     - `ADD`: User should be on the team but is missing.
     - `REMOVE`: User is on the team but not listed in the model.
     - `ROLE`: User's role (`leader` vs. `member`) does not match the model.

5. **Builds and saves two HTML snapshots**
   - Escapes all dynamic text with `html.escape()` before inserting it into the HTML template.
   - Writes:
     - `reports/latest.html` (always overwritten with the newest run)
     - `reports/rbac_report_YYYY-MM-DD.html` (dated archive for that day)

---

## Status Badges in the Report

| Badge | Color | Meaning |
| :--- | :--- | :--- |
| `CLEAN` | Green | Zero drift and zero orphans; live state matches the model. |
| `ADD` / `REMOVE` / `ROLE` / `MISSING-TEAM` | Yellow | Configuration drift that needs review. |
| `ORPHAN` | Red | Stale membership pointing to a missing user ID; needs manual cleanup. |

---

## Usage & Safety Notes

- **Token hygiene:** Pass `PORTAINER_TOKEN` for the run and `unset PORTAINER_TOKEN` right after.
- **No write actions:** There are no delete or sync buttons in the generated HTML; cleanup remains an intentional manual step.
- **Lab TLS note:** `PORTAINER_INSECURE=1` disables certificate verification for self-signed lab endpoints. Set `PORTAINER_INSECURE=0` if you use trusted certificates.
