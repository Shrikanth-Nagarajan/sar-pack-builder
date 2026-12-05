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
python3 build_demo.py # inlines the outputs into template.html -> index.html and demo/sar-pack-builder.html
```

`index.html` is the standalone demo. `demo/sar-pack-builder.html` is the same page body, used for the Claude artifact version.

## Files

- `gen.py` - synthetic bank: 583 customers, 76,209 transactions, planted structuring, mule, layering and dormant-reactivation patterns, plus legitimate lookalikes.
- `pipeline.py` - five stand-in monitoring rules (R1-R5), case building, numbered facts linked to source transactions.
- `verifier.js` - the checker. Extracts amounts, counts, dates and names from each sentence and confirms they appear in the facts that sentence cites.
- `evalv.js` - checker evaluation.
- `model_drafts.json` - three narratives written freely by Claude from the fact sheets. They were written on an earlier run in dollars and converted to sterling and UK wording; the facts and figures are unchanged.
- `build_demo.py` - builds the demo pages.

## Results (5 Dec 2026, sterling run)

- 70 alerts, 41 cases; 28 of 30 planted patterns surfaced, 13 lookalike cases.
- Checker caught 459 of 473 planted factual errors (97%).
- False alarms: 0 in 456 template sentences; 1 in 31 sentences of free prose.
- Blind spot: 0 of 246 invented claims with no figure, date or name were caught.

## Limits

Synthetic data only, in sterling, with the UKFIU filing checklist (glossary codes, DAML decision) as the default and a US FinCEN checklist alongside. The UK has no cash transaction reporting threshold, so rule R1 uses an illustrative internal threshold: repeated cash deposits just under £10,000. No integration with a real case management system. The monitoring rules are a stand-in, not the product. Live model drafting only appears inside the Claude artifact version; the standalone page shows the three committed model drafts.
