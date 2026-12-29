# AgroShift interface audit

## 24 December 2026 · Round 3 surface audit

[Paired English screenshots at three widths](screenshots/round3/glass/README.md). The earlier observations below describe historical builds.

| Location in frontend/src | Previous background | Task 5 treatment |
|---|---|---|
| Auth.jsx, main.jsx, Navigation.jsx | Nearly opaque sign-in and signup, cream toolbar, solid drawer gradient, solid search panel, toast | Raised auth, forest-backed toolbar, overlay drawer, search dialog and mobile sheet, notification overlay |
| shared.jsx, PlaceSearch.jsx | Solid empty states and notices, pale evidence details, standalone search dropdown blur | Shared glass for empty states, messages, sources, map search and dropdown. Denser inner tint behind suggestions to mask map labels |
| Dashboard | Dark weather inset, cream panels, opaque daily and monthly tiles | Photographic hero with shaded glass inset, raised panels, tinted nested forecast and month details |
| Fields, Guide, Intelligence | Cream field forms, green facts, solid green report and paper folds | Raised controls, map frame, crop list and calendar. Shared glass for summary, private and public reports, share controls and eight folds. Preserve paper print |
| Planner, Insights, ClimateReport | Solid results block, opaque inactive cards and selected row, white evidence panels | Raised comparison, selected mint rim and directional stripe, nested seasonal cells, risk cards, water limits, explanation panels and report controls |
| Studio, WhatIf | Beige template, strip and comparison blocks, solid scenario surfaces | Nested saved plans, yearly cells, templates, comparison, scenario cards, chart and form containers |
| Alerts, Water | Pale warnings, solid countdown and canal card | Tinted notices, risk cards, tree details, raised water panels and nested countdown |
| Ledger, Profit | Opaque records, totals, empty states, price cards, profit fieldsets, ranking and dialogs | Raised Records and Market, nested entries, totals and assumptions, overlay add/edit dialogs and sheets |
| Chat, Support | Pale controls, opaque chat, Help and Settings panels | Shared controls, conversation, message cards, preference and help panels |

Native select menus are browser-owned. Inputs, action buttons, semantic badges, the question bubble, table headings, data marks, map tiles and photographs retain their distinct visual encodings. Glass applies to their containers. Overlay dialogs in the browser top layer suspend background blur. No additional blur inside a filtered card. Reduced transparency and forced colors disable the effect. See D45 for rendering details.


## AgroShift interface audit · 22 December 2026 PKT

Step 0. Observed sign-in, Dashboard and the saved Faisalabad Planner in the running app. Other screens reviewed in source against the mobile README, PROJECT_CONTEXT and How Data Works. Previous axe results apply only to the previous build. No new Lighthouse run, device performance claims or full screenshot matrix in this audit.

## First impressions and causes

The dashboard repeats the farm and field controls in a large hero. “Provider smoke” and “Faisalabad test point” consume the strongest positions while the farmer's immediate problem, missing weather, sits below. The hero overlay obscures most of the wheat image. These are demo record names, not hard-coded copy. Keep real field identity but avoid repeating it. Do not rename user data automatically.

The planner shows a new comparison form above a saved result. In the observed view the cap was blank and tiers showed Medium while the stored 4,800 mm run was computed from other inputs. A message requested history while the old results reported complete coverage. This makes the product look unfinished even with correct numbers. Resolve the data mismatch before decorative work. See [data audit](DATA_AUDIT.md).

## Component review and proposed page plan

All source paths are under frontend/src. The last column is proposed, pending approval. Each row is a Step 4 task, Not started.

| Screen and source | Current friction | Layout, focus and motion |
|---|---|---|
| Landing hero · Auth.jsx, styles.css | Photography and sign-in share one view. The large heading offers little explanation of the decision or evidence. | Retain credited Pakistan photography, use an asymmetric horizon crop and one example of the three-way decision. Single soft hero reveal with restrained parallax. |
| Sign-in and signup · Auth.jsx | Generic panel treatment and repeated controls compete with the hero. Validation needs reserved space. | Narrow glass form, pinned locale switch, inline validation, password visibility, focus edge, nudge, submission progress and success tick. |
| Dashboard · screens/Dashboard.jsx | Field name dominates. Two refresh controls and collapsed source disclosures obscure freshness and pending work. | Field and season line over photo, priority action for missing data, seven-day strip and draggable season rail. Matching skeletons, stagger, snap and refresh confirmation. |
| Map setup · screens/Fields.jsx, FieldMap.jsx | Form and map compete. A changed pin has no clear consequence for previous evidence. | Large map with search/GPS toolbar, coordinate alternative and docked form. Preview changed data scope before save. Marker landing, staged sheet, elastic return. |
| Planner · screens/Planner.jsx, Insights.jsx | Repeated equal cards, long form, heatmap between plan selection and reasoning. Draft and saved inputs are visually conflated. | Separate run banner and editable draft. Lead with selected outcome, align alternative deltas in a compact comparison. Attach explanation and E1 sections to selection. Shared layout transition, score sweep, focus rim. |
| Alerts · screens/Alerts.jsx, Insights.jsx | Unavailable and quiet periods need different messages. Tree jargon precedes a farmer's need to act. | Three-day dated list, action and severity first, path and tree disclosed underneath. Stagger and acknowledgement pulse. Keep historical exposure separate. |
| What-If · screens/WhatIf.jsx | Controls and chart do not lead with the paired change. Recharts bars have animation disabled. | Paired before/after values with units and fixed crop order, rain chart and text table. Stretch toggles, first-view bars and score ring. |
| Crop Guide · screens/Guide.jsx | English month names, catalog-only slider, no field stress context. | Crop portrait where licensed, stage rail, calendar and observed suitability in separate bands. Elastic slider and keyboard steps with RTL-aware travel. |
| Studio · screens/Studio.jsx | Template lists and saved plans use similar visual weight. Stress test leaves the page. | Goal filters above builder, year ribbon and comparison tray. Show whether a plan was evaluated. Elastic carousel, favorite tick, staged comparison. |
| Records · screens/Ledger.jsx | Totals, filters and rows use repeated panels. Empty journal is a single sentence. | Ledger with one net amount, subordinate dated entries and a keyboard-accessible editor sheet. Count-up, save tick and filter transitions. |
| Market · Ledger.jsx, ledger.css | Manual prices and recorded sales require distinct units and time scales. Zero sales bars can look like zero prices. | Separate manual quote ledger, six-month sales and E2 estimate workspace. Range bars, break-even marker, elastic controls and reduced-motion numeric updates. |
| Chat · screens/Chat.jsx, chat.css | Settings consume a full column, equal-weight chips and a short scrolling log crowd the conversation. No distinct farming-only refusal. | Field and language strip, collapsible history, staged conversation, sticky composer. Floating shortcut, checked message entrance and one screen-reader announcement per reply. |
| Help · screens/Support.jsx | Single dense text column. | Task index, short linked steps, evidence glossary and credits. Keyboard disclosures with simple fades. |
| Settings · Support.jsx | Short generic panel mixes locale and reminder navigation. | Group language preview, reminder availability and farm preferences. Selected pill and save confirmation. |

## Shared design findings

- main.jsx Workspace uses a 13-item sidebar and a horizontally scrolling top rail on mobile. Destinations disappear beyond the edge. Use a desktop rail, tablet compact rail and mobile bottom navigation with a labeled More sheet. Keep keyboard navigation, active state and skip link.
- styles.css applies the same thin border, blur and elevation to .panel over an almost uniform canvas. There is little texture to refract. Keep solid surfaces behind numbers, tables and long text. Reserve glass for important containers over photography or color boundaries.
- The large serif scale works on the hero but repeats across utility screens. Use smaller operational headings, 8-point rhythm, readable text widths, tabular numerals and consistent Lucide strokes. Preserve the existing serif, Inter and Arabic fonts unless testing shows a problem.
- shared.jsx Loading renders a generic skeleton. EmptyField and Notice lack distinctions between first use, expired cache, missing coordinates, stalled processing and provider outage. Match placeholders to final dimensions and give each failure one useful action.
- Insights.jsx MotionScore, ConvergencePlot.jsx and WhatIf.jsx split count-up and chart logic. Recharts defaults and CSS route fades do not establish a shared interaction system. Keep text tables and static reduced-motion states. Use intentional edge emphasis, no neon text.
- main.jsx resets scroll to the top on navigation. Preserve context when returning from details. Some English-only labels, left/right chart conventions and fixed transform directions require explicit Urdu review. Test mixed-script dates, units, sliders, tooltip alignment and focus return.

## Review gates

Check login and every route with real data, missing evidence, expired weather, partial results and long Urdu labels. Save EN and Urdu captures at 360/768/1440 px in docs/screenshots in Step 6, plus a 1920 px layout check. Compare contrast on the brightest background, opaque fallbacks, keyboard order, screen readers, reduced motion, touch and mid-range-device scrolling. Preserve existing photo attribution and verify new image rights before use. No visual change has been applied.
