# SAR Pack Builder (prototype)

Alert to evidence sheet to cited SAR narrative, with every sentence checked against source transactions before an investigator decides. All data is synthetic.

By Shri Nagarajan.

- **Clickable prototype:** https://shrikanth-nagarajan.github.io/sar-pack-builder/ (or open `index.html`; no install, all data inlined)
- **One-page brief:** https://shrikanth-nagarajan.github.io/sar-pack-builder/brief.html

## Run it

```
python3 gen.py        # writes data/customers.csv, data/transactions.csv, data/config.json
python3 pipeline.py   # monitoring rules, cases, fact sheets, baseline drafts -> out/cases.json
node evalv.js         # tests the checker against clean, reformatted and corrupted drafts -> out/eval.json
```

`index.html` is the standalone demo (a full HTML page wrapping `demo/sar-pack-builder.html`). `demo/sar-pack-builder.html` is the page body used for the Claude artifact version (it is built by inlining `out/cases.json`, `out/eval.json`, `model_drafts.json` and `verifier.js` into `template.html`).

## Files

- `gen.py` - synthetic bank: 583 customers, 76,209 transactions, planted structuring, mule, layering and dormant-reactivation patterns, plus legitimate lookalikes.
- `pipeline.py` - five stand-in monitoring rules (R1-R5), case building, numbered facts linked to source transactions.
- `verifier.js` - the checker. Extracts amounts, counts, dates and names from each sentence and confirms they appear in the facts that sentence cites.
- `evalv.js` - checker evaluation.
- `model_drafts.json` - three narratives written freely by Claude from the fact sheets.

## Results (15 Nov 2026)

- 70 alerts, 41 cases; 28 of 30 planted patterns surfaced, 13 lookalike cases.
- Checker caught 459 of 473 planted factual errors (97%).
- False alarms: 0 in 456 template sentences; 1 in 31 sentences of free prose.
- Blind spot: 0 of 246 invented claims with no figure, date or name were caught.

## Limits

Synthetic data only. The synthetic bank, amounts and rule R1 (cash just under a reporting threshold) are modelled on US reporting; the UKFIU profile switches the filing checklist (glossary codes, DAML decision), not the monitoring rules. No integration with a real case management system. The monitoring rules are a stand-in, not the product. Live model drafting only appears inside the Claude artifact version; the standalone page shows the three committed model drafts.
