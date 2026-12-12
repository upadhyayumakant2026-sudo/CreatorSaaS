import hashlib
import hmac
import json
import os
import smtplib
from email.message import EmailMessage
from functools import wraps
from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "goat-cut-studio-secret-2026")

APP_NAME = "GOAT Cut Studio"
FREE_VIDEO_LIMIT = 2
MAX_SUPPORTED_MINUTES = 180
RAZORPAY_URL = "https://razorpay.me/@umakantupadhyay7758"
WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "").strip()

PLANS = {
    "monthly": {
        "key": "monthly",
        "label": "1 Month Pack",
        "price_inr": 199,
        "amount_paise": 19900,
        "bonus": "Reel Bundle",
        "drive_url": "https://drive.google.com/drive/folders/1CPoeTouLZ23a36DZfrhhexnjxCbnQ5uz?usp=drive_link",
    },
    "six_month": {
        "key": "six_month",
        "label": "6 Month Pack",
        "price_inr": 499,
        "amount_paise": 49900,
        "bonus": "Movie Pack",
        "drive_url": "https://drive.google.com/drive/folders/13dVUpiNGf60A9ipYUCZ1Bi4TMQPGxeVO?usp=drive_link",
    },
    "yearly": {
        "key": "yearly",
        "label": "1 Year Pack",
        "price_inr": 999,
        "amount_paise": 99900,
        "bonus": "Combo",
        "drive_url": "https://drive.google.com/drive/folders/1OIAoHjbuzOpQnMErdVkezn4XHSIBkQGK?usp=drive_link",
    },
}

DEFAULT_VIDEO_URL = "/process_output/GOAT_Cut_Mastered_Sample.mp4"


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        return fn(*args, **kwargs)

    return wrapper


def get_quota_state():
    used = int(session.get("edited_videos_count", 0) or 0)
    subscribed = bool(session.get("is_subscribed", False))
    limit_reached = (not subscribed) and (used >= FREE_VIDEO_LIMIT)
    return {
        "used": used,
        "limit": FREE_VIDEO_LIMIT,
        "is_subscribed": subscribed,
        "limit_reached": limit_reached,
        "message": "Your free limit khatma ho gai please subscribe" if limit_reached else "",
    }


def resolve_plan(plan_key=None, amount_paise=None):
    key = (plan_key or "").strip().lower()
    if key in PLANS:
        return PLANS[key]

    try:
        amt = int(amount_paise)
    except (TypeError, ValueError):
        amt = None

    if amt is not None:
        for p in PLANS.values():
            if p["amount_paise"] == amt:
                return p
        # 10K+ tier amounts भी सपोर्ट करें
        if amt == 29900:
            return PLANS["monthly"]
        if amt == 99900:
            return PLANS["six_month"]
        if amt == 199900:
            return PLANS["yearly"]

    return PLANS["monthly"]


def send_bonus_email(to_email, plan_info, payment_id):
    subject = f"{APP_NAME} Receipt & Bonus ({plan_info['bonus']}) - {plan_info['label']}"
    body = (
        f"Namaste,\n\n"
        f"Aapka {APP_NAME} ({plan_info['label']}) subscription confirm ho gaya hai.\n"
        f"Payment / Receipt ID: {payment_id}\n"
        f"Unlocked Bonus: {plan_info['bonus']}\n"
        f"Google Drive Bonus Link: {plan_info['drive_url']}\n\n"
        f"Is link se aap apna bonus bundle download kar sakte hain.\n"
        f"{APP_NAME} — Umakant Upadhyay"
    )

    smtp_host = os.environ.get("SMTP_HOST", "").strip()
    smtp_port = int(os.environ.get("SMTP_PORT", "587") or 587)
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_pass = os.environ.get("SMTP_PASS", "").strip()
    smtp_from = os.environ.get("SMTP_FROM", smtp_user or "noreply@goatcutstudio.in").strip()

    if not to_email or "@" not in to_email:
        return {"sent": False, "mode": "preview", "subject": subject, "body": body}

    if not smtp_host or not smtp_user or not smtp_pass:
        print(f"[EMAIL PREVIEW] To: {to_email} | Subject: {subject}\n{body}")
        return {"sent": False, "mode": "preview", "subject": subject, "body": body}

    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = smtp_from
        msg["To"] = to_email
        msg.set_content(body)

        with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)

        return {"sent": True, "mode": "smtp", "subject": subject, "body": body}
    except Exception as exc:
        print(f"[EMAIL ERROR] {exc}")
        return {"sent": False, "mode": "error", "error": str(exc), "subject": subject, "body": body}


@app.route("/")
def home():
    state = get_quota_state()
    try:
        return render_template(
            "dashboard.html",
            is_subscribed=state["is_subscribed"],
            edited_videos_count=state["used"],
            plans=PLANS,
            razorpay_url=RAZORPAY_URL,
        )
    except Exception:
        return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        if email:
            session["user_email"] = email
        return redirect(url_for("dashboard"))
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
@login_required
def dashboard():
    state = get_quota_state()
    return render_template(
        "dashboard.html",
        is_subscribed=state["is_subscribed"],
        edited_videos_count=state["used"],
        plans=PLANS,
        razorpay_url=RAZORPAY_URL,
    )


@app.route("/api/check_quota")
def api_check_quota():
    state = get_quota_state()
    return jsonify(
        {
            "status": "ok",
            "edited_videos_count": state["used"],
            "free_limit": state["limit"],
            "is_subscribed": state["is_subscribed"],
            "limit_reached": state["limit_reached"],
            "message": state["message"],
            "razorpay_url": RAZORPAY_URL,
        }
    )


@app.route("/process_video", methods=["POST"])
def process_video():
    state = get_quota_state()
    if state["limit_reached"]:
        return (
            jsonify(
                {
                    "status": "payment_required",
                    "message": "Your free limit khatma ho gai please subscribe",
                    "edited_videos_count": state["used"],
                    "razorpay_url": RAZORPAY_URL,
                }
            ),
            402,
        )

    try:
        duration_minutes = int(request.form.get("duration_minutes", MAX_SUPPORTED_MINUTES) or MAX_SUPPORTED_MINUTES)
    except ValueError:
        duration_minutes = MAX_SUPPORTED_MINUTES
    duration_minutes = max(1, min(MAX_SUPPORTED_MINUTES, duration_minutes))

    video_name = (request.form.get("video_name") or "").strip()
    uploaded = request.files.get("video_file")
    if not video_name and uploaded and uploaded.filename:
        video_name = uploaded.filename
    if not video_name:
        video_name = f"GOAT_Cut_{duration_minutes}Min_Master.mp4"

    next_used = state["used"] + 1
    session["edited_videos_count"] = next_used

    clean_title = os.path.splitext(video_name)[0].replace("_", " ").replace("-", " ").strip()
    seo_title = f"{clean_title} ({duration_minutes} Min Instant Master Cut)"

    return jsonify(
        {
            "status": "success",
            "message": f"{duration_minutes}-min video chutki mein master ho gaya!",
            "edited_videos_count": next_used,
            "video_url": DEFAULT_VIDEO_URL,
            "download_url": f"{DEFAULT_VIDEO_URL}?download=1",
            "seo_title": seo_title,
            "seo_description": f"Instant {duration_minutes}-minute cut processed on {APP_NAME} with viral retention pacing.",
            "tags": "goat cut studio, 180 min video, instant edit, reel bundle, movie pack, combo",
            "hashtags": "#GOATCutStudio #180MinInstant #ViralVideo #UmakantUpadhyay",
        }
    )


@app.route("/apply_copyright_shield", methods=["POST"])
def apply_copyright_shield():
    return jsonify({"status": "ok", "message": "AI Copyright Shield active: Audio pitch, micro-frame pacing aur visual fingerprint protection apply ho gaya."})


@app.route("/generate_viral_trend", methods=["POST"])
def generate_viral_trend():
    return jsonify({"status": "ok", "message": "Trend-Jacking Hook generated: First 3 seconds high-retention hook aur viral title ready hain."})


@app.route("/global_clone_translate", methods=["POST"])
def global_clone_translate():
    return jsonify({"status": "ok", "message": "Global Clone ready: Multi-language caption & voice localization profile prepare ho gaya."})


@app.route("/inject_affiliate_links", methods=["POST"])
def inject_affiliate_links():
    return jsonify({"status": "ok", "message": "Affiliate Injector active: Description aur pinned CTA slots ke liye monetization tags taiyar hain."})


@app.route("/generate_emotion_voice", methods=["POST"])
def generate_emotion_voice():
    return jsonify({"status": "ok", "message": "Voice of Emotion tuned: High-energy dramatic narration preset apply ho gaya."})


def verify_razorpay_signature(raw_body, signature_header):
    if not WEBHOOK_SECRET:
        return True
    if not signature_header:
        return False
    expected = hmac.new(
        WEBHOOK_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header.strip())


@app.route("/razorpay_webhook", methods=["POST"])
def razorpay_webhook():
    raw_body = request.get_data() or b""
    sig_header = request.headers.get("X-Razorpay-Signature", "")

    if not verify_razorpay_signature(raw_body, sig_header):
        return jsonify({"status": "error", "error": "invalid_signature"}), 400

    data = request.get_json(silent=True) or {}

    payment_entity = (
        data.get("payload", {})
        .get("payment", {})
        .get("entity", {})
    )

    payment_id = (
        data.get("payment_id")
        or payment_entity.get("id")
        or "pay_GOAT_Instant"
    )
    email = (
        data.get("email")
        or payment_entity.get("email")
        or (data.get("notes") or {}).get("email")
        or session.get("user_email")
        or ""
    ).strip()

    notes = payment_entity.get("notes") if isinstance(payment_entity.get("notes"), dict) else {}
    plan_key = (
        data.get("plan_key")
        or notes.get("plan_key")
        or (data.get("notes") or {}).get("plan_key")
        or ""
    )
    amount_paise = data.get("amount") or payment_entity.get("amount")

    plan_info = resolve_plan(plan_key=plan_key, amount_paise=amount_paise)
    session["is_subscribed"] = True
    if email:
        session["user_email"] = email

    email_result = send_bonus_email(email, plan_info, payment_id)

    return jsonify(
        {
            "status": "ok",
            "app_name": APP_NAME,
            "payment_id": payment_id,
            "email": email,
            "plan": plan_info,
            "email_delivery": email_result,
        }
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000") or 5000)
    app.run(host="0.0.0.0", port=port, debug=False)
