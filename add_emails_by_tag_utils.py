import requests
import csv
import logging
import os
from dotenv import load_dotenv

load_dotenv()

BEARER_TOKEN = os.getenv("BEARER_TOKEN")
TAG_ID = os.getenv("TAG_ID")
ADMIN_ID = os.getenv("ADMIN_ID")

filename = "data/user_emails_by_tag.csv"

headers = {
    "Authorization": f"Bearer {BEARER_TOKEN}",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "Intercom-Version": "1.1",
}

headers2 = {
    "Authorization": f"Bearer {BEARER_TOKEN}",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "Intercom-Version": "2.14",
}


def get_user_by_id(user_id: str):
    """Get user data by ID"""
    url = f"https://api.intercom.io/users/{user_id}"
    resp = requests.get(url, headers=headers)
    if resp.status_code != 200:
        logging.error(f"Error fetching user {user_id}: {resp.status_code} {resp.text}")
        return None
    return resp.json()


def update_user_email(user_id: str, email: str):
    """Update contact with email"""
    url = f"https://api.intercom.io/contacts/{user_id}"  # contacts instead of users
    payload = {"email": email}
    resp = requests.put(url, headers=headers2, json=payload)
    if resp.status_code != 200:
        logging.error(f"Error updating {user_id}: {resp.status_code} {resp.text}")
        return False
    return True


def remove_tag_from_conversation(conv_id: str, tag_id: str, admin_id: str):
    """Remove a tag from a conversation"""
    url = f"https://api.intercom.io/conversations/{conv_id}/tags/{tag_id}"
    payload = {"admin_id": admin_id}
    resp = requests.delete(url, headers=headers2, json=payload)
    if resp.status_code != 200:
        logging.error(
            f"Error removing tag {tag_id} from {conv_id}: {resp.status_code} {resp.text}"
        )
        return False
    return True


def add_emails():
    added_count = 0  # counter for users with newly added emails

    with open(filename, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            user_id = row["author_id"]
            email = row["email"]
            conv_id = row["conversation_id"]

            user = get_user_by_id(user_id)
            if not user:
                continue

            # Check if user already has an email
            if user.get("email"):
                logging.info(f"{user_id} already has email {user['email']}, skipping.")
            # Otherwise add email
            else:
                if update_user_email(user_id, email):
                    added_count += 1
                    logging.info(f"Email {email} was added to user {user_id}")

            # Remove tag
            if remove_tag_from_conversation(conv_id, TAG_ID, ADMIN_ID):
                logging.info(f"Tag {TAG_ID} removed from conversation {conv_id}")

    logging.info(f"📊 Total users updated with email: {added_count}")
