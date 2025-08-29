import httpx
import time
import csv
import logging
import os
from dotenv import load_dotenv
from collections import Counter

load_dotenv()

BASE_URL = "https://api.stripe.com/v1/customers"
FILENAME = "data/stripe_customers_last_days.csv"
API_STRIPE_KEY = os.getenv("API_STRIPE_KEY")

# Number of days ago (can be changed in .env)
DAYS = int(os.getenv("DAYS"))


async def fetch_all_customers(client, start_ts, end_ts):
    """Download all customers between start_ts and end_ts"""
    all_customers = []
    params = {
        "limit": 100,
        "created[gte]": start_ts,
        "created[lt]": end_ts,
    }

    while True:
        resp = await client.get(BASE_URL, params=params, auth=(API_STRIPE_KEY, ""))
        resp.raise_for_status()
        data = resp.json()
        all_customers.extend(data["data"])

        if not data.get("has_more"):
            break
        params["starting_after"] = data["data"][-1]["id"]

    return all_customers


async def get_stripe_customers(days: int = DAYS):
    """Download Stripe customers for the last N days and keep only unique by email"""

    logging.info(f"📥 Fetching Stripe customers for the last {days} days...")

    now = int(time.time())
    week_ago = now - days * 24 * 60 * 60

    customers_raw = []
    async with httpx.AsyncClient(timeout=30) as client:
        customers_raw = await fetch_all_customers(client, week_ago, now)

    # filter: only those who have email and PHONE in metadata
    customers_raw = [
        {
            "id": c["id"],
            "email": c.get("email"),
            "phone": c.get("metadata", {}).get("PHONE"),
            "created": c["created"],
        }
        for c in customers_raw
        if c.get("email") and c.get("metadata", {}).get("PHONE")
    ]

    # remove duplicates by email
    email_counts = Counter(c["email"] for c in customers_raw)
    customers = [c for c in customers_raw if email_counts[c["email"]] == 1]

    # save to CSV
    os.makedirs(os.path.dirname(FILENAME), exist_ok=True)
    with open(FILENAME, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "email", "phone", "created"])
        writer.writeheader()
        writer.writerows(customers)

    logging.info(f"📊 Fetched {len(customers_raw)} customers with email & PHONE")
    logging.info(f"✅ Saved {len(customers)} unique customers to {FILENAME}")
