"""
Daily Sales Summary Emailer for Nairobi Retail Shop
Reads sales.csv, computes metrics, sends HTML email via Gmail SMTP with retries,
and logs runs to run_log.txt and detailed errors to app_errors.log.
"""

import csv
import logging
import os
import smtplib
import time
import traceback
from collections import defaultdict
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import schedule
from dotenv import load_dotenv

# Load credentials from .env
load_dotenv()

EMAIL_USER = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
TO_EMAIL = os.getenv("TO_EMAIL")

# Restock thresholds (units). Flag if remaining_stock < this value.
RESTOCK_LEVELS = {
    "Maize Flour 2kg": 20,
    "Sugar 1kg": 25,
    "Cooking Oil 1L": 15,
    "White Bread": 15,
    "Fresh Milk 500ml": 25,
    "Bar Soap": 20,
    "Tea Leaves 100g": 20,
    "Rice 1kg": 20,
    "Salt 500g": 30,
    "Biscuits Packet": 15,
    "Tomato Sauce": 10,
    "Laundry Detergent": 12,
}

BASE_DIR = Path(__file__).parent
CSV_PATH = BASE_DIR / "sales.csv"
LOG_PATH = BASE_DIR / "run_log.txt"
ERROR_LOG_PATH = BASE_DIR / "app_errors.log"

logging.basicConfig(
    filename=str(ERROR_LOG_PATH),
    level=logging.ERROR,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def log_run(status: str, rows_processed: int, error_msg: str = "") -> None:
    """Append one line to run_log.txt: date, time, status, rows processed."""
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")
    line = f"{date_str} {time_str} | {status.upper():7} | rows={rows_processed}"
    if error_msg:
        clean = error_msg.replace("\n", " ")[:120]
        line += f" | {clean}"
    line += "\n"
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line)
    print(f"Logged: {line.strip()}")


def read_sales(csv_path: Path) -> list[dict]:
    """Read sales data from CSV."""
    rows = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row["quantity_sold"] = int(row["quantity_sold"])
            row["unit_price"] = float(row["unit_price"])
            row["remaining_stock"] = int(row["remaining_stock"])
            rows.append(row)
    return rows


def compute_metrics(rows: list[dict]) -> dict:
    """Calculate the four required metrics."""
    if not rows:
        return {
            "total_revenue": 0.0,
            "num_transactions": 0,
            "top_selling_item": "N/A",
            "low_stock_items": [],
        }

    total_revenue = sum(r["quantity_sold"] * r["unit_price"] for r in rows)
    num_transactions = len(rows)

    qty_by_item = defaultdict(int)
    for r in rows:
        qty_by_item[r["item_name"]] += r["quantity_sold"]

    top_selling_item = max(qty_by_item.items(), key=lambda x: x[1])[0]

    low_stock_items = []
    for r in rows:
        threshold = RESTOCK_LEVELS.get(r["item_name"], 10)
        if r["remaining_stock"] < threshold:
            low_stock_items.append(
                {
                    "item": r["item_name"],
                    "remaining": r["remaining_stock"],
                    "threshold": threshold,
                }
            )

    return {
        "total_revenue": total_revenue,
        "num_transactions": num_transactions,
        "top_selling_item": top_selling_item,
        "low_stock_items": low_stock_items,
    }


def build_html(metrics: dict, rows: list[dict]) -> str:
    """Build a clean HTML email body."""
    today = datetime.now().strftime("%A, %d %B %Y")
    revenue = f"KES {metrics['total_revenue']:,.0f}"

    if metrics["low_stock_items"]:
        items_list = "".join(
            f"<li><strong>{i['item']}</strong>: {i['remaining']} left "
            f"(restock below {i['threshold']})</li>"
            for i in metrics["low_stock_items"]
        )
        low_stock_html = f"""
        <div style="background:#fff3cd;border-left:4px solid #ffc107;padding:12px;margin:16px 0;">
            <strong>⚠️ Restock Alert</strong>
            <ul style="margin:8px 0 0 0;padding-left:20px;">{items_list}</ul>
        </div>
        """
    else:
        low_stock_html = """
        <div style="background:#d4edda;border-left:4px solid #28a745;padding:12px;margin:16px 0;">
            <strong>✅ All items above restock levels</strong>
        </div>
        """

    table_rows = "".join(
        f"<tr>"
        f"<td style='padding:6px 10px;border-bottom:1px solid #eee;'>{r['item_name']}</td>"
        f"<td style='padding:6px 10px;border-bottom:1px solid #eee;text-align:right;'>{r['quantity_sold']}</td>"
        f"<td style='padding:6px 10px;border-bottom:1px solid #eee;text-align:right;'>KES {r['unit_price']:,.0f}</td>"
        f"<td style='padding:6px 10px;border-bottom:1px solid #eee;text-align:right;'>KES {r['quantity_sold']*r['unit_price']:,.0f}</td>"
        f"</tr>"
        for r in rows
    )

    html = f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset="utf-8"></head>
    <body style="font-family: Arial, sans-serif; color:#333; max-width:600px; margin:0 auto;">
        <div style="background:#1a5276;color:white;padding:20px;text-align:center;">
            <h1 style="margin:0;font-size:22px;">Daily Sales Summary</h1>
            <p style="margin:6px 0 0 0;opacity:0.9;">{today}</p>
        </div>

        <div style="padding:20px;">
            <h2 style="color:#1a5276;margin-top:0;">Key Metrics</h2>
            <table style="width:100%;border-collapse:collapse;margin-bottom:20px;">
                <tr>
                    <td style="padding:12px;background:#f8f9fa;border:1px solid #dee2e6;">
                        <strong>Total Revenue</strong><br>
                        <span style="font-size:24px;color:#1a5276;">{revenue}</span>
                    </td>
                    <td style="padding:12px;background:#f8f9fa;border:1px solid #dee2e6;">
                        <strong>Transactions</strong><br>
                        <span style="font-size:24px;color:#1a5276;">{metrics['num_transactions']}</span>
                    </td>
                </tr>
                <tr>
                    <td colspan="2" style="padding:12px;background:#f8f9fa;border:1px solid #dee2e6;">
                        <strong>Top-Selling Item</strong><br>
                        <span style="font-size:20px;color:#1a5276;">{metrics['top_selling_item']}</span>
                    </td>
                </tr>
            </table>

            {low_stock_html}

            <h3 style="color:#1a5276;">Today's Sales Detail</h3>
            <table style="width:100%;border-collapse:collapse;font-size:14px;">
                <thead>
                    <tr style="background:#1a5276;color:white;">
                        <th style="padding:8px 10px;text-align:left;">Item</th>
                        <th style="padding:8px 10px;text-align:right;">Qty</th>
                        <th style="padding:8px 10px;text-align:right;">Unit Price</th>
                        <th style="padding:8px 10px;text-align:right;">Line Total</th>
                    </tr>
                </thead>
                <tbody>
                    {table_rows}
                </tbody>
            </table>

            <p style="margin-top:24px;font-size:12px;color:#888;">
                Generated automatically at {datetime.now().strftime('%H:%M')} EAT.<br>
                Nairobi Retail Shop Daily Report
            </p>
        </div>
    </body>
    </html>
    """
    return html


def send_email(
    html_body: str,
    metrics: dict,
    max_retries: int = 3,
    timeout: int = 30,
) -> None:
    """Send the HTML summary via Gmail SMTP with timeout and exponential backoff."""
    if not all([EMAIL_USER, EMAIL_PASSWORD, TO_EMAIL]):
        raise ValueError(
            "Missing EMAIL_ADDRESS, GMAIL_APP_PASSWORD, or TO_EMAIL in .env file. "
            "Copy .env.example to .env and fill in your Gmail App Password."
        )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = (
        f"Daily Sales Summary – KES {metrics['total_revenue']:,.0f} | "
        f"{datetime.now().strftime('%d %b %Y')}"
    )
    msg["From"] = EMAIL_USER
    msg["To"] = TO_EMAIL

    plain = (
        f"Daily Sales Summary\n"
        f"Total Revenue: KES {metrics['total_revenue']:,.0f}\n"
        f"Transactions: {metrics['num_transactions']}\n"
        f"Top-Selling Item: {metrics['top_selling_item']}\n"
        f"Low stock items: {len(metrics['low_stock_items'])}\n"
    )
    msg.attach(MIMEText(plain, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    for attempt in range(max_retries):
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=timeout) as server:
                server.login(EMAIL_USER, EMAIL_PASSWORD)
                server.sendmail(EMAIL_USER, TO_EMAIL, msg.as_string())
            print(f"✅ Email sent successfully to {TO_EMAIL}")
            return
        except (smtplib.SMTPException, TimeoutError, OSError) as err:
            logging.error(
                "SMTP attempt %d/%d failed | recipient=%s | revenue=%.2f | error=%s",
                attempt + 1,
                max_retries,
                TO_EMAIL,
                metrics["total_revenue"],
                err,
            )
            if attempt < max_retries - 1:
                wait = 2 ** attempt  # 1s, 2s, 4s
                print(f"Transient SMTP error. Retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise RuntimeError(
                    f"Failed to send email after {max_retries} attempts: {err}"
                ) from err


def run_job(csv_path: Path = CSV_PATH) -> None:
    """Execute one full report generation and email delivery cycle."""
    rows_processed = 0
    try:
        print("Reading sales data...")
        rows = read_sales(csv_path)
        rows_processed = len(rows)
        print(f"Loaded {rows_processed} rows from {csv_path.name}")

        print("Calculating metrics...")
        metrics = compute_metrics(rows)

        print(f"  Total Revenue     : KES {metrics['total_revenue']:,.0f}")
        print(f"  Transactions      : {metrics['num_transactions']}")
        print(f"  Top-Selling Item  : {metrics['top_selling_item']}")
        print(f"  Low-stock items   : {len(metrics['low_stock_items'])}")

        html = build_html(metrics, rows)

        print("\n--- HTML Email Preview (first 400 chars) ---")
        print(html[:400] + "...\n")

        try:
            send_email(html, metrics)
            log_run("SUCCESS", rows_processed)
        except Exception as email_err:
            out = BASE_DIR / "preview_email.html"
            out.write_text(html, encoding="utf-8")
            logging.error(
                "Email delivery failed after report generation | rows=%d | error=%s",
                rows_processed,
                email_err,
            )
            print(f"⚠️  Email send failed: {email_err}")
            print(f"   Preview saved to {out}")
            log_run("PARTIAL", rows_processed, f"email_failed: {type(email_err).__name__}")

    except Exception as e:
        error_msg = f"{type(e).__name__}: {e}"
        logging.error(
            "Pipeline failed | rows=%d | error=%s",
            rows_processed,
            error_msg,
        )
        print(f"❌ Script failed: {error_msg}")
        traceback.print_exc()
        log_run("ERROR", rows_processed, error_msg)
        raise


def main(run_once: bool = True) -> None:
    """Run immediately once, and optionally loop on the 18:00 daily schedule."""
    run_job()
    if run_once:
        return

    schedule.clear()
    schedule.every().day.at("18:00").do(run_job)
    print("Scheduler active: daily run at 18:00. Press Ctrl+C to stop.")
    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main(run_once=True)