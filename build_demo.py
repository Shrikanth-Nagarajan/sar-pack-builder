"""Builds the demo pages from template.html and the pipeline outputs.

demo/sar-pack-builder.html  page body (used for the Claude artifact version)
index.html                  full standalone page (GitHub Pages)

Run after gen.py, pipeline.py and evalv.js:  python3 build_demo.py
"""
import json, re

def js(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

t = open("template.html").read()
body = (t.replace("__VERIFIER__", open("verifier.js").read().replace('if (typeof module !== "undefined") module.exports = SARV;', ""))
         .replace("__DATA__", js(json.load(open("out/cases.json"))))
         .replace("__EVAL__", js(json.load(open("out/eval.json"))))
         .replace("__MODEL__", js(json.load(open("model_drafts.json")))))
open("demo/sar-pack-builder.html", "w").write(body)

m = re.search(r"(?s)^(.*?</style>)(.*)$", body)
head, rest = m.group(1), m.group(2)
head = head.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', "")
banner = ('<div style="background:#15212a;color:#e6eaee;font:13px/1.5 -apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;'
          'padding:8px 20px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap">'
          '<span>Prototype by Shri Nagarajan. Built in my own time on synthetic data.</span>'
          '<a href="brief.html" style="color:#fff">Read the one-page brief</a></div>\n')
page = ('<!DOCTYPE html>\n<html lang="en-GB">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="description" content="Prototype on synthetic bank data: alert to evidence sheet to cited SAR narrative, '
        'with every sentence checked against source transactions before an investigator decides.">\n'
        + head.strip() + "\n</head>\n<body>\n" + banner + rest.strip() + "\n</body>\n</html>\n")
open("index.html", "w").write(page)
print("built demo/sar-pack-builder.html and index.html")
