import requests
import os
from dotenv import load_dotenv

load_dotenv()

BEARER_TOKEN = os.getenv("BEARER_TOKEN")

headers = {
    "Authorization": f"Bearer {BEARER_TOKEN}",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "Intercom-Version": "2.14",
}

def get_admins():
    """Получаем список админов в Intercom"""
    url = "https://api.intercom.io/admins"
    resp = requests.get(url, headers=headers)
    if resp.status_code != 200:
        print(f"Ошибка: {resp.status_code} {resp.text}")
        return None
    return resp.json()

if __name__ == "__main__":
    admins = get_admins()
    if admins:
        for a in admins.get("admins", []):
            print(f"ID: {a['id']} | Name: {a['name']} | Email: {a.get('email')}")
