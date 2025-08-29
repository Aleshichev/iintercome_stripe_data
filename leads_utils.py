import aiohttp
import asyncio
import csv
import logging
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BEARER_TOKEN = os.getenv("BEARER_TOKEN")

API_URL = "https://api.intercom.io/contacts"
HEADERS = {
    "Authorization": f"Bearer {BEARER_TOKEN}",
    "Accept": "application/json",
    "Intercom-Version": "2.10",
}

PER_PAGE = 150
MAX_CONCURRENT_REQUESTS = 10
DELAY_BETWEEN_BATCHES = 0.5
MAX_RETRIES = 5
RETRY_DELAY = 2

# ================== Fetch page ==================
async def fetch_page(session, url, semaphore):
    retries = 0
    while retries <= MAX_RETRIES:
        async with semaphore:
            try:
                logging.info(f"Request: {url}")
                async with session.get(url, headers=HEADERS) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        logging.info(f"Response OK: {url}")
                        return data
                    elif resp.status in (429, 500, 502, 503, 504):
                        retries += 1
                        wait_time = RETRY_DELAY * retries
                        logging.warning(f"Error {resp.status}, retrying in {wait_time}s")
                        await asyncio.sleep(wait_time)
                    else:
                        logging.error(f"Error {resp.status}, skipping page {url}")
                        return None
            except Exception as e:
                retries += 1
                wait_time = RETRY_DELAY * retries
                logging.error(f"Exception {e}, retrying in {wait_time}s")
                await asyncio.sleep(wait_time)

    logging.error(f"Failed to load {url} after {MAX_RETRIES} retries")
    return None

# ================== Get leads with phone ==================
async def get_leads_with_phone():
    """
    Fetch leads from Intercom that have phone numbers,
    keep only unique ones, and save them to CSV.
    """
    logging.info("Fetching Intercom leads with phone...")
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
    csv_filename = "data/intercom_leads_with_phone.csv"
    all_data = []

    async with aiohttp.ClientSession() as session:
        queue = [None]

        while queue:
            batch = [queue.pop(0) for _ in range(min(len(queue), MAX_CONCURRENT_REQUESTS))]
            tasks = []

            for starting_after in batch:
                url = f"{API_URL}?per_page={PER_PAGE}"
                if starting_after:
                    url += f"&starting_after={starting_after}"
                tasks.append(fetch_page(session, url, semaphore))

            results = await asyncio.gather(*tasks)

            for page_data in results:
                if not page_data:
                    continue

                for user in page_data.get("data", []):
                    if user.get("role") == "lead" and user.get("phone"):
                        all_data.append({
                            "id": user.get("id", ""),
                            "email": user.get("email", ""),
                            "phone": user.get("phone", "").replace("+", "")
                        })

                next_page = page_data.get("pages", {}).get("next")
                if next_page and next_page.get("starting_after"):
                    queue.append(next_page["starting_after"])

            await asyncio.sleep(DELAY_BETWEEN_BATCHES)

    # Count duplicates
    email_counts = {}
    phone_counts = {}
    for d in all_data:
        if d["email"]:
            email_counts[d["email"]] = email_counts.get(d["email"], 0) + 1
        if d["phone"]:
            phone_counts[d["phone"]] = phone_counts.get(d["phone"], 0) + 1

    unique_data = [
        d for d in all_data
        if (not d["email"] or email_counts[d["email"]] == 1) and
           (not d["phone"] or phone_counts[d["phone"]] == 1)
    ]

    os.makedirs(os.path.dirname(csv_filename), exist_ok=True)  # ???
    with open(csv_filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "email", "phone"])
        writer.writeheader()
        writer.writerows(unique_data)

    logging.info(f"Saved {len(unique_data)} unique leads with phone to {csv_filename}")

# ================== Get all leads ==================
async def get_new_leads_list():
    """
    Fetch all leads (with or without phone) and save them to CSV.
    """
    logging.info("Fetching full Intercom leads list...")
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
    csv_filename = "data/intercom_all_leads.csv"

    os.makedirs(os.path.dirname(csv_filename), exist_ok=True)
    with open(csv_filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "email", "phone", "external_id", "role"])

        async with aiohttp.ClientSession() as session:
            queue = [None]
            total_leads = 0

            while queue:
                batch = [queue.pop(0) for _ in range(min(len(queue), MAX_CONCURRENT_REQUESTS))]
                tasks = []

                for starting_after in batch:
                    url = f"{API_URL}?per_page={PER_PAGE}"
                    if starting_after:
                        url += f"&starting_after={starting_after}"
                    tasks.append(fetch_page(session, url, semaphore))

                results = await asyncio.gather(*tasks)

                for page_data in results:
                    if not page_data:
                        continue

                    batch_leads = 0
                    for user in page_data.get("data", []):
                        if user.get("role") == "lead":
                            writer.writerow([
                                user.get("id", ""),
                                user.get("email", ""),
                                user.get("phone", ""),
                                user.get("external_id", ""),
                                user.get("role", "")
                            ])
                            batch_leads += 1
                            total_leads += 1

                    logging.info(f"Batch processed, leads: {batch_leads}, total: {total_leads}")

                    next_page = page_data.get("pages", {}).get("next")
                    if next_page and next_page.get("starting_after"):
                        queue.append(next_page["starting_after"])

                await asyncio.sleep(DELAY_BETWEEN_BATCHES)

    logging.info(f"Saved {total_leads} leads to {csv_filename}")
