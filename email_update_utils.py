import csv
import os
import logging
from intercom import Intercom
from dotenv import load_dotenv

load_dotenv()

# Configure logger
logging.basicConfig(
    filename="program.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
INTERCOM_TOKEN = os.getenv("BEARER_TOKEN")

client = Intercom(token=INTERCOM_TOKEN)


def update_leads_with_emails(
    stripe_file: str = "data/stripe_customers_last_days.csv",
    intercom_file: str = "data/intercom_leads_with_phone.csv",
    updated_file: str = "data/updated_intercom_users.csv",
):
    """
    Match Stripe users with Intercom leads by phone and update Intercom leads with missing emails.
    """
    logging.info("Loading Stripe data...")
    stripe_users = {}

    with open(stripe_file, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            email = row["email"].strip().lower()
            phone = row["phone"].strip().replace("+", "")
            stripe_users[phone] = email
    logging.info(f"Loaded {len(stripe_users)} unique emails from Stripe data.")

    if not os.path.exists(updated_file):
        with open(updated_file, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["id", "email", "phone"])

    updated, not_found, errors = 0, 0, 0

    logging.info("Processing Intercom contacts...")
    with open(intercom_file, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            phone_intercom = row["phone"].strip().replace("+", "")
            id_user = row["id"].strip()

            if phone_intercom in stripe_users:
                email = stripe_users[phone_intercom]
                try:
                    # Intercom API update
                    client.contacts.update(contact_id=id_user, email=email)
                    updated += 1
                    logging.info(
                        f"Updated user {id_user} with email {email} (phone {phone_intercom})"
                    )

                    with open(
                        updated_file, "a", newline="", encoding="utf-8"
                    ) as update_file:
                        writer = csv.writer(update_file)
                        writer.writerow([id_user, email, phone_intercom])
                except Exception as e:
                    errors += 1
                    logging.error(f"Failed to update user {id_user} ({email}): {e}")
            else:
                not_found += 1
                logging.warning(
                    f"Phone not found in Stripe data: {phone_intercom} (User ID: {id_user})"
                )

    logging.info("Update process completed.")
    logging.info(f"Total users updated: {updated}")
    logging.info(f"Not found: {not_found}")
    logging.info(f"Errors: {errors}")

