const SARV = (function () {
  const MONTHS = ["january","february","march","april","may","june","july","august","september","october","november","december"];
  const MRE = "(January|February|March|April|May|June|July|August|September|October|November|December)";
  const WORDS = {two:2,three:3,four:4,five:5,six:6,seven:7,eight:8,nine:9,ten:10,eleven:11,twelve:12,thirteen:13,fourteen:14,fifteen:15,sixteen:16,seventeen:17,eighteen:18,nineteen:19,twenty:20,thirty:30};
  const HEDGE = /\b(approximately|about|around|roughly|nearly|almost|over|more than|just under|close to|some)\b/i;
  const CONCLUSORY = /\b(convicted|criminal record|known (fraudster|criminal|launderer)|guilty|proven|proves|confirmed (fraud|laundering)|is laundering|terrorist|drug (dealer|trafficker)|admitted|confessed)\b/i;
  const COUNTRIES = ["United Arab Emirates","Hong Kong","Turkey","Cyprus","Panama","Russia","China","Nigeria","Switzerland","Singapore","Mexico","Colombia","Iran","Malta","Latvia","Estonia","Cayman Islands","British Virgin Islands","Seychelles","Belize","Dubai","Lebanon","Pakistan","India","Germany","France","Spain","Italy","Canada","Brazil","Venezuela","Ukraine","Kazakhstan","Thailand","Vietnam","Philippines","Malaysia","Indonesia","Kenya","Ghana","South Africa","Luxembourg","Liechtenstein","Monaco","Bahamas","Bermuda","Mauritius"];
  const ALLOW = /^(Suspicious Activity|Activity Report|Bank Secrecy|Secrecy Act|Financial Crimes|Crimes Enforcement|Enforcement Network|National Crime|Crime Agency|United States|United Kingdom|Financial Intelligence|Intelligence Unit|Proceeds Of|Know Your|Your Customer|Money Laundering|Larchmere Bank|Prior Sars|Card Settlement|Cash Deposit|Payroll Run|Home Branch|Review Period|Source Of)/i;
  const pad = n => String(n).padStart(2, "0");
  function split(text) {
    const parts = text.replace(/\s+/g, " ").trim().split(/(?<=[.!?])\s+(?=[A-Z0-9\[“"(])/);
    const out = [];
    for (let p of parts) {
      const lead = p.match(/^((?:\[F\d+(?:\s*,\s*F\d+)*\]\s*)+)/);
      if (lead && out.length && lead[1].trim().length === p.trim().length) { out[out.length - 1] += " " + p; continue; }
      if (lead && out.length && !/\[F\d+/.test(out[out.length - 1])) { out[out.length - 1] += " " + lead[1].trim(); p = p.slice(lead[1].length); }
      if (p.trim()) out.push(p.trim());
    }
    return out;
  }
  function verify(text, facts, subject) {
    const byId = {}; facts.forEach(f => byId[f.id] = f);
    const allEnts = []; facts.forEach(f => f.ents.forEach(e => { if (e.length >= 4 && !allEnts.includes(e)) allEnts.push(e); }));
    allEnts.sort((a, b) => b.length - a.length);
    const free = [subject.name, subject.id].map(s => s.toLowerCase());
    const used = new Set(); const res = [];
    for (const raw of split(text)) {
      const issues = []; const cites = [];
      raw.replace(/\[(F\d+(?:\s*,\s*F\d+)*)\]/g, (_, g) => { g.split(/\s*,\s*/).forEach(c => cites.push(c)); return ""; });
      let s = raw.replace(/\[(F\d+(?:\s*,\s*F\d+)*)\]/g, " ");
      const cited = cites.map(c => byId[c]).filter(Boolean);
      cites.filter(c => !byId[c]).forEach(c => issues.push({ sev: "error", msg: `${c} is not a fact in this case` }));
      cited.forEach(f => used.add(f.id));
      const cNums = [].concat(...cited.map(f => f.nums)), cDates = [].concat(...cited.map(f => f.dates)), cEnts = [].concat(...cited.map(f => f.ents)).map(e => e.toLowerCase());
      const where = (test) => facts.filter(f => test(f)).map(f => f.id);
      let checkable = 0;
      // dates
      const dates = [];
      s = s.replace(new RegExp("\\b(\\d{1,2})(?:st|nd|rd|th)? " + MRE + ",? (\\d{4})\\b", "gi"), (m, d, mo, y) => { dates.push([`${y}-${pad(MONTHS.indexOf(mo.toLowerCase()) + 1)}-${pad(d)}`, m]); return " "; });
      s = s.replace(new RegExp("\\b" + MRE + " (\\d{1,2})(?:st|nd|rd|th)?,? (\\d{4})\\b", "gi"), (m, mo, d, y) => { dates.push([`${y}-${pad(MONTHS.indexOf(mo.toLowerCase()) + 1)}-${pad(d)}`, m]); return " "; });
      s = s.replace(/\b(\d{4})-(\d{2})-(\d{2})\b/g, (m) => { dates.push([m, m]); return " "; });
      const partial = [];
      s = s.replace(new RegExp("\\b(\\d{1,2})(?:st|nd|rd|th)? " + MRE + "\\b", "gi"), (m, d, mo) => { partial.push([`-${pad(MONTHS.indexOf(mo.toLowerCase()) + 1)}-${pad(d)}`, m]); return " "; });
      s = s.replace(new RegExp("\\b" + MRE + " (\\d{1,2})(?:st|nd|rd|th)?\\b(?!,? ?\\d{3})", "gi"), (m, mo, d) => { partial.push([`-${pad(MONTHS.indexOf(mo.toLowerCase()) + 1)}-${pad(d)}`, m]); return " "; });
      s = s.replace(new RegExp("\\b" + MRE + " (\\d{4})\\b", "gi"), (m, mo, y) => { partial.push([`${y}-${pad(MONTHS.indexOf(mo.toLowerCase()) + 1)}-`, m]); return " "; });
      for (const [d, m] of dates) {
        checkable++;
        if (cDates.includes(d)) continue;
        const w = where(f => f.dates.includes(d));
        issues.push(w.length ? { sev: "warn", msg: `date ${m} is in ${w.join(", ")}, not in the cited facts` } : { sev: "error", msg: `date ${m} is not in the evidence` });
      }
      for (const [frag, m] of partial) {
        checkable++;
        const hit = d => frag.startsWith("-") ? d.endsWith(frag) : d.startsWith(frag);
        if (cDates.some(hit)) continue;
        const w = where(f => f.dates.some(hit));
        issues.push(w.length ? { sev: "warn", msg: `date ${m} is in ${w.join(", ")}, not in the cited facts` } : { sev: "error", msg: `date ${m} is not in the evidence` });
      }
      // entities
      let low = s.toLowerCase();
      for (const e of allEnts) {
        const el = e.toLowerCase(); const i = low.indexOf(el);
        if (i < 0) continue;
        low = low.split(el).join(" ".repeat(el.length)); s = s.replace(new RegExp(e.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"), m => " ".repeat(m.length));
        if (free.includes(el)) continue;
        checkable++;
        if (cEnts.includes(el)) continue;
        const w = where(f => f.ents.some(x => x.toLowerCase() === el));
        issues.push({ sev: "warn", msg: `"${e}" is in ${w.join(", ")}, not in the cited facts` });
      }
      for (const c of COUNTRIES) if (new RegExp("\\b" + c + "\\b").test(s)) { checkable++; issues.push({ sev: "error", msg: `"${c}" is not in the evidence` }); s = s.split(c).join(" "); }
      s = s.replace(new RegExp("\\b(Mr|Mrs|Ms|Miss|Mx|Dr)\\.? " + subject.name.split(" ").pop().replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\b", "g"), " ");
      const names = s.replace(/^\s*\S+/, " ").match(/\b[A-Z][a-z]+(?:\s+(?:[A-Z][a-z]+|[A-Z]\b|Ltd|LLC|Inc|&)){1,4}/g) || [];
      for (const n of names) { if (ALLOW.test(n) || MONTHS.includes(n.split(" ")[0].toLowerCase())) continue; checkable++; issues.push({ sev: "error", msg: `"${n}" is not a name in the evidence` }); }
      // numbers
      s = s.replace(/\b[A-Z]{1,5}-?\d+\b/g, " ");
      const hedge = HEDGE.test(s); const nums = [];
      s.replace(/(?<![\w.,])(\$|USD\s?|US\$|£|GBP\s?)?(\d[\d,]*(?:\.\d+)?)\s?(k\b|m\b|bn\b|thousand\b|million\b|%)?/gi, (m, cur, n, suf) => {
        let v = parseFloat(n.replace(/,/g, "")); let approx = false; const sl = (suf || "").toLowerCase();
        if (sl === "k" || sl === "thousand") { v *= 1e3; approx = true; } if (sl === "m" || sl === "million") { v *= 1e6; approx = true; }
        if (!isNaN(v)) nums.push([v, m.trim(), approx]); return m;
      });
      s.replace(/\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty)\b/gi, (m) => { nums.push([WORDS[m.toLowerCase()], m, false]); return m; });
      const eq = (a, b) => Math.abs(a - b) < 0.006, near = (a, b) => b !== 0 && Math.abs(a - b) / Math.abs(b) <= 0.025;
      for (const [v, m, approx] of nums) {
        checkable++;
        if (cNums.some(x => eq(x, v))) continue;
        if ((approx || hedge) && cNums.some(x => near(v, x))) { issues.push({ sev: "info", msg: `${m} is a rounded figure; exact value is in the cited facts` }); continue; }
        const w = where(f => f.nums.some(x => eq(x, v)));
        issues.push(w.length ? { sev: "warn", msg: `figure ${m} is in ${w.join(", ")}, not in the cited facts` } : { sev: "error", msg: `figure ${m} is not in the evidence` });
      }
      if (CONCLUSORY.test(raw)) issues.push({ sev: "warn", msg: "conclusory wording: a SAR reports suspicion, not proof" });
      if (!cites.length) issues.push(checkable ? { sev: "warn", msg: "contains checkable details but cites no fact" } : { sev: "info", msg: "no citation: confirm this is boilerplate or analyst judgement" });
      const rank = { error: 3, warn: 2, info: 1 }; const worst = issues.reduce((a, i) => Math.max(a, rank[i.sev]), 0);
      res.push({ text: raw, cites, issues, status: ["ok", "info", "warn", "error"][worst], checkable });
    }
    const groups = {}; facts.forEach(f => { if (/^R\d/.test(f.group)) (groups[f.group] = groups[f.group] || []).push(f.id); });
    const unused = Object.keys(groups).filter(g => !groups[g].some(id => used.has(id)));
    return { sentences: res, used: [...used], unusedAlerts: unused,
      counts: { ok: res.filter(r => r.status === "ok").length, info: res.filter(r => r.status === "info").length, warn: res.filter(r => r.status === "warn").length, error: res.filter(r => r.status === "error").length } };
  }
  return { verify, split };
})();
if (typeof module !== "undefined") module.exports = SARV;
