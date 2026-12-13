import hashlib
import hmac
import json
import os
import urllib.error
import urllib.request

WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "http://127.0.0.1:5000/razorpay_webhook")
WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")

PLAN_KEY = "monthly"
AMOUNT_PAISE = 19900
TEST_EMAIL = "apna-test-email@gmail.com"

payload_dict = {
    "event": "payment.captured",
    "payment_id": "pay_GOAT_Signed_Test_01",
    "email": TEST_EMAIL,
    "plan_key": PLAN_KEY,
    "amount": AMOUNT_PAISE
}

raw_body = json.dumps(payload_dict).encode("utf-8")

headers = {
    "Content-Type": "application/json",
    "X-Razorpay-Event-Id": "evt_GOAT_Signed_Test_001"
}

if WEBHOOK_SECRET:
    signature = hmac.new(
        WEBHOOK_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256
    ).hexdigest()
    headers["X-Razorpay-Signature"] = signature

req = urllib.request.Request(
    WEBHOOK_URL,
    data=raw_body,
    headers=headers,
    method="POST"
)

try:
    with urllib.request.urlopen(req, timeout=20) as resp:
        print("HTTP Status:", resp.status)
        print("Response:", resp.read().decode("utf-8"))
except urllib.error.HTTPError as e:
    print("HTTP Error Status:", e.code)
    print("Error Body:", e.read().decode("utf-8"))
except Exception as e:
    print("Connection Error:", str(e))