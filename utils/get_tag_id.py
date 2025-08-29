import requests
import os

from dotenv import load_dotenv

# Load environment variables

load_dotenv()

ACCESS_TOKEN = os.getenv("BEARER_TOKEN")
TAG_NAME = "New Email (Check)"

HEADERS = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Accept": "application/json",
    "Content-Type": "application/json"
}

# Получить все разговоры с тегом
def get_tagged_conversations():
    url = f"https://api.intercom.io/tags"
    resp = requests.get(url, headers=HEADERS).json()
    print(resp.get("data", []))

    # находим id тега "New Email"
    tag_id = None
    for t in resp.get("data", []):
        if t["name"] == TAG_NAME:
            tag_id = t["id"]
            break
    print(f"Tag ID: {tag_id}")
    if not tag_id:
        raise ValueError(f"Тег '{TAG_NAME}' не найден")

def main():
    get_tagged_conversations()

if __name__ == "__main__":
    main()
