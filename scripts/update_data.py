import datetime
import html
import json
import os
import requests

API_KEY = os.environ["RESTCOUNTRIES_API_KEY"].strip()
HEADERS = {"Authorization": f"Bearer {API_KEY}"}

TARGET_CODES = [
    "JP", "TH", "US", "GB", "SG", "AE", "FR", "DE", "VN", "ID",
    "MY", "LK", "NP", "MV", "AU", "NZ", "CA", "CH", "IT", "ES",
    "NL", "TR", "EG", "QA", "OM", "SA", "KR", "HK", "PH", "KH",
]

BASE_URL = "https://travel-currency-guide.ai-sankalpr.workers.dev"
GUIDES_DIR = "guides"
INR_AMOUNTS = [100, 500, 1000, 10000, 50000]


def format_capitals(country):
    caps = country.get("capitals") or []
    names = []
    for c in caps:
        if isinstance(c, dict):
            val = c.get("name") or c.get("common")
            if val:
                names.append(str(val))
        elif c:
            names.append(str(c))
    return ", ".join(names) if names else "—"


def format_languages(country):
    langs = country.get("languages") or []
    names = []
    if isinstance(langs, list):
        for lang in langs:
            if isinstance(lang, dict):
                val = lang.get("name") or lang.get("common") or lang.get("code")
                if val:
                    names.append(str(val))
            elif lang:
                names.append(str(lang))
    elif isinstance(langs, dict):
        names = [str(v) for v in langs.values() if v]
    return ", ".join(names[:4]) if names else "—"


def format_list_field(val, limit=3):
    if isinstance(val, list):
        cleaned = [str(x) for x in val if x]
        return ", ".join(cleaned[:limit]) if cleaned else "—"
    if isinstance(val, str) and val.strip():
        return val.strip()
    return "—"


# 1. Fetch live exchange rates relative to INR
fx_resp = requests.get("https://open.er-api.com/v6/latest/INR", timeout=20)
fx_resp.raise_for_status()
inr_rates = fx_resp.json()["rates"]

items = []
today = datetime.date.today().isoformat()

# 2. Fetch country facts from REST Countries v5
for code in TARGET_CODES:
    url = f"https://api.restcountries.com/countries/v5/codes.alpha_2/{code}"
    resp = requests.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    payload = resp.json()

    country = payload["data"]["objects"][0]
    name = country["names"]["common"]
    currency_obj = (country.get("currencies") or [{}])[0]
    currency_code = currency_obj.get("code", "")
    currency_name = currency_obj.get("name") or currency_code
    flag = (country.get("flag") or {}).get("emoji", "")

    rate_from_inr = inr_rates.get(currency_code, 0)
    inr_per_one = round(1 / rate_from_inr, 2) if rate_from_inr else None
    per_1000_inr = round(1000 * rate_from_inr, 2) if rate_from_inr else None

    capital = format_capitals(country)
    languages = format_languages(country)
    region = country.get("region") or "—"
    subregion = country.get("subregion") or ""
    region_label = f"{region} ({subregion})" if subregion else region
    calling_code = format_list_field(country.get("calling_codes"))
    timezones = format_list_field(country.get("timezones"), limit=3)

    items.append({
        "code": code,
        "name": name,
        "slug": f"india-to-{name.lower().replace(' ', '-')}-currency-guide",
        "title": f"India to {name}: Live Currency & Travel Guide ({today})",
        "currency": currency_code,
        "currencyName": currency_name,
        "rateFromInr": rate_from_inr,
        "inrPerOneUnit": inr_per_one,
        "per1000Inr": per_1000_inr,
        "capital": capital,
        "languages": languages,
        "region": region_label,
        "callingCode": calling_code,
        "timezones": timezones,
        "updatedAt": today,
        "flag": flag,
    })

# 3. Save JSON data
os.makedirs("src/data", exist_ok=True)
with open("src/data/items.json", "w", encoding="utf-8") as f:
    json.dump(items, f, indent=2)

# 4. Generate static HTML pages per country
os.makedirs(GUIDES_DIR, exist_ok=True)
slugs = [item["slug"] for item in items]

for i, item in enumerate(items):
    slug = item["slug"]
    name = item["name"]
    currency = item["currency"]
    currency_name = item["currencyName"]
    rate = item["inrPerOneUnit"]
    rate_from_inr = item["rateFromInr"]
    per_1000 = item["per1000Inr"]
    related_items = [x for j, x in enumerate(items) if j != i][:4]

    # Conversion table rows
    conv_rows = []
    for amt in INR_AMOUNTS:
        converted = f"{round(amt * rate_from_inr, 2):,.2f} {currency}" if rate_from_inr else "—"
        conv_rows.append(
            f"        <tr><td>₹{amt:,} INR</td><td>{converted}</td></tr>"
        )
    conv_rows_html = "\n".join(conv_rows)

    related_html = "\n".join(
        f'      <li><a href="{BASE_URL}/{GUIDES_DIR}/{r["slug"]}/">{r["flag"]} India to {html.escape(r["name"])} ({r["currency"]})</a></li>'
        for r in related_items
    )

    canonical_url = f"{BASE_URL}/{GUIDES_DIR}/{slug}/"
    faq_10k = (
        f"10,000 INR is approximately {round(10000 * rate_from_inr, 2):,.2f} {currency} as of {today}."
        if rate_from_inr
        else f"Check live bank rates for {currency} conversion."
    )
    faq_schema = json.dumps({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": f"What currency is used in {name}?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": f"{name} uses the {currency_name} ({currency}).",
                },
            },
            {
                "@type": "Question",
                "name": f"How much is 1 {currency} in INR today?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": f"As of {today}, 1 {currency} equals approximately {rate} INR."
                    if rate is not None
                    else "Exchange rate data is currently unavailable.",
                },
            },
            {
                "@type": "Question",
                "name": f"What is 10,000 INR in {currency}?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": faq_10k,
                },
            },
        ],
    })

    page_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(item["title"])}</title>
  <meta name="description" content="1 {currency} = {rate} INR on {today}. Quick INR to {currency} conversion table, capital, languages, and calling code for travelers from India to {html.escape(name)}." />
  <link rel="canonical" href="{canonical_url}" />
  <script type="application/ld+json">{faq_schema}</script>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 780px; margin: 2rem auto; padding: 0 1rem; line-height: 1.6; color: #1a1a1a; }}
    a {{ color: #0b57d0; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .card {{ background: #f8f9fa; border: 1px solid #e0e0e0; border-radius: 10px; padding: 1rem 1.25rem; margin: 1.25rem 0; }}
    table {{ width: 100%; border-collapse: collapse; margin: 0.75rem 0 1.5rem; }}
    th, td {{ text-align: left; padding: 0.6rem 0.75rem; border-bottom: 1px solid #e5e7eb; }}
    th {{ background: #f3f4f6; font-weight: 600; }}
    ul.links {{ padding-left: 1.2rem; }}
    .muted {{ color: #5f6368; font-size: 0.9rem; }}
  </style>
</head>
<body>
  <p><a href="{BASE_URL}/">← All Currency Guides</a></p>
  <h1>{item["flag"]} {html.escape(item["title"])}</h1>

  <div class="card">
    <p><strong>1 {currency}</strong> = <strong>{rate if rate is not None else "—"} INR</strong></p>
    <p><strong>1,000 INR</strong> ≈ <strong>{f"{per_1000:,.2f}" if per_1000 is not None else "—"} {currency}</strong></p>
    <p class="muted">Updated: {today} · Reference mid-market rate</p>
  </div>

  <h2>INR to {currency} Conversion Table</h2>
  <table>
    <thead>
      <tr><th>Indian Rupees (INR)</th><th>{html.escape(currency_name)} ({currency})</th></tr>
    </thead>
    <tbody>
{conv_rows_html}
    </tbody>
  </table>

  <h2>Travel Quick Facts for {html.escape(name)}</h2>
  <table>
    <tbody>
      <tr><th>Capital</th><td>{html.escape(item["capital"])}</td></tr>
      <tr><th>Region</th><td>{html.escape(item["region"])}</td></tr>
      <tr><th>Currency</th><td>{html.escape(currency_name)} ({currency})</td></tr>
      <tr><th>Languages</th><td>{html.escape(item["languages"])}</td></tr>
      <tr><th>Calling Code</th><td>{html.escape(item["callingCode"])}</td></tr>
      <tr><th>Time Zones</th><td>{html.escape(item["timezones"])}</td></tr>
    </tbody>
  </table>

  <h2>Frequently Asked Questions</h2>
  <p><strong>What currency is used in {html.escape(name)}?</strong><br />{html.escape(name)} uses the {html.escape(currency_name)} ({currency}).</p>
  <p><strong>How much is 10,000 INR in {currency} today?</strong><br />{html.escape(faq_10k)}</p>

  <h2>Related Guides</h2>
  <ul class="links">
{related_html}
  </ul>
</body>
</html>
"""

    out_dir = os.path.join(GUIDES_DIR, slug)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(page_html)

# 5. Generate sitemap.xml at repo root
url_entries = [
    f"  <url><loc>{BASE_URL}/</loc><lastmod>{today}</lastmod></url>"
]
for item in items:
    loc = f"{BASE_URL}/{GUIDES_DIR}/{item['slug']}/"
    url_entries.append(
        f"  <url><loc>{loc}</loc><lastmod>{item['updatedAt']}</lastmod></url>"
    )

sitemap_xml = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "\n".join(url_entries)
    + "\n</urlset>\n"
)

with open("sitemap.xml", "w", encoding="utf-8") as f:
    f.write(sitemap_xml)

print(f"Saved {len(items)} enriched guides, static pages, and sitemap.xml.")
