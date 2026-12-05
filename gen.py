import random, json, csv, statistics
from datetime import datetime, timedelta
from collections import defaultdict
R = random.Random(20261115)
START = datetime(2026, 6, 1); DAYS = 120
END = START + timedelta(days=DAYS)
THRESH = 10000.0
HIGH_RISK = {"AE": "United Arab Emirates", "HK": "Hong Kong", "TR": "Turkey", "CY": "Cyprus", "PA": "Panama"}
BRANCHES = ["Alder Street", "Quarry Road", "Fenwick Plaza", "Harbour Gate", "Millbrook", "Station Square", "Northfield", "Castle Row"]
FIRST = "Amara Ben Chloe Dario Elena Farid Grace Hugo Imani Jonas Keira Liam Mei Nikolai Olu Priya Quentin Rosa Sanjay Tessa Umar Vera Wendell Xin Yusuf Zara Adaeze Bruno Carmen Dmitri Esther Felipe Gita Hamza Ingrid Javier Kofi Leila Marek Nadia Oscar Petra Rafael Sofia Tomas Ulla Viktor Wanjiru Yara Zeno".split()
LAST = "Abara Bianchi Castellan Dvorak Ekwueme Farrow Galvez Hartmann Iyer Jankowski Kowalczyk Lindqvist Moreau Nakamura Okafor Petrov Quigley Ramires Santoro Thackeray Udoka Valente Whitcombe Xiang Yilmaz Zubiri Ashdown Berglund Calloway Desrosiers Eastham Fontaine Grimaldi Holloway Ivanova Juarez Kessler Lamont Mbeki Novak Ostrowski Pellegrino Rasmussen Sorensen Tanaka Underhill Vasquez Winterbourne".split()
CO_A = "Aldgate Birchwood Corvid Dunmore Eastlake Foxhollow Greyfriars Hallam Ironbridge Juniper Kestrel Larkspur Marlowe Netherby Oakhaven Pinecrest Quillon Ravenscar Silverton Thornbury Umber Vantage Westmere Yarrow".split()
CO_B = ["Trading", "Logistics", "Holdings", "Supplies", "Partners", "Services", "Imports", "Group", "Commodities", "Ventures"]
used = set()
def pname():
    while True:
        n = f"{R.choice(FIRST)} {R.choice('ABCDEFGHJKLMNPRSTW')}. {R.choice(LAST)}".replace(". ", " ")
        if n not in used: used.add(n); return n
def anyname():
    return f"{R.choice(FIRST)} {R.choice(LAST)}"
def cname(suffix=None):
    for i in range(10000):
        n = f"{R.choice(CO_A)} {R.choice(CO_A) + ' ' if i > 20 else ''}{suffix or R.choice(CO_B)} Ltd"
        if n not in used: used.add(n); return n

customers, txns = [], []
tid = [0]
def tx(c, ts, direction, channel, amount, cp, country="GB", branch="", memo=""):
    if not (START <= ts < END): return
    tid[0] += 1
    txns.append(dict(txn_id=f"T{tid[0]:06d}", ts=ts.strftime("%Y-%m-%d %H:%M"), customer_id=c["customer_id"], direction=direction,
                     channel=channel, amount=round(amount, 2), counterparty=cp, cp_country=country, branch=branch, memo=memo))
def rts(day, h0=8, h1=18):
    return START + timedelta(days=day, hours=R.randint(h0, h1), minutes=R.randint(0, 59))

def add_customer(ctype, occupation, expected, label="NORMAL", name=None, onboard_days_ago=None, risk="Low"):
    cid = f"C{len(customers)+1:04d}"
    ob = START - timedelta(days=onboard_days_ago if onboard_days_ago is not None else R.randint(120, 2500))
    c = dict(customer_id=cid, name=name or (pname() if ctype == "Individual" else cname()), type=ctype, occupation=occupation,
             expected_monthly_turnover=expected, onboarded=ob.strftime("%Y-%m-%d"), kyc_risk=risk, home_branch=R.choice(BRANCHES),
             label=label, prior_sars=0)
    customers.append(c); return c

def normal_individual(c, salary, from_day=0):
    employer = cname("Services"); landlord = cname("Holdings")
    for m in range(5):
        d = m * 30 + R.randint(24, 27)
        if d >= from_day:
            tx(c, rts(d, 6, 9), "credit", "transfer", salary * R.uniform(0.98, 1.02), employer, memo="Payroll")
            tx(c, rts(d + 2), "debit", "transfer", salary * 0.32, landlord, memo="Rent")
    for d in range(from_day, DAYS):
        for _ in range(R.choice([0, 0, 1, 1, 2])):
            tx(c, rts(d, 8, 22), "debit", "card", R.uniform(5, 140), R.choice(["Grocer", "Fuel", "Cafe", "Pharmacy", "Online retail", "Transit"]), memo="Card purchase")
        if R.random() < 0.05: tx(c, rts(d), "debit", "cash", R.choice([40, 60, 100, 200]), "ATM", branch=c["home_branch"], memo="ATM withdrawal")
        if R.random() < 0.04: tx(c, rts(d), R.choice(["credit", "debit"]), "transfer", R.uniform(20, 400), anyname(), memo="P2P")
        if R.random() < 0.006: tx(c, rts(d), "credit", "cash", R.uniform(100, 1500), "Cash deposit", branch=c["home_branch"], memo="Cash deposit")

def normal_business(c, turnover, cash_share=0.1, cash_lo=None, cash_hi=None):
    acquirer = "Card settlement"; suppliers = [cname("Supplies") for _ in range(3)]
    for d in range(DAYS):
        wd = (START + timedelta(days=d)).weekday()
        if wd < 6:
            tx(c, rts(d, 5, 7), "credit", "transfer", turnover * (1 - cash_share) / 26 * R.uniform(0.7, 1.3), acquirer, memo="Card settlement")
        if cash_share > 0 and wd in (0, 2, 4):
            amt = R.uniform(cash_lo, cash_hi) if cash_lo else turnover * cash_share / 13 * R.uniform(0.7, 1.3)
            tx(c, rts(d, 9, 15), "credit", "cash", amt, "Cash deposit", branch=c["home_branch"], memo="Takings")
        if R.random() < 0.3: tx(c, rts(d), "debit", "transfer", turnover / 30 * R.uniform(0.5, 2.2), R.choice(suppliers), memo="Supplier invoice")
        if d % 14 == 10: tx(c, rts(d), "debit", "transfer", turnover * 0.14, "Payroll run", memo="Payroll")

# --- population
for _ in range(430):
    s = R.choice([2800, 3400, 4100, 5200, 6500, 8200])
    c = add_customer("Individual", R.choice(["Nurse", "Teacher", "Electrician", "Software tester", "Retail supervisor", "Accountant", "Driver", "Chef", "Civil engineer"]), round(s * 1.2, -2))
    normal_individual(c, s)
for _ in range(110):
    t = R.choice([25000, 40000, 60000, 90000])
    c = add_customer("Business", R.choice(["Consulting", "Dental practice", "Print shop", "Garage", "Bakery", "Software agency", "Florist"]), t)
    normal_business(c, t, cash_share=R.choice([0, 0.05, 0.1, 0.2]))

truth = {}
# Benign lookalikes: cash-intensive businesses whose deposits sit under the threshold but match declared turnover
for _ in range(6):
    t = R.choice([110000, 130000, 150000])
    c = add_customer("Business", R.choice(["Restaurant", "Convenience store", "Car wash"]), t, label="BENIGN_CASH")
    normal_business(c, t, cash_share=0.75, cash_lo=7200, cash_hi=9800)
# Benign: property sale
for _ in range(4):
    c = add_customer("Individual", "Retired", 4000, label="BENIGN_PROPERTY"); normal_individual(c, 3300)
    d = R.randint(30, 90); amt = R.uniform(250000, 450000); firm = cname("Title")
    tx(c, rts(d), "credit", "transfer", amt, firm, memo="Sale proceeds")
    tx(c, rts(d + R.randint(3, 9)), "debit", "transfer", amt * 0.93, firm, memo="Purchase completion")
# Benign: club treasurer collecting trip money
for _ in range(3):
    c = add_customer("Individual", "Teacher", 5000, label="BENIGN_COLLECTION"); normal_individual(c, 4100)
    d = R.randint(20, 90); tot = 0
    for i in range(R.randint(16, 24)):
        a = R.choice([450, 600, 750]); tot += a
        tx(c, rts(d + R.randint(0, 5)), "credit", "transfer", a, pname(), memo="Trip payment")
    tx(c, rts(d + 6), "debit", "transfer", tot * 0.97, cname("Travel"), memo="Group booking")

def inj_struct(evasive=False):
    c = add_customer(R.choice(["Individual", "Sole trader"]), R.choice(["Market trader", "Delivery driver", "Handyman", "Hairdresser"]), R.choice([4000, 5500, 7000]),
                     label="STRUCTURING_EVASIVE" if evasive else "STRUCTURING", risk="Medium")
    normal_individual(c, c["expected_monthly_turnover"] / 1.2)
    d0 = R.randint(15, 85); n = R.randint(6, 12); br = R.sample(BRANCHES, R.randint(2, 4)); tot = 0
    for i in range(n):
        a = R.uniform(6800, 7900) if evasive else R.uniform(8600, 9950); a = round(a / 10) * 10; tot += a
        tx(c, rts(d0 + int(i * R.uniform(1.0, 1.9)), 9, 16), "credit", "cash", a, "Cash deposit", branch=R.choice(br), memo="Cash deposit")
    ben = pname(); k = R.choice([1, 2])
    for j in range(k):
        tx(c, rts(d0 + 20 + j), "debit", "international", round(tot * 0.92 / k, -2), ben, country=R.choice(list(HIGH_RISK) + ["US", "US"]), memo="Family support")
def inj_mule(evasive=False):
    c = add_customer("Individual", R.choice(["Student", "Warehouse operative", "Unemployed"]), R.choice([1200, 1800, 2400]),
                     label="MULE_EVASIVE" if evasive else "MULE", onboard_days_ago=R.randint(10, 55), risk="Low")
    normal_individual(c, c["expected_monthly_turnover"] / 1.2)
    d0 = R.randint(20, 95); n = 4 if evasive else R.randint(12, 26); tot = 0; last = None
    bens = [pname() for _ in range(R.randint(1, 3))]
    for i in range(n):
        day = d0 + R.randint(0, 6); t = rts(day, 7, 20); a = R.uniform(1500, 2400) if evasive else R.uniform(300, 2500); tot += a
        tx(c, t, "credit", "transfer", a, pname(), memo=R.choice(["Invoice", "Gift", "Refund", "Payment", ""]))
        out = a * R.uniform(0.9, 0.98)
        if R.random() < 0.3: tx(c, t + timedelta(hours=R.uniform(1, 20)), "debit", "cash", round(out, -1), "ATM", branch=R.choice(BRANCHES), memo="Cash withdrawal")
        else: tx(c, t + timedelta(hours=R.uniform(0.5, 30)), "debit", "transfer", out, R.choice(bens), memo="Transfer")
def inj_layer():
    c = add_customer("Business", R.choice(["Import/export", "General trading", "Consulting"]), R.choice([30000, 45000, 60000]), label="LAYERING", onboard_days_ago=R.randint(60, 400), risk="Medium")
    normal_business(c, c["expected_monthly_turnover"], cash_share=0)
    srcs = [cname() for _ in range(R.randint(2, 3))]; bens = [(cname(), R.choice(list(HIGH_RISK))) for _ in range(R.randint(3, 5))]
    d0 = R.randint(20, 80)
    for i in range(R.randint(4, 8)):
        d = d0 + i * R.randint(2, 5); a = round(R.uniform(40000, 150000), -2)
        tx(c, rts(d, 9, 12), "credit", "transfer", a, R.choice(srcs), memo="Invoice settlement")
        left = a * 0.96
        for k in range(R.randint(1, 2)):
            b = R.choice(bens); part = round(left / (2 - k) if k == 0 and R.random() < 0.5 else left, -3)
            if part <= 0: break
            tx(c, rts(d + R.randint(1, 3), 9, 16), "debit", "international", part, b[0], country=b[1], memo="Goods payment"); left -= part
def inj_dormant():
    c = add_customer("Individual", R.choice(["Retired", "Self-employed"]), 2500, label="DORMANT_REACTIVATION", onboard_days_ago=R.randint(900, 3000))
    d0 = R.randint(72, 100); tot = 0
    for i in range(R.randint(2, 4)):
        a = round(R.uniform(15000, 60000), -2); tot += a
        tx(c, rts(d0 + i), "credit", "transfer", a, cname(), memo="Loan")
    tx(c, rts(d0 + 5), "debit", "international", round(tot * 0.95, -2), pname(), country=R.choice(list(HIGH_RISK)), memo="Investment")
for _ in range(8): inj_struct()
for _ in range(2): inj_struct(True)
for _ in range(8): inj_mule()
for _ in range(2): inj_mule(True)
for _ in range(6): inj_layer()
for _ in range(4): inj_dormant()
for c in R.sample([c for c in customers if c["label"] in ("MULE", "LAYERING", "STRUCTURING")], 4): c["prior_sars"] = 1

txns.sort(key=lambda t: (t["ts"], t["txn_id"]))
with open("data/customers.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(customers[0].keys())); w.writeheader(); w.writerows(customers)
with open("data/transactions.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(txns[0].keys())); w.writeheader(); w.writerows(txns)
json.dump(dict(high_risk=HIGH_RISK, threshold=THRESH, start=START.strftime("%Y-%m-%d"), end=(END - timedelta(days=1)).strftime("%Y-%m-%d")), open("data/config.json", "w"))
from collections import Counter
print(len(customers), "customers", len(txns), "transactions", Counter(c["label"] for c in customers))
