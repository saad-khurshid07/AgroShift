# Translation review

English is the source. All six Arabic-script translations are machine drafts. No language has been verified by a native reviewer. Saraiki and Balochi have limited beta coverage. A populated cell does not certify accuracy.

## Review workflow

1. Copy [the UTF-8 CSV](TRANSLATION_REVIEW.csv) before review. Import every column as text to preserve symbols and dates. Each row identifies a namespace and source key. Compare the English value with the target cell. Blank means English fallback.
2. Enter the language code, location or dialect, and suggested replacement in corrections. Include reviewer name or initials with permission, date and status (needs work, accepted, disputed). Keep the source key unchanged. Return a separate copy per reviewer. Avoid real field identifiers.
3. Apply reviewed changes to frontend/src/locales/CODE.json under the matching namespace or frontend/src/locales/glossary/CODE.json. Check the same terms in backend/chat/language.py and scope.py, and the embedded report labels in backend/rotation/field_report.py. The spreadsheet covers the frontend dictionary, not dynamic field data, provider text or every server phrase.
4. From the project root run `python scripts/export_translations.py`. This replaces the generated CSV and resets its review columns. Preserve annotated copies separately. Re-run frontend/tests/languages.cjs and backend/tests/test_languages.py with the demo setup in VERIFICATION.md. Record verified scope, reviewer and date in CONTEXT.md before changing badges.

## Reviewer checklist

- [ ] Confirm script, spelling and region. Check Shahmukhi Punjabi, Saraiki and Balochi variants with speakers from the target region.
- [ ] Read login, navigation, field selection and farm actions aloud. Flag ambiguous instructions, fallback English and clipped controls.
- [ ] Compare crop names, Rabi/Kharif, irrigation, soil, drought, frost and heat with the glossary. Confirm units, negative values, decimal separators, date order and both numeral modes.
- [ ] Open all eight report sections, shared view and print preview. Check source, confidence, unavailable evidence, seasonal thresholds, historical vs forecast risk and expert advice. Compare numbers with English.
- [ ] Ask the assistant about water, alerts and scores. Test missing data, off-topic and chemical-dose refusals. Confirm no prescription or invented answer appears. Review speech only where supported.
- [ ] Check keyboard focus, chart time order, slider direction and drawer entry at 360, 768 and 1440 CSS pixels. Inspect punctuation, mixed Latin text and joining marks.
- [ ] Have an agricultural specialist review safety-critical wording independently before relying on it in the field.
