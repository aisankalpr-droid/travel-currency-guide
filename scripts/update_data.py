import datetime
import json
import os
import requests

API_KEY = os.environ["RESTCOUNTRIES_API_KEY"].strip()
HEADERS = {"Authorization": f"Bearer {API_KEY}"}
TARGET_CODES = ["JP", "TH", "US", "GB", "SG", "AE", "FR", "DE"]

BASE_URL = "https://travel-currency-guide.ai-sankalpr.workers.dev"
GUIDES_DIR = "guides"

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
  currency_code = country["currencies"][0]["code"]
  flag = country.get("flag", {}).get("emoji", "")

  rate_from_inr = inr_rates.get(currency_code, 0)
  inr_per_one = round(1 / rate_from_inr, 2) if rate_from_inr else None

  items.append({
      "slug": f"india-to-{name.lower().replace(' ', '-')}-currency-guide",
      "title": f"India to {name}: Live Currency & Travel Guide ({today})",
      "currency": currency_code,
      "inrPerOneUnit": inr_per_one,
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
  rate = item["inrPerOneUnit"]
  per_1000_inr = round(1000 / rate, 2) if rate else None
  related_slugs = [s for j, s in enumerate(slugs) if j != i][:3]

  related_html = "\n".join(
      f'      <li><a href="{BASE_URL}/{GUIDES_DIR}/{s}/">{s.replace("-", " ").title()}</a></li>'
      for s in related_slugs
  )

  canonical_url = f"{BASE_URL}/{GUIDES_DIR}/{slug}/"
  schema = json.dumps({
      "@context": "https://schema.org",
      "@type": "WebPage",
      "name": item["title"],
      "url": canonical_url,
      "dateModified": item["updatedAt"],
  })

  page_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{item["title"]}</title>
  <meta name="description" content="Live conversion rate: 1 {item["currency"]} = {rate} INR. Updated {item["updatedAt"]}." />
  <link rel="canonical" href="{canonical_url}" />
  <script type="application/ld+json">{schema}</script>
</head>
<body>
  <p><a href="{BASE_URL}/">← All Currency Guides</a></p>
  <h1>{item["flag"]} {item["title"]}</h1>
  <p><strong>1 {item["currency"]}</strong> = <strong>{rate if rate is not None else "—"} INR</strong></p>
  <p><strong>1,000 INR</strong> ≈ <strong>{per_1000_inr if per_1000_inr is not None else "—"} {item["currency"]}</strong></p>
  <p>Last updated: {item["updatedAt"]}</p>
  <h2>Related Guides</h2>
  <ul>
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

print(f"Saved {len(items)} guides, static pages, and sitemap.xml.")
