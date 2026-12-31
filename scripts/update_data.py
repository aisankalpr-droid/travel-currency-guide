import datetime
import json
import os
import urllib.request

API_KEY = os.environ["RESTCOUNTRIES_API_KEY"]
TARGET_CODES = ["JP", "TH", "US", "GB", "SG", "AE", "FR", "DE"]

# 1. Fetch live exchange rates relative to INR (no key required)
with urllib.request.urlopen("https://open.er-api.com/v6/latest/INR") as resp:
  fx_data = json.loads(resp.read().decode("utf-8"))
inr_rates = fx_data["rates"]

items = []
today = datetime.date.today().isoformat()

# 2. Fetch country facts from REST Countries v5 using your Bearer token
for code in TARGET_CODES:
  url = f"https://api.restcountries.com/countries/v5/codes.alpha_2/{code}"
  req = urllib.request.Request(url, headers={"Authorization": f"Bearer {API_KEY}"})
  with urllib.request.urlopen(req) as resp:
    payload = json.loads(resp.read().decode("utf-8"))

  # Adjust key lookup if your v5 response wraps the record in "data"
  country = payload.get("data", payload)
  name = country.get("names", {}).get("common", code)
  currencies = country.get("currencies", {})
  currency_code = next(iter(currencies), "USD")
  rate_from_inr = inr_rates.get(currency_code, 0)
  inr_per_one = round(1 / rate_from_inr, 2) if rate_from_inr else 0

  items.append({
      "slug": f"india-to-{name.lower().replace(' ', '-')}-currency-guide",
      "title": f"India to {name}: Live Currency & Travel Guide ({today})",
      "currency": currency_code,
      "inrPerOneUnit": inr_per_one,
      "updatedAt": today,
      "flag": country.get("flag", {}).get("emoji", ""),
  })

os.makedirs("src/data", exist_ok=True)
with open("src/data/items.json", "w") as f:
  json.dump(items, f, indent=2)
print(f"Saved {len(items)} country guides.")
