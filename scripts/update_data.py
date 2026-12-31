import datetime
import json
import os
import requests

API_KEY = os.environ["RESTCOUNTRIES_API_KEY"].strip()
HEADERS = {"Authorization": f"Bearer {API_KEY}"}
TARGET_CODES = ["JP", "TH", "US", "GB", "SG", "AE", "FR", "DE"]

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

  # v5 returns records under data.objects[0]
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

os.makedirs("src/data", exist_ok=True)
with open("src/data/items.json", "w", encoding="utf-8") as f:
  json.dump(items, f, indent=2)

print(f"Saved {len(items)} country guides.")
