# Step 6 QA · 24 December 2026

The production frontend used Vite preview with the Django proxy and disposable PostgreSQL database. The QA process adds http://127.0.0.1:4173 to DJANGO_CSRF_TRUSTED_ORIGINS locally. Production settings are unchanged. Validate that /api/v1/auth/csrf returns 200 before opening Chrome. Run npm.cmd run build in frontend first. Use the disposable credentials and browser runtime described in VERIFICATION.md. Keep credentials outside source.

| Check | Evidence |
|---|---|
| Backend | From backend run pytest -q tests. 80 passed. Includes mock provider and safety coverage. |
| Browser | From root run node frontend/tests/audit.cjs with PAGE_REVIEW=1, FINAL_QA=1, AUDIT_FARM set to NASA verification and AUDIT_FIELD to Faisalabad. 121 automated scans, zero findings. |
| Coverage | 13 workspace routes and two auth modes × two languages × four widths (360, 768, 1440, 1920) plus one search dialog. Height 850 px. Includes axe WCAG A/AA tags, ARIA snapshot headings, skip link, Escape focus return, keyboard marker operation, expanded planner traces, page overflow, direction and reduced motion. Map tiles stubbed. |
| Recovery | node frontend/tests/states.cjs simulated delayed, HTTP 503, empty and restored crop catalog responses at 360 px in both locales. No live records changed. |
| Runtime fix | Moving from Chat to Help could access a detached glass ref. Pointer handlers now use the active event target. Regression test hovers Chat before navigation. |
| Performance fix | Preload the licensed hero and same-origin session fetch in frontend/index.html. No response is embedded in HTML. Mobile performance initially 88, then 89 with photo preload, then 90 with both. Scores vary with host load. |

## Lighthouse 12.8.2

Headless Chrome, public login and landing view on the production preview. Default mobile and desktop preset, performance and accessibility categories. Final run used a separate loopback build preview on port 4174. Values are single lab observations. The automated route audit covers authenticated pages separately.

| Profile | Performance | Accessibility | Largest contentful paint | Layout shift |
|---|---:|---:|---:|---:|
| Mobile | 90 | 100 | 3.5 s | 0.001 |
| Desktop | 100 | 100 | 0.7 s | 0.001 |

Mobile paint remains slower than desirable. No physical device or human screen-reader session was available. Accessibility tree checks cannot verify spoken output. Native Urdu review, Safari and Firefox, live Gemini with rotated credentials, external tile availability, unavailable soil and broad failure-state testing beyond the catalog remain open. Earlier throttled animation results are in PLAN.md.

## Screenshot index

Captures show the viewport, with full-page auth captures. The field and farm names are demo labels. The three links per language correspond to 360, 768 and 1440 px.

| View | English | Urdu RTL |
|---|---|---|
| login | [360](screenshots/step6/login-en-360.png) · [768](screenshots/step6/login-en-768.png) · [1440](screenshots/step6/login-en-1440.png) | [360](screenshots/step6/login-ur-360.png) · [768](screenshots/step6/login-ur-768.png) · [1440](screenshots/step6/login-ur-1440.png) |
| signup | [360](screenshots/step6/signup-en-360.png) · [768](screenshots/step6/signup-en-768.png) · [1440](screenshots/step6/signup-en-1440.png) | [360](screenshots/step6/signup-ur-360.png) · [768](screenshots/step6/signup-ur-768.png) · [1440](screenshots/step6/signup-ur-1440.png) |
| dashboard | [360](screenshots/step6/dashboard-en-360.png) · [768](screenshots/step6/dashboard-en-768.png) · [1440](screenshots/step6/dashboard-en-1440.png) | [360](screenshots/step6/dashboard-ur-360.png) · [768](screenshots/step6/dashboard-ur-768.png) · [1440](screenshots/step6/dashboard-ur-1440.png) |
| fields | [360](screenshots/step6/fields-en-360.png) · [768](screenshots/step6/fields-en-768.png) · [1440](screenshots/step6/fields-en-1440.png) | [360](screenshots/step6/fields-ur-360.png) · [768](screenshots/step6/fields-ur-768.png) · [1440](screenshots/step6/fields-ur-1440.png) |
| planner | [360](screenshots/step6/planner-en-360.png) · [768](screenshots/step6/planner-en-768.png) · [1440](screenshots/step6/planner-en-1440.png) | [360](screenshots/step6/planner-ur-360.png) · [768](screenshots/step6/planner-ur-768.png) · [1440](screenshots/step6/planner-ur-1440.png) |
| studio | [360](screenshots/step6/studio-en-360.png) · [768](screenshots/step6/studio-en-768.png) · [1440](screenshots/step6/studio-en-1440.png) | [360](screenshots/step6/studio-ur-360.png) · [768](screenshots/step6/studio-ur-768.png) · [1440](screenshots/step6/studio-ur-1440.png) |
| guide | [360](screenshots/step6/guide-en-360.png) · [768](screenshots/step6/guide-en-768.png) · [1440](screenshots/step6/guide-en-1440.png) | [360](screenshots/step6/guide-ur-360.png) · [768](screenshots/step6/guide-ur-768.png) · [1440](screenshots/step6/guide-ur-1440.png) |
| whatif | [360](screenshots/step6/whatif-en-360.png) · [768](screenshots/step6/whatif-en-768.png) · [1440](screenshots/step6/whatif-en-1440.png) | [360](screenshots/step6/whatif-ur-360.png) · [768](screenshots/step6/whatif-ur-768.png) · [1440](screenshots/step6/whatif-ur-1440.png) |
| alerts | [360](screenshots/step6/alerts-en-360.png) · [768](screenshots/step6/alerts-en-768.png) · [1440](screenshots/step6/alerts-en-1440.png) | [360](screenshots/step6/alerts-ur-360.png) · [768](screenshots/step6/alerts-ur-768.png) · [1440](screenshots/step6/alerts-ur-1440.png) |
| water | [360](screenshots/step6/water-en-360.png) · [768](screenshots/step6/water-en-768.png) · [1440](screenshots/step6/water-en-1440.png) | [360](screenshots/step6/water-ur-360.png) · [768](screenshots/step6/water-ur-768.png) · [1440](screenshots/step6/water-ur-1440.png) |
| records | [360](screenshots/step6/records-en-360.png) · [768](screenshots/step6/records-en-768.png) · [1440](screenshots/step6/records-en-1440.png) | [360](screenshots/step6/records-ur-360.png) · [768](screenshots/step6/records-ur-768.png) · [1440](screenshots/step6/records-ur-1440.png) |
| market | [360](screenshots/step6/market-en-360.png) · [768](screenshots/step6/market-en-768.png) · [1440](screenshots/step6/market-en-1440.png) | [360](screenshots/step6/market-ur-360.png) · [768](screenshots/step6/market-ur-768.png) · [1440](screenshots/step6/market-ur-1440.png) |
| chat | [360](screenshots/step6/chat-en-360.png) · [768](screenshots/step6/chat-en-768.png) · [1440](screenshots/step6/chat-en-1440.png) | [360](screenshots/step6/chat-ur-360.png) · [768](screenshots/step6/chat-ur-768.png) · [1440](screenshots/step6/chat-ur-1440.png) |
| help | [360](screenshots/step6/help-en-360.png) · [768](screenshots/step6/help-en-768.png) · [1440](screenshots/step6/help-en-1440.png) | [360](screenshots/step6/help-ur-360.png) · [768](screenshots/step6/help-ur-768.png) · [1440](screenshots/step6/help-ur-1440.png) |
| settings | [360](screenshots/step6/settings-en-360.png) · [768](screenshots/step6/settings-en-768.png) · [1440](screenshots/step6/settings-en-1440.png) | [360](screenshots/step6/settings-ur-360.png) · [768](screenshots/step6/settings-ur-768.png) · [1440](screenshots/step6/settings-ur-1440.png) |