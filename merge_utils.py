import requests
import csv
import logging
import os
from dotenv import load_dotenv

load_dotenv()

BEARER_TOKEN = os.getenv("BEARER_TOKEN")

INPUT_FILE = "data/intercom_all_leads.csv"
ERROR_FILE = "data/merge_errors.csv"

logging.basicConfig(
    filename="program.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


# ================== API helpers ==================
def get_users_by_email(email: str):
    url = "https://api.intercom.io/users"
    headers = {
        "Authorization": f"Bearer {BEARER_TOKEN}",
        "Accept": "application/json",
        "Intercom-Version": "1.1",
    }
    params = {"email": email}
    response = requests.get(url, headers=headers, params=params)
    if response.status_code != 200:
        logging.error(f"Error fetching {email}: {response.status_code} {response.text}")
        return None
    return response.json()


def merge_users(from_id, into_id):
    url = "https://api.intercom.io/contacts/merge"
    headers = {
        "Content-Type": "application/json",
        "Intercom-Version": "2.14",
        "Authorization": f"Bearer {BEARER_TOKEN}",
    }
    payload = {"from": from_id, "into": into_id}
    response = requests.post(url, json=payload, headers=headers)
    return response


# ================== Main process ==================
def process_and_merge(input_file: str = INPUT_FILE, error_file: str = ERROR_FILE):
    """
    Process Intercom leads and merge them with users if exactly 2 accounts share the same email.
    """
    logging.info("Starting merge process...")
    merged = 0

    os.makedirs(os.path.dirname(error_file), exist_ok=True)
    with open(input_file, newline="", encoding="utf-8") as csvfile, open(
        error_file, "w", newline="", encoding="utf-8"
    ) as errfile:

        reader = csv.DictReader(csvfile)
        writer = csv.writer(errfile)
        writer.writerow(["email", "reason"])  # error headers

        for row in reader:
            email = row.get("email", "").strip()
            id_lead = row.get("id", "").strip()
            if not email:
                continue

            logging.info(f"Checking email {email}")

            data = get_users_by_email(email)
            if not data or str(data.get("total_count")) != "2":
                writer.writerow(
                    [email, f"{data.get('total_count') if data else 'None'}"]
                )
                logging.warning(
                    f"Skipped {email}, total_count={data.get('total_count') if data else 'None'}"
                )
                continue

            users = data.get("users", [])
            users_dict = {
                obj["id"]: obj.get("custom_attributes", {}).get("stripe_id")
                for obj in users
            }

            ids = list(users_dict.keys())
            if len(ids) != 2:
                writer.writerow([email, "invalid user data"])
                logging.error(f"Invalid user data for {email}")
                continue

            u1, u2 = ids[0], ids[1]

            # Merge logic
            if u1 == id_lead:
                response = merge_users(u1, u2)
                logging.info(f"Merging {u1} -> {u2}")
            elif u2 == id_lead:
                response = merge_users(u2, u1)
                logging.info(f"Merging {u2} -> {u1}")
            else:
                writer.writerow([email, "lead id mismatch"])
                logging.warning(f"Lead ID mismatch for {email}")
                continue

            if response.status_code == 200:
                merged += 1
                logging.info(f"Merge successful for {email}, total merged {merged}")
            else:
                writer.writerow([email, f"merge failed {response.status_code}"])
                logging.error(f"Merge failed for {email}: {response.status_code}")

    logging.info(f"Merge process completed. Total merged: {merged}")
