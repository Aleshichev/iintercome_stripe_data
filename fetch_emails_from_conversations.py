import re
import csv
import os
import asyncio
import aiohttp
import logging
from dotenv import load_dotenv
from collections import Counter

load_dotenv()

ACCESS_TOKEN = os.getenv("BEARER_TOKEN")
TAG_ID = os.getenv("TAG_ID")

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")

BASE_URL = "https://api.intercom.io"
HEADERS = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Content-Type": "application/json",
}
# Limit concurrent requests
SEM = asyncio.Semaphore(10)

csv_filename = "data/user_emails_by_tag.csv"


async def fetch_all_conversations(session, tag_id):
    """Fetch all conversations with a given tag"""
    url = f"{BASE_URL}/conversations/search"
    conversations = []
    payload = {"query": {"field": "tag_ids", "operator": "=", "value": tag_id}}
    next_page = None

    while True:
        if next_page:
            payload["pagination"] = {"starting_after": next_page}

        async with session.post(url, json=payload) as resp:
            data = await resp.json()

        conversations.extend(data.get("conversations", []))

        next_page = data.get("pages", {}).get("next", {}).get("starting_after")
        if not next_page:
            break

    return conversations


async def extract_user_emails(session, conv_id, user_id):
    """Extract emails from user messages inside a conversation"""
    url = f"{BASE_URL}/conversations/{conv_id}"

    async with SEM:
        async with session.get(url) as resp:
            data = await resp.json()

    results = set()
    parts = data.get("conversation_parts", {}).get("conversation_parts", [])
    for p in parts:
        if p.get("author", {}).get("id") == user_id:
            body = p.get("body") or ""
            emails = EMAIL_REGEX.findall(body)
            for e in emails:
                results.add((user_id, e.lower(), conv_id))

    return results


async def fetch_emails_by_tag():
    """Main function for fetching emails and saving to CSV"""
    async with aiohttp.ClientSession(headers=HEADERS) as session:
        conversations = await fetch_all_conversations(session, TAG_ID)
        logging.info(f"Found {len(conversations)} conversations with the tag.")

        tasks = []
        for conv in conversations:
            conv_id = conv.get("id")
            author = conv.get("source", {}).get("author", {})
            if not author:
                continue
            tasks.append(extract_user_emails(session, conv_id, author.get("id")))

        results_nested = await asyncio.gather(*tasks)
        all_results = [
            item for sublist in results_nested for item in sublist
        ]  # flatten

        # count by author_id
        counts = Counter(author_id for author_id, _, _ in all_results)

        # filter: only keep those with count == 1
        filtered = [
            (author_id, email, conv_id)
            for author_id, email, conv_id in all_results
            if counts[author_id] == 1
        ]

        # unique set
        unique_results = list(set(filtered))

        # write to CSV
        os.makedirs(os.path.dirname(csv_filename), exist_ok=True)
        with open(csv_filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["author_id", "email", "conversation_id"])
            for author_id, email, conv_id in unique_results:
                writer.writerow([author_id, email, conv_id])
        logging.info(f"File {csv_filename} saved. Total records: {len(unique_results)}")
