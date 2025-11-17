# Stripe ↔ Intercom Lead Sync

This project automates the process of syncing **Stripe customers** with **Intercom leads**.  
It fetches users from both systems, updates missing emails, and merges duplicate records.

---

## 🚀 Features
1. Download Stripe customers (with email + phone).
2. Fetch user emails from conversations with a specific tag.
3. Add these emails to contacts in Intercom and remove the tag from the conversation.
4. Fetch Intercom leads (with phone or all leads).
5. Match Stripe customers with Intercom leads by phone → update emails.
6. Fetch updated Intercom leads.
7. Merge leads into users by email if exactly two records exist.
8. Additional functions for getting admin_id and tag_id

---

## 📂 Project Structure
project/
```
│── main.py # main pipeline runner
│── stripe_utils.py # Stripe data fetcher
│── leads_utils.py # Intercom leads fetcher
│── email_update_utils.py # Email updater (phone match)
│── merge_utils.py # Merge duplicate users by email
│── data/ # CSV data storage
│── program.log # Log file
│── .env # Environment variables
|── utils # Get admin id / Get tag id
```

## ⚙️ Setup

### 1. Clone repository
```bash
git clone https://github.com/your-username/stripe-intercom-sync.git
cd stripe-intercom-sync
2. Create virtual environment
python3 -m venv venv
source venv/bin/activate   # macOS/Linux
venv\Scripts\activate      # Windows

3. Install dependencies  for Python 3.8.10
pip install -r requirements.txt


Example requirements.txt:

httpx
aiohttp
python-dotenv
intercom
requests

4. Configure environment

Create a .env file in the project root:

API_STRIPE_KEY=sk_test_xxxxx
BEARER_TOKEN=your_intercom_api_token
TAG_ID=tag_id
ADMIN_ID=your_admin_id
DAYS='7'                    # Stripe last days

▶️ Usage
If you don't have Stripe_API_Keys -> 
- create the file "stripe_customers_last_days.csv" manual, 
- rename columns "Email" -> "email" and "Phone Metada" -> "phone" delete users who have duplicate emails and phones
- put it in the dir data/
- comment out (#) the function asyncio.run(get_stripe_customers(days=7))

Run the full pipeline:

python3 main.py

Run the additional functions:

python3 get_admins.py 
python3 Get_tag_id

Logs will be saved to:

program.log (detailed logs)

console output (progress)

📊 Data Files

data/stripe_customers_last_days.csv → Stripe customers with phone + email

data/intercom_leads_with_phone.csv → Intercom leads (unique phones)

data/intercom_all_leads.csv → Full Intercom leads

data/updated_intercom_users.csv → Updated leads with emails

data/merge_errors.csv → Merge errors (if any)

📝 Example Workflow

Stripe: fetch last 7 days of customers with phone/email.

Leads: fetch Intercom leads with phone.

Email update: add missing emails to leads by phone.

Leads again: fetch updated full list.

Merge: merge leads into users if 2 users share same email.

🔒 Security

Never hardcode API keys. Use .env.

.env should be excluded from Git:

# .gitignore
.env
program.log
data/

👨‍💻 Author

Developed by [Ihor Aleshichev].
Linkedin https://www.linkedin.com/in/igor-aleshichev/
GitHub https://github.com/Aleshichev
Telegram/WhatsApp +380951415359
Built for syncing Stripe and Intercom data reliably.

---
