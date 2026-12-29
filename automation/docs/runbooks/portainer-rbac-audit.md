# Runbook: Portainer RBAC Audit & HTML Report (`RIVENDELL`)

**Purpose:** Run a read-only check comparing live Portainer team memberships against `config/role_mappings.json`, generate a color-coded HTML status card, and review it locally on Windows without leaving extra web servers running.

- **Host:** `RIVENDELL` (`10.10.1.30`)
- **Portainer URL:** `https://10.10.1.30:9443`
- **Project path:** `~/orip-automation/`
- **Script:** `~/orip-automation/scripts/rbac_report_html.py` (read-only)
- **Desired state model:** `~/orip-automation/config/role_mappings.json`

---

## Quick Checklist

- [ ] Prompt for `PORTAINER_TOKEN` securely on `RIVENDELL`
- [ ] Run `rbac_report_html.py`
- [ ] Run `unset PORTAINER_TOKEN` immediately after
- [ ] Pull `latest.html` from Windows PowerShell (outside SSH)
- [ ] Open `portainer-rbac-latest.html` and verify badge status

---

## Step 1: Generate the Report (On `RIVENDELL` via SSH)

```bash
read -s -p "PORTAINER_TOKEN: " PORTAINER_TOKEN && echo && export PORTAINER_TOKEN
python3 ~/orip-automation/scripts/rbac_report_html.py
unset PORTAINER_TOKEN
ls -la ~/orip-automation/reports/
```

**Expected output:**
- Prints `Wrote /home/oripadmin/orip-automation/reports/latest.html and .../rbac_report_YYYY-MM-DD.html (X finding(s)).`
- Both `latest.html` and a dated `rbac_report_YYYY-MM-DD.html` appear in `~/orip-automation/reports/`.

---

## Step 2: Copy & View on Windows (PowerShell — Outside SSH)

Open a **Windows PowerShell** window (prompt starts with `PS `, **not** `oripadmin@rivendell`) and pull the latest snapshot:

```powershell
scp oripadmin@10.10.1.30:/home/oripadmin/orip-automation/reports/latest.html "C:\Users\Administrator\Desktop\portainer-rbac-latest.html"
```

Double-click `portainer-rbac-latest.html` on the Desktop to open it in Edge or Chrome.

> **Pitfall:** Never run `scp` with Windows paths (`$env:USERPROFILE` or `C:\Users\...`) inside the Linux SSH session—Linux will treat the string as a literal filename in `~/orip-automation/`.

---

## Step 3: Interpret the Status Card

| Badge | Color | Meaning | Action |
| :--- | :--- | :--- | :--- |
| `CLEAN` | Green | Live memberships match `config/role_mappings.json` with 0 orphans. | Done. No changes needed. |
| `MISSING-TEAM` | Yellow | Team exists in `role_mappings.json` but not in Portainer. | Confirm whether the team was renamed, deleted, or needs creation. |
| `ADD` / `REMOVE` / `ROLE` | Yellow | Membership or role (`leader` vs. `member`) differs from the model. | Update either Portainer or `config/role_mappings.json` so they match. |
| `ORPHAN` | Red | Membership points to a deleted or recreated user ID (common after OAuth user recreation). | Note the `Membership ID`, confirm via `/api/team_memberships`, and remove only the stale record. |

---

## Step 4: Handling `ORPHAN` Findings (If Any)

1. Confirm which user IDs are stale via a read-only check before removing anything.
2. Delete **only** the confirmed orphaned membership `Id` values intentionally via Portainer or direct API call.
3. Re-run **Step 1** and **Step 2** until the status card shows **`CLEAN — No drift or orphans` (0 findings)**.

---

## Environment Variables (Optional Overrides)

| Variable | Default | Notes |
| :--- | :--- | :--- |
| `PORTAINER_TOKEN` | *(required)* | Must be set for the run and unset immediately after. |
| `PORTAINER_URL` | `https://10.10.1.30:9443` | Override if Portainer moves to a different host/port. |
| `RBAC_MODEL_PATH` | `~/orip-automation/config/role_mappings.json` | Path to desired team/role mapping JSON. |
| `PORTAINER_INSECURE` | `1` | Set to `0` once using trusted TLS certificates. |

---

## Notes & Safety Guardrails

- The HTML generator is strictly **read-only**—there are no delete or sync buttons in the report.
- Always run `unset PORTAINER_TOKEN` after generating a report.
- If `RIVENDELL` is rebooted for maintenance/kernel updates, re-run **Step 1** once Portainer is back up to confirm the baseline stayed clean.
