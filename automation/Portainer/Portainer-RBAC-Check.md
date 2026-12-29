## Portainer RBAC Check: Why Recreating OAuth Users Leaves "Orphans"

### What happened
When `gandalf` and `frodobaggins` were recreated through OAuth, Portainer assigned them new user IDs (`4` and `5`), but old team-membership records for `UserID 2` and `UserID 3` stayed behind.

### How to think about it
- **Users** = people
- **Teams** = groups
- **Memberships** = tickets linking a person to a team
- **Orphan** = an old ticket pointing to a user ID that no longer exists

### Changes
1. Ran a read-only check (`rbac_diff.py`) to spot mismatches without editing permissions.
2. Confirmed the two leftover membership records (`Id: 1` and `Id: 2`) via the API, then removed them.
3. Re-ran `rbac_diff.py` until it reported **0 findings**, and saved `reports/rbac_diff_2026-12-29.txt`.
