import logging
import asyncio
import time
from stripe_utils import get_stripe_customers
from fetch_emails_from_conversations import fetch_emails_by_tag
from add_emails_by_tag_utils import add_emails
from leads_utils import get_leads_with_phone, get_new_leads_list
from email_update_utils import update_leads_with_emails
from merge_utils import process_and_merge
from logging.handlers import RotatingFileHandler


logging.getLogger().handlers.clear()

# file handler with rotation
file_handler = RotatingFileHandler(
    "program.log", maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"  # 5 MB
)

# console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)  # duplicate INFO+ to console

# configure root logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[file_handler, console_handler],
)


def main():
    logging.info("🚀 Starting program")

    # 1. Fetch Stripe customers with phone & email

    logging.info("Step 1: Fetching Stripe customers...")
    asyncio.run(get_stripe_customers())  # you can change days
    time.sleep(5)

    # 2. Fetch user emails from conversations with a specific tag
    logging.info("Step 2: Fetch user emails from conversations with a 'New Email (Check)' tag...")
    asyncio.run(fetch_emails_by_tag())  
    time.sleep(5)
    
    # 3 Add emails to users and remove tag
    logging.info("Step 3: Adding emails to users and removing tag...")
    add_emails()
    time.sleep(5)
    
    # 4. Fetch Intercom leads with phone
    logging.info("Step 2: Fetching leads with phone...")
    asyncio.run(get_leads_with_phone())
    time.sleep(5)

    # 5. Match Stripe ↔ Intercom by phone and update emails
    logging.info("Step 3: Updating leads with Stripe emails...")
    update_leads_with_emails()
    time.sleep(5)

    # 6. Fetch updated leads list
    logging.info("Step 4: Fetching updated leads list...")
    asyncio.run(get_new_leads_list())
    time.sleep(5)

    # 7. Merge leads into users by email
    logging.info("Step 5: Merging leads and users...")
    process_and_merge()
    time.sleep(2)

    logging.info("✅ Program finished successfully")


if __name__ == "__main__":
    main()
