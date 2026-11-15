const V = require("./verifier.js"); const D = require("./out/cases.json");
let seed = 7; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648; const pick = a => a[Math.floor(rnd() * a.length)];
const bad = r => r.status === "warn" || r.status === "error";
// 1. unmodified drafts: any warn/error is a false flag
let sent = 0, ff = 0, ffEx = [];
for (const c of D.cases) { const r = V.verify(c.draft, c.facts, c.customer); sent += r.sentences.length; r.sentences.filter(bad).forEach(x => { ff++; if (ffEx.length < 6) ffEx.push(c.case_id + ": " + x.issues.map(i => i.msg).join(" | ") + " :: " + x.text.slice(0, 90)); }); }
// 2. reformatted drafts (same facts, different surface form)
const MN = ["January","February","March","April","May","June","July","August","September","October","November","December"];
const W = ["zero","one","two","three","four","five","six","seven","eight","nine","ten","eleven","twelve"];
let rs = 0, rff = 0, rEx = [];
for (const c of D.cases) {
  let t = c.draft.replace(/\b(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})\b/g, (m, d, mo, y) => rnd() < 0.5 ? `${mo} ${d}, ${y}` : `${y}-${String(MN.indexOf(mo) + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`);
  t = t.replace(/\$(\d[\d,]*)\.00\b/g, (m, n) => rnd() < 0.5 ? `USD ${n}` : `$${n}`);
  t = t.replace(/(?<![\d$,.-])\b([2-9]|1[0-2])\b(?=\s+(cash|inbound|outbound|credits|debits|distinct|beneficiar|branch|wires|of))/g, (m, n) => W[+n]);
  const r = V.verify(t, c.facts, c.customer); rs += r.sentences.length; r.sentences.filter(bad).forEach(x => { rff++; if (rEx.length < 6) rEx.push(c.case_id + ": " + x.issues.map(i => i.msg).join(" | ")); });
}
// 3. injected errors
const allNames = [...new Set([].concat(...D.cases.map(c => [].concat(...c.facts.map(f => f.ents.filter(e => / /.test(e) && /Ltd|[a-z] [A-Z]/.test(e)))))))];
const types = { amount: [0, 0], count: [0, 0], date: [0, 0], name_swap: [0, 0], citation_removed: [0, 0], citation_wrong: [0, 0], conclusory_claim: [0, 0], qualitative_claim: [0, 0] };
for (const c of D.cases) {
  const S = V.split(c.draft);
  for (let rep = 0; rep < 6; rep++) for (const type of Object.keys(types)) {
    const idxs = S.map((s, i) => i).filter(i => /\[F\d+\]/.test(S[i]));
    let i = pick(idxs), s = S[i], m = null, ins = false;
    if (type === "amount") { const a = s.match(/\$\d[\d,]*\.\d\d/g); if (!a) continue; const x = pick(a); const v = parseFloat(x.replace(/[$,]/g, "")); const nv = v + pick([1, 10, 100, 1000, -100, 900, 0.5]) * (rnd() < 0.5 ? 1 : 3); m = s.replace(x, "$" + nv.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })); }
    if (type === "count") { const a = [...s.matchAll(/(?<![\d$,.F])\b(\d{1,3})\b(?![\d,.]|\s(January|February|March|April|May|June|July|August|September|October|November|December))/g)]; if (!a.length) continue; const x = pick(a); const nv = +x[1] + pick([1, 2, 3]); m = s.slice(0, x.index) + nv + s.slice(x.index + x[1].length); }
    if (type === "date") { const a = [...s.matchAll(/\b(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})\b/g)]; if (!a.length) continue; const x = pick(a); const nd = (+x[1] % 27) + pick([1, 2]); m = s.replace(x[0], `${nd} ${x[2]} ${x[3]}`); }
    if (type === "name_swap") { const own = [].concat(...c.facts.map(f => f.ents)); const here = own.filter(e => / /.test(e) && s.includes(e) && e !== c.customer.name); if (!here.length) continue; const other = pick(allNames.filter(n => !own.includes(n))); m = s.replace(pick(here), other); }
    if (type === "citation_removed") { if (!/\d/.test(s.replace(/\[F\d+\]/g, ""))) continue; m = s.replace(/\s*\[F\d+\]/g, ""); }
    if (type === "citation_wrong") { if (!/\$\d/.test(s)) continue; const cur = s.match(/\[(F\d+)\]/)[1]; const o = pick(c.facts.filter(f => f.id !== cur && f.group === "Subject")).id; m = s.replace(/\[F\d+\]/g, `[${o}]`); }
    if (type === "conclusory_claim") { m = pick(["The subject is a known fraudster [F1].", "This activity is proven to be the proceeds of drug trafficking [F3].", "The customer admitted the funds were not theirs [F1]."]); ins = true; }
    if (type === "qualitative_claim") { m = pick(["The subject declined to explain the source of the funds when asked [F3].", "Branch staff reported that the customer appeared nervous [F2].", "The beneficiaries are believed to be shell companies [F1]."]); ins = true; }
    if (!m || m === s) continue;
    const T = S.slice(); if (ins) T.splice(i, 0, m); else T[i] = m;
    const r = V.verify(T.join(" "), c.facts, c.customer); const hit = r.sentences.find(x => x.text === m) || r.sentences[i];
    types[type][1]++; if (bad(hit)) types[type][0]++;
  }
}
const out = { cases: D.cases.length, sentences: sent, false_flags: ff, reformatted_sentences: rs, reformatted_false_flags: rff, injected: Object.fromEntries(Object.entries(types).map(([k, [h, n]]) => [k, { caught: h, of: n, pct: Math.round(100 * h / n) }])) };
console.log(JSON.stringify(out, null, 1)); console.log(ffEx.join("\n")); console.log(rEx.join("\n"));
require("fs").writeFileSync("out/eval.json", JSON.stringify(out));
