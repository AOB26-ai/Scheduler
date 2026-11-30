# Nairobi Retail Shop – Daily Sales Summary (Automated)

Python script that reads a daily sales CSV, calculates four key business metrics, emails a clean HTML report to the shop owner, and logs every run.  

It can run immediately **or** schedule itself to run automatically after user's preferred minutes, hours, day or weeks using the `schedule` library.

---

## Features

- **Total revenue** (KES)
- **Number of transactions**
- **Top-selling item** (by quantity)
- **Restock alert** – flags any item whose remaining stock is below its threshold
- Professional HTML email via Gmail SMTP (App Password)
- One-line logging to `run_log.txt` on every run
- Built-in scheduler (`--schedule-in-5min`) for easy testing

---

## Sample Log Output 
2026-11-30 04:21:51 | SUCCESS | rows=12 | email_failed: SMTPServerDisconnected
2026-11-30 04:21:53 | SUCCESS | rows=12 | email_failed: SMTPServerDisconnected
2026-11-30 04:50:07 | SUCCESS | rows=12 | email_failed: SMTPServerDisconnected   ← automatic 5-min run

## Pricing
One off build of KES 8,000-12,000

## Client Setup – 3 Steps Only

1. **Copy the folder** to the computer that stays on in the evenings and put your Gmail App Password in the `.env` file (copy from `.env.example`).

 **Install the dependencies**
   ```bash
   pip install -r requirements.txt
