# ORBIS — developer handbook

ORBIS is the staff HR app of Aeden Fruits International (and its sister company Aeden Fresh).
This page is for a developer who has to support or change it. Read it fully before the first change.

## 1. What runs where

| Part | Where | Notes |
|---|---|---|
| App (web page, works offline, can be added to home screen) | `index.html` in this repo, served by GitHub Pages at **aedenorbis.com** (`CNAME`) | One self-contained file: HTML, CSS and all JavaScript. |
| Test copy of the app | `test/index.html` → aedenorbis.com/test/ | Keep it identical to `index.html`, except it points at the TEST database. |
| Offline cache | `sw.js` | Cache name `orbis-vNNN`. Bump it on every release so phones pick up the new version. |
| Database, sign-in, files | Supabase project `yeiqyroqjvmwbecbgyvb` (Mumbai, `ap-south-1`) | Postgres + Row Level Security, Storage buckets, Edge Functions, cron. |
| Test database | Supabase project `yjcouatcnvhlxnemcacg` | Only for `test/index.html`. |
| Push notifications | Edge Function `orbis-push`, called by cron every 5 minutes | Sends web pushes for rows in `notifications`; `push_log` stops duplicates. |

Secrets (service key, database password, vault password, mail key) are **never** in this repo and never go in chat or commits.

## 2. How `index.html` is organised

The file grew by adding self-contained blocks. Each newer feature is one block, opened with a marker comment, for example:

```
/* LEAVE-POLICY: leave types and their rules, set by HR in ORBIS Settings */
{ ...
}
```

Search for the marker to find a feature (`PROBATION`, `PAY-FROM`, `SAL-REV`, `RESIGN`, `COMPANIES`, `HR-RULES`, `SETUP-HUB`, `ROLES`, `CELEB-POSTERS`, `LEAVE-POLICY`, …).

Key pieces every block uses:

- `S` — app state (`S.me` signed-in employee, `S.emps` staff visible in the current company scope, `S.view` current page).
- `VIEWS.<name>` — a page. Each returns HTML. Blocks **wrap** a page instead of editing it: `const _x = VIEWS.team; VIEWS.team = async (...a) => { const h = await _x(...a); ...add a card...; return h; }`.
- `render()` — redraws the current page. `dlg(title, body, buttons)` / `closeDlg()` — dialogs. `toast(msg, isError)`.
- `q(sb.from(...))` — database call that throws on error. `rpc(name, args)` — call a database function.
- `C()` — settings from `app_settings.data` (one JSON row). `saveSettings(patch)` merges into it.
- `isAdmin()` — HR / MD / developer. `S.coAdm` — company HR (HR for one company only). `coVisId(id)` — is this employee in the current company scope.
- Click handling is by `data-*` attributes and one `document.addEventListener('click', …)` per block.

New blocks go just before `</script></body></html>` at the end of the file.

## 3. Database rules that matter

- **Row Level Security is on for every table.** Staff read and write only their own rows; HR (`is_admin()`) sees everyone; managers see their team through helper functions.
- **Company separation:** every table with an employee column has the `co_guard` policy (rows of a hidden company are invisible). New tables get it automatically by an event trigger — check it is there.
- `me()` returns the signed-in employee id; `is_admin()`, `co_adm(emp)`, `rsg_can_hr(emp)`, `hr_ids_for(emp)` decide HR rights.
- `rsg_notify(ids[], title, body, url, tag)` creates notifications (the push cron sends them). The `tag` decides which screen a tap opens (handled in `nfDeep` in the app).
- Business rules that must not be bypassed are checked **in the database**, not only in the app — e.g. `leave_policy_check` (trigger on `leave_requests`), `set_photo`, `celeb_decide`, `prob_*`.
- Private details (bank, PAN, salary) are encrypted in the app before they are stored (`employee_private`, `doc_vault`). Without the HR vault password they cannot be read — not even by a developer.

Daily jobs (cron, times in UTC): `orbis-push` (5 min), `orbis-brk` and `orbis-early-out` (every minute), `orbis-recurring` and `orbis-plan-routines` (00:05 / 00:10 IST), `orbis-exit-daily`, `orbis-prob-daily`, `orbis-celeb-prep` (posters, 07:30 IST), festive greetings on 25 Dec and 1 Jan, `orbis-cron-cleanup`.

Storage buckets: `orbis-photos` (profile photos, `<employee id>.jpg`), `orbis-docs` (encrypted documents), `orbis-medical` (sick-leave certificates), `orbis-tasks`, `orbis-reviews`, `orbis-app`.

## 4. Making a change safely

1. Change `index.html` **and** `test/index.html` the same way (a small script with exact find-and-replace and a check that each text was found once is the safest).
2. Database changes go in as named migrations. Test risky functions inside a block that ends with an error, so everything rolls back.
3. Run the tests (section 5). All must pass.
4. Release:
   - bump `<meta name="orbis-build" content="…">` in both HTML files and `orbis-vNNN` in `sw.js`;
   - commit with a plain-words message, push to `main`;
   - GitHub Pages publishes in about a minute; open ORBIS and check the changed screen as a real staff member and as HR.
5. **Only one live release a day** (staff notice updates). Changes to check-in / check-out only after 8 PM, and always try a check-in and check-out afterwards.

## 5. Tests

```
sh tests/run.sh
```

- Checks every script block in both HTML files for syntax errors.
- `tests/smoke.py` opens every page as staff, HR and MD with fake data (`tests/stub.js`) and fails on any page error or a missing punch card.
- `tests/leak.py admin|coadm` adds a hidden-company employee and fails if her name shows on any page. (Staff are protected by the database rules, which fake data cannot test.)

Needs Python 3, `pip install playwright`, and Google Chrome (`CHROME=/path/to/chrome` if it is elsewhere).
**Never put real staff data in `tests/`** — this repo is published.

## 6. Payroll in one paragraph

Payroll starts from `C().payFrom` (December 2026). `salaryRows(month)` turns attendance, leave, late marks and holidays into payable days; `payCalc(ctc, row, extras)` turns that into a payslip: basic/HRA/conveyance split from `C().pay`, loss of pay = monthly salary ÷ 30 × LOP days (whole salary if absent the whole month), PF 12 % of earned basic up to `pfCap`, ESI 0.75 % rounded up when monthly salary ≤ ₹21,000 (per-person switch), plus bonus, advance, TDS, professional tax, KLWF and other entries typed by HR. November 2026 payslips were imported from the company salary statement; ORBIS's formula reproduces 36 of the 37 (the 37th has ESI switched off).

## 7. People and access

- GitHub organisation / account: **Aedenfruits** (repo `orbis`).
- Supabase organisation owned by the company.
- Domain aedenorbis.com — DNS at the company's registrar.
- App roles are set inside ORBIS (Settings → Roles & permissions); only the MD can make someone HR.
