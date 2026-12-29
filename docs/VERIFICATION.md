# AgroShift verification and handoff

SE-314L · 21 December 2026

Use the [living plan](PLAN.md) for setup and the [topic map](TOPIC_TO_CODE.md) for the viva. The results here describe a disposable local environment. No production deployment or live farmer trial took place.

## Reproduce the checks

Use Python 3.12, Node 22 and PostgreSQL. Follow Phase 1 local setup in PLAN.md, including the fixture, backend environment and separate worker. Use a development role that can create the test database. From the project root run these in PowerShell.

```powershell
Push-Location backend
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py spectacular --validate --fail-on-warn --file "$env:TEMP/agroshift-schema.yml"
python -m pytest -q
Pop-Location
npm --prefix frontend run build
```

For the browser audit use a disposable English-language account with a saved field, a marker and a completed feasible eight-slot baseline with a genetic trace. Use the worked example in TOPIC_TO_CODE.md. Start Django on loopback port 8000 and Vite on 5173. The audit signs in, changes the account language, restores English on success and signs out. It replaces external OSM tile requests with empty responses, so visual map-tile quality is outside its scope.

Install the two optional QA dependencies outside the application and supply credentials in the process environment. Keep credentials out of source control.

```powershell
$qa = Join-Path $env:TEMP 'agroshift-browser-qa'
npm install --prefix $qa playwright-core@1.66.1 axe-core@4.14.1
$env:NODE_PATH = Join-Path $qa 'node_modules'
$env:CHROME_PATH = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$env:DEMO_EMAIL = Read-Host 'Disposable account email'
$env:DEMO_PASSWORD = [Net.NetworkCredential]::new('', (Read-Host 'Password' -AsSecureString)).Password
try { node frontend/tests/audit.cjs } finally { Remove-Item Env:DEMO_PASSWORD }
```

## Recorded results

| Scope | Evidence | Outcome |
|---|---|---|
| PostgreSQL | All tests in backend/tests | 33 passed. Django system check, migration drift and strict OpenAPI checks passed. |
| Production assets | Vite build | Passed. Entry JS 85.61 kB gzip. Separate Leaflet map 45.52 kB and Cartesian chart 119.93 kB gzip. These are transfer estimates, not real-device timing. |
| Navigation | [Browser audit](../frontend/tests/audit.cjs) | 13 routes × English and Urdu × 360, 768 and 1440 px, plus sign-in and Search. 80 axe scans, zero violations in the tested rule set. No document-width overflow or long running animation in reduced-motion mode. |
| Keyboard and accessibility tree | Chrome, Playwright | Skip link, search activation, Escape focus return, keyboard navigation, editable map marker, expanded algorithm sections and convergence data table. Checked heading exposure with ARIA snapshots. |
| Deployment profile | Django WSGI import and deploy check with debug off, a temporary secret, HTTPS redirect enabled and HSTS 300 seconds | Import passed. Strict deploy check reported W005 and W021. Subdomain coverage and preload are off. |
| Earlier integration exercises | Phase 2–5 handoffs in PLAN.md | Real NASA run, forecast, What-If, reminders with mock delivery, chat fallback and replay, simulated speech, records and manual quote CRUD, rendered A4 report and 20-year heatmap. External calls were not all repeated in Phase 6. |

## Human review still needed

1. With NVDA or VoiceOver, follow the skip link, navigate by landmark and heading, select a field, open the algorithm disclosures and read a heatmap cell with both headers. Confirm Search returns focus and an invalid form announces its error. Automated scans and accessibility trees do not establish screen-reader or WCAG conformance.
2. Have a fluent reviewer check draft Urdu, Punjabi and Sindhi. Confirm bidirectional pronunciation of crop names, dates and PKR. English technical text remains in places and the PDF is English. Test real microphone permission, dictation and installed voices on target devices.
3. With consent and a backend key, check Gemini evidence selection against a non-sensitive field. Verify unsupported facts, injection attempts and dosing refusals in each language. Confirm real HTTPS Web Push delivery and revocation with deployment credentials. Recheck the actual SoilGrids response before relying on soil values. AMIS prices remain manual.
4. Check the course submission date and source-asset permissions before public release. Retain attribution for the wheat photo and map tiles. Keep satellite imagery disabled until permission is confirmed.

## Deployment checklist

- Build frontend/dist and serve its contents at the origin root. Proxy /api/ to a supervised WSGI server loading config.wsgi:application from backend. Use the same PostgreSQL and environment for the data worker and reminders. Preserve CSRF headers, cookies and event-stream delivery. Disable proxy buffering for messages. Check the schema and sign-in on the final origin.
- Disable DJANGO_DEBUG, supply a private DJANGO_SECRET_KEY, restrict DJANGO_ALLOWED_HOSTS and DJANGO_CSRF_TRUSTED_ORIGINS, and use HTTPS. Ensure the application sees the real request scheme. Enable DJANGO_SSL_REDIRECT=1 only after verifying scheme handling, or enforce redirection at the proxy. DJANGO_HSTS_SECONDS defaults to zero. A short test value of 300 was used only for the local check. Review the actual domain and all subdomains before deciding on HSTS expansion or preload.
- Run python manage.py check --deploy on the target configuration. No production host was provided. Review warnings rather than suppressing them. Back up the database before migrations, test restoration and avoid logging chat content, provider secrets or exact coordinates. For multiple workers, verify shared quota enforcement after chat deletion.
- After deployment, smoke-test a new disposable account, saved field, data retrieval, rotation, PDF, record summary and sign-out. Confirm cross-account isolation, deployment-specific browser permissions and an expired forecast. Never treat a historical drought risk as a live warning.
