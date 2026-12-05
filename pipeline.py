import csv, json, statistics
from datetime import datetime, timedelta
from collections import defaultdict, Counter
cfg = json.load(open("data/config.json")); HR = cfg["high_risk"]; TH = cfg["threshold"]
BANK = "Larchmere Bank (fictional)"
cust = {r["customer_id"]: r for r in csv.DictReader(open("data/customers.csv"))}
by = defaultdict(list)
for r in csv.DictReader(open("data/transactions.csv")):
    r["amount"] = float(r["amount"]); r["dt"] = datetime.strptime(r["ts"], "%Y-%m-%d %H:%M"); by[r["customer_id"]].append(r)
START = datetime.strptime(cfg["start"], "%Y-%m-%d")
money = lambda x: f"£{x:,.2f}"
COUNTRY = {**HR, "US": "the United States"}
CHANNEL = {"transfer": "bank transfer", "international": "international payment", "cash": "cash"}
dstr = lambda d: f"{d.day} {d.strftime('%B %Y')}"
iso = lambda d: d.strftime("%Y-%m-%d")
def clusters(items, gap_days):
    out, cur = [], []
    for t in items:
        if cur and (t["dt"] - cur[-1]["dt"]).days > gap_days: out.append(cur); cur = []
        cur.append(t)
    if cur: out.append(cur)
    return out

def run_rules(cid, T):
    c = cust[cid]; exp = float(c["expected_monthly_turnover"]); alerts = []
    band = [t for t in T if t["channel"] == "cash" and t["direction"] == "credit" and 8000 <= t["amount"] < TH]
    for cl in clusters(band, 10):
        if len(cl) >= 3: alerts.append(dict(rule="R1", name="Cash deposits just under £10,000", txns=cl))
    inb = [t for t in T if t["direction"] == "credit" and t["channel"] == "transfer" and t["counterparty"] not in ("Card settlement",)]
    best = None
    for i, t in enumerate(inb):
        w = [u for u in inb[i:] if u["dt"] < t["dt"] + timedelta(days=7)]
        tot = sum(u["amount"] for u in w); n = len({u["counterparty"] for u in w})
        if n >= 5 and tot >= 10000:
            outs = [u for u in T if u["direction"] == "debit" and u["channel"] in ("transfer", "international", "cash") and t["dt"] <= u["dt"] < t["dt"] + timedelta(days=9)]
            if sum(u["amount"] for u in outs) >= 0.85 * tot and (best is None or tot > best[0]): best = (tot, w, outs)
    if best: alerts.append(dict(rule="R2", name="Rapid pass-through of third-party funds", txns=best[1], outs=best[2]))
    hw = [t for t in T if t["channel"] == "international" and t["direction"] == "debit" and t["cp_country"] in HR]
    for cl in clusters(hw, 30):
        if len(cl) >= 2 and sum(t["amount"] for t in cl) >= 20000: alerts.append(dict(rule="R3", name="International payments to higher-risk jurisdictions", txns=cl))
    cr = [t for t in T if t["direction"] == "credit"]; best = None
    for i, t in enumerate(cr):
        w = [u for u in cr[i:] if u["dt"] < t["dt"] + timedelta(days=30)]; tot = sum(u["amount"] for u in w)
        if tot >= 5 * exp and tot >= 25000 and (best is None or tot > best[0]): best = (tot, w)
    if best: alerts.append(dict(rule="R4", name="Credits far above declared turnover", txns=best[1]))
    prev = START
    for i, t in enumerate(T):
        if (t["dt"] - prev).days >= 60:
            w = [u for u in T[i:] if u["direction"] == "credit" and u["dt"] < t["dt"] + timedelta(days=7)]
            if sum(u["amount"] for u in w) >= 15000: alerts.append(dict(rule="R5", name="Dormant account reactivated", txns=w, gap=(prev, t["dt"])))
        prev = t["dt"]
    return alerts

KYC_NOTE = {"BENIGN_CASH": "Onboarding file records a cash-intensive retail business; premises visit completed.",
            "BENIGN_PROPERTY": "Completion statement from the conveyancing firm is on file for a property sale and onward purchase.",
            "BENIGN_COLLECTION": "Customer told the branch in advance that they collect payments for a school trip; booking confirmation on file."}
cases, alert_counts = [], Counter()
for cid, T in by.items():
    T.sort(key=lambda t: t["dt"]); al = run_rules(cid, T)
    if not al: continue
    c = cust[cid]; exp = float(c["expected_monthly_turnover"])
    for a in al: alert_counts[a["rule"]] += 1
    flagged = {t["txn_id"]: t for a in al for t in a["txns"]}
    d1 = min(t["dt"] for t in flagged.values()); d2 = max(t["dt"] for t in flagged.values())
    for a in al:
        for t in a.get("outs", []): d2 = max(d2, t["dt"])
    P = [t for t in T if d1.date() <= t["dt"].date() <= d2.date()]
    facts = []
    def F(group, text, nums=(), dates=(), ents=(), src=()):
        facts.append(dict(id=f"F{len(facts)+1}", group=group, text=text, nums=[round(float(n), 2) for n in nums], dates=[iso(d) if not isinstance(d, str) else d for d in dates],
                          ents=[e for e in ents if e], src=[t["txn_id"] for t in src][:60])); return facts[-1]["id"]
    ob = datetime.strptime(c["onboarded"], "%Y-%m-%d")
    what = {"Individual": c["occupation"], "Sole trader": c["occupation"], "Business": c["occupation"]}[c["type"]]
    F("Subject", f"{c['name']} (customer {cid}) is {'an' if c['type']=='Individual' else 'a'} {c['type'].lower()} customer, recorded {'business activity' if c['type']=='Business' else 'occupation'}: {what}. Customer since {dstr(ob)}.", dates=[ob], ents=[c["name"], cid, what])
    F("Subject", f"Declared expected monthly turnover is {money(exp)}. KYC risk rating: {c['kyc_risk']}. Home branch: {c['home_branch']}.", nums=[exp], ents=[c["home_branch"], c["kyc_risk"]])
    note = KYC_NOTE.get(c["label"], "No source-of-funds or source-of-wealth documentation is on file for the review period.")
    F("Subject", "KYC file note: " + note)
    F("Subject", f"Prior SARs filed on this subject: {c['prior_sars']}.", nums=[int(c["prior_sars"])])
    nd = (d2.date() - d1.date()).days + 1
    F("Period", f"Review period runs from {dstr(d1)} to {dstr(d2)} ({nd} days).", nums=[nd], dates=[d1, d2])
    crs = [t for t in P if t["direction"] == "credit"]; dbs = [t for t in P if t["direction"] == "debit"]
    F("Period", f"In the review period the account received {len(crs)} credits totalling {money(sum(t['amount'] for t in crs))} and made {len(dbs)} debits totalling {money(sum(t['amount'] for t in dbs))}.",
      nums=[len(crs), sum(t["amount"] for t in crs), len(dbs), sum(t["amount"] for t in dbs)])
    tot_f = sum(t["amount"] for t in flagged.values())
    F("Period", f"Transactions flagged by monitoring: {len(flagged)} transactions with a combined value of {money(tot_f)}.", nums=[len(flagged), tot_f], src=flagged.values())
    for a in al:
        X = a["txns"]; a1, a2 = X[0]["dt"], X[-1]["dt"]; tot = sum(t["amount"] for t in X); g = f"{a['rule']} {a['name']}"
        if a["rule"] == "R1":
            F(g, f"Between {dstr(a1)} and {dstr(a2)}, {len(X)} cash deposits totalling {money(tot)} were made, ranging from {money(min(t['amount'] for t in X))} to {money(max(t['amount'] for t in X))}.",
              nums=[len(X), tot, min(t["amount"] for t in X), max(t["amount"] for t in X)], dates=[a1, a2], src=X)
            near = sum(1 for t in X if t["amount"] >= TH - 1000)
            F(g, f"All {len(X)} deposits were below {money(TH)}, the bank's threshold for enhanced checks on cash, and {near} of them were within £1,000.00 of it.", nums=[len(X), TH, near, 1000], src=X)
            brs = sorted({t["branch"] for t in X})
            F(g, f"The deposits were made at {len(brs)} branch{'es' if len(brs)!=1 else ''}: {', '.join(brs)}.", nums=[len(brs)], ents=brs, src=X)
            cashexp = tot / max(1, ((a2 - a1).days + 1)) * 30
            F(g, f"At that rate, cash deposits run at {money(cashexp)} per 30 days against declared expected monthly turnover of {money(exp)}.", nums=[cashexp, 30, exp], src=X)
        if a["rule"] == "R2":
            O = a["outs"]; ot = sum(t["amount"] for t in O); snd = {t["counterparty"] for t in X}
            F(g, f"Between {dstr(a1)} and {dstr(a2)}, {len(X)} inbound transfers totalling {money(tot)} were received from {len(snd)} distinct senders.", nums=[len(X), tot, len(snd)], dates=[a1, a2], src=X)
            tr = [t for t in O if t["channel"] != "cash"]; ca = [t for t in O if t["channel"] == "cash"]; bens = Counter()
            for t in tr: bens[(t["counterparty"], t["cp_country"])] += t["amount"]
            pct = round(100 * ot / tot)
            F(g, f"Over the same days {money(ot)} left the account, equal to {pct}% of the inbound total: {money(sum(t['amount'] for t in tr))} by transfer to {len(bens)} beneficiar{'ies' if len(bens)!=1 else 'y'} and {money(sum(t['amount'] for t in ca))} in {len(ca)} cash withdrawals.",
              nums=[ot, pct, sum(t["amount"] for t in tr), len(bens), sum(t["amount"] for t in ca), len(ca)], src=O)
            holds = []
            for t in X:
                nxt = [u["dt"] for u in O if u["dt"] > t["dt"]]
                if nxt: holds.append((min(nxt) - t["dt"]).total_seconds() / 3600)
            if holds:
                h = round(statistics.median(holds), 1)
                F(g, f"The median time between an inbound credit and the next outbound debit was {h} hours.", nums=[h], src=X)
            top = bens.most_common(3)
            if top: F(g, "Largest beneficiaries of the outbound transfers: " + "; ".join(f"{n} ({money(v)})" for (n, _), v in top) + ".", nums=[v for _, v in top], ents=[n for (n, _), _ in top], src=tr)
            age = (a1.date() - ob.date()).days
            if age < 120: F(g, f"The account had been open for {age} days when the first of these credits arrived.", nums=[age], dates=[ob, a1])
        if a["rule"] == "R3":
            bens = Counter(); ctry = sorted({HR[t["cp_country"]] for t in X})
            for t in X: bens[(t["counterparty"], HR[t["cp_country"]])] += t["amount"]
            F(g, f"Between {dstr(a1)} and {dstr(a2)}, {len(X)} outbound international payments totalling {money(tot)} were sent to {len(bens)} beneficiar{'ies' if len(bens)!=1 else 'y'} in {', '.join(ctry)}.",
              nums=[len(X), tot, len(bens)], dates=[a1, a2], ents=ctry, src=X)
            F(g, "Beneficiaries of those payments: " + "; ".join(f"{n}, {k} ({money(v)})" for (n, k), v in bens.most_common(5)) + ".", nums=[v for _, v in bens.most_common(5)],
              ents=[n for (n, _), _ in bens.most_common(5)] + [k for (_, k), _ in bens.most_common(5)], src=X)
            rnd = sum(1 for t in X if t["amount"] % 1000 == 0)
            if rnd: F(g, f"{rnd} of the {len(X)} payments were for round amounts in multiples of £1,000.00.", nums=[rnd, len(X), 1000], src=X)
            F(g, "These destinations are on the bank's internal list of higher-risk jurisdictions (illustrative configuration).", ents=ctry)
        if a["rule"] == "R4":
            mult = round(tot / exp, 1); srcs = Counter()
            for t in X: srcs[t["counterparty"]] += t["amount"]
            F(g, f"The highest 30-day credit total was {money(tot)}, between {dstr(a1)} and {dstr(a2)}, which is {mult} times the declared expected monthly turnover of {money(exp)}.", nums=[30, tot, mult, exp], dates=[a1, a2], src=X)
            top = srcs.most_common(3)
            F(g, "Largest sources of those credits: " + "; ".join(f"{n} ({money(v)})" for n, v in top) + ".", nums=[v for _, v in top], ents=[n for n, _ in top if n != "Cash deposit"], src=X)
        if a["rule"] == "R5":
            g0, g1 = a["gap"]; gd = (g1 - g0).days
            F(g, f"The account showed no transactions for {gd} days up to {dstr(g1)}, then received {len(X)} credits totalling {money(tot)} within 7 days.", nums=[gd, len(X), tot, 7], dates=[g1], src=X)
            F(g, "Senders of those credits: " + "; ".join(sorted({t['counterparty'] for t in X})) + ".", ents=sorted({t["counterparty"] for t in X}), src=X)
    big = sorted([t for t in dbs if t["channel"] in ("international", "transfer", "cash")], key=lambda t: -t["amount"])[:3]
    if big:
        F("Outflows", "Largest outgoing payments in the review period: " + "; ".join(
            f"{money(t['amount'])} by {CHANNEL[t['channel']]} to {t['counterparty']}{' in ' + COUNTRY.get(t['cp_country'], t['cp_country']) if t['cp_country'] != 'GB' else ''} on {dstr(t['dt'])}" for t in big) + ".",
          nums=[t["amount"] for t in big], dates=[t["dt"] for t in big], ents=[t["counterparty"] for t in big] + [HR[t["cp_country"]] for t in big if t["cp_country"] in HR], src=big)
    # deterministic baseline draft: one sentence per fact group, each carrying its citations
    fid = {f["text"]: f["id"] for f in facts}; G = defaultdict(list)
    for f in facts: G[f["group"]].append(f)
    low = lambda s: s[0].lower() + s[1:]
    S = [f"{BANK} is reporting activity on the account of {c['name']} (customer {cid}) between {dstr(d1)} and {dstr(d2)}, covering {len(flagged)} flagged transactions with a combined value of {money(tot_f)} [F1][F5][F7]."]
    for f in facts[7:]:
        S.append(f["text"][:-1] + f" [{f['id']}].")
    S.append(f"Declared expected monthly turnover is {money(exp)} and the KYC risk rating is {c['kyc_risk']} [F2].")
    S.append(facts[2]["text"][:-1].replace("KYC file note: ", "The KYC file records the following: ") + " [F3].")
    S.append(f"Prior SARs filed on this subject: {c['prior_sars']} [F4].")
    S.append("Supporting records are retained and available to law enforcement on request.")
    ids = set(flagged); extra = sorted([t for t in P if t["txn_id"] not in ids], key=lambda t: -t["amount"])[:max(0, 140 - len(ids))]
    for a in al:
        for t in a.get("outs", []): ids.add(t["txn_id"])
    show = sorted([t for t in P if t["txn_id"] in ids] + [t for t in extra if t["txn_id"] not in ids], key=lambda t: t["dt"])
    daily = [[0, 0] for _ in range(120)]
    for t in T:
        i = (t["dt"].date() - START.date()).days; daily[i][0 if t["direction"] == "credit" else 1] += t["amount"]
    cases.append(dict(case_id=f"CASE-{len(cases)+1:03d}", customer=dict(id=cid, name=c["name"], type=c["type"], occupation=c["occupation"], expected=exp, onboarded=c["onboarded"], risk=c["kyc_risk"], branch=c["home_branch"]),
                      label=c["label"], alerts=[dict(rule=a["rule"], name=a["name"], n=len(a["txns"]), value=round(sum(t["amount"] for t in a["txns"]), 2)) for a in al],
                      period=[iso(d1), iso(d2)], flagged_value=round(tot_f, 2), facts=facts, draft=" ".join(S),
                      txns=[dict(id=t["txn_id"], ts=t["ts"], dir=t["direction"], ch=t["channel"], amt=t["amount"], cp=t["counterparty"], cc=t["cp_country"], br=t["branch"], memo=t["memo"], flag=t["txn_id"] in flagged) for t in show],
                      daily=[[round(a), round(b)] for a, b in daily], period_txn_count=len(P)))
SUS = lambda l: not (l.startswith("BENIGN") or l == "NORMAL")
cases.sort(key=lambda k: -k["flagged_value"])
for i, k in enumerate(cases): k["case_id"] = f"CASE-{i+1:03d}"
alerted = {k["customer"]["id"] for k in cases}
tp = sum(1 for k in cases if SUS(k["label"])); fp = len(cases) - tp
sus_total = sum(1 for c in cust.values() if SUS(c["label"])); missed = [c["label"] for c in cust.values() if SUS(c["label"]) and c["customer_id"] not in alerted]
stats = dict(customers=len(cust), transactions=sum(len(v) for v in by.values()), period=[cfg["start"], cfg["end"]], alerts=sum(alert_counts.values()), alerts_by_rule=dict(alert_counts),
             cases=len(cases), cases_true=tp, cases_false=fp, labelled_suspicious=sus_total, missed=missed,
             facts=sum(len(k["facts"]) for k in cases), fp_labels=dict(Counter(k["label"] for k in cases if not SUS(k["label"]))))
json.dump(dict(bank=BANK, stats=stats, cases=cases), open("out/cases.json", "w"))
print(json.dumps(stats, indent=1)); k = cases[0]; print(k["case_id"], k["label"], len(json.dumps(cases)) // 1024, "KB"); print(k["draft"])
for f in k["facts"]: print(f["id"], f["group"], "|", f["text"])
