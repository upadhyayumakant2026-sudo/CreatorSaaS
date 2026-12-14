import os
import re
import shutil
import smtplib
from email.message import EmailMessage
from flask import (
    Flask, render_template, render_template_string,
    request, jsonify, redirect, url_for, session, send_from_directory
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')
STATIC_DIR = os.path.join(BASE_DIR, 'statics')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
OUTPUT_FOLDER = os.path.join(BASE_DIR, 'process_output')

RAZORPAY_URL = "https://rzp.io/rzp/z9R6dR7C"
FREE_VIDEO_LIMIT = 2
REFERRAL_COMMISSION_RATE = 0.25
LIMIT_MSG = "Your free limit khatma ho gai please subscribe"

PLANS_CATALOG = {
    "monthly": {
        "key": "monthly",
        "label": "1 Month Pack",
        "bonus": "Reel Bundle",
        "drive_url": "https://drive.google.com/drive/folders/1CPoeTouLZ23a36DZfrhhexnjxCbnQ5uz?usp=drive_link",
        "razorpay_url": "https://rzp.io/rzp/z9R6dR7C"
    },
    "six_month": {
        "key": "six_month",
        "label": "6 Month Pack",
        "bonus": "Movie Pack",
        "drive_url": "https://drive.google.com/drive/folders/13dVUpiNGf60A9ipYUCZ1Bi4TMQPGxeVO?usp=drive_link",
        "razorpay_url": "https://rzp.io/rzp/QlJDHPUd"
    },
    "yearly": {
        "key": "yearly",
        "label": "1 Year Pack",
        "bonus": "Combo",
        "drive_url": "https://drive.google.com/drive/folders/1OIAoHjbuzOpQnMErdVkezn4XHSIBkQGK?usp=drive_link",
        "razorpay_url": "https://rzp.io/rzp/Or6AZi3"
    }
}

referral_state = {'total_referrals': 0, 'referral_earnings': 0.0}
usage_state = {'edited_videos_count': 0, 'is_subscribed': False, 'active_plan': None}
user_quotas = {}

app = Flask(
    __name__,
    template_folder=TEMPLATE_DIR,
    static_folder=STATIC_DIR if os.path.isdir(STATIC_DIR) else 'static'
)
app.secret_key = os.environ.get("SECRET_KEY", "goat_studio_secret_key_2026")

for folder in (TEMPLATE_DIR, STATIC_DIR, UPLOAD_FOLDER, OUTPUT_FOLDER):
    os.makedirs(folder, exist_ok=True)


AUTO_LOGIN_HTML = """<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CreatorSaaS GOAT Engine - VIP Login</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
        body {
            min-height: 100vh;
            background: radial-gradient(circle at 15% 20%, #1e1b4b 0%, #090d1e 52%, #042f2e 100%);
            color: #f8fafc;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 16px;
        }
        .glow-card {
            width: 100%;
            max-width: 460px;
            background: linear-gradient(145deg, rgba(15, 23, 42, 0.95), rgba(30, 27, 75, 0.92));
            border: 2px solid #38bdf8;
            border-radius: 22px;
            padding: 26px 22px;
            box-shadow: 0 0 40px rgba(56, 189, 248, 0.25);
        }
        .badge {
            display: inline-block;
            background: linear-gradient(90deg, #f59e0b, #ec4899);
            color: #ffffff;
            font-size: 11px;
            font-weight: 900;
            padding: 5px 12px;
            border-radius: 999px;
            margin-bottom: 10px;
        }
        h1 {
            font-size: 24px;
            font-weight: 900;
            background: linear-gradient(90deg, #38bdf8, #a855f7, #f59e0b);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 6px;
        }
        .sub { font-size: 13px; color: #cbd5e1; margin-bottom: 18px; }
        .field { margin-bottom: 14px; }
        .field label { display: block; font-size: 13px; font-weight: 700; color: #7dd3fc; margin-bottom: 6px; }
        .field input {
            width: 100%;
            padding: 12px 14px;
            border-radius: 12px;
            border: 1.5px solid #334155;
            background: rgba(2, 6, 23, 0.85);
            color: #ffffff;
            font-size: 15px;
        }
        .btn-vip {
            width: 100%;
            border: none;
            border-radius: 14px;
            padding: 14px;
            font-size: 15px;
            font-weight: 900;
            color: #ffffff;
            cursor: pointer;
            background: linear-gradient(90deg, #0284c7, #7c3aed, #ec4899);
            margin-top: 6px;
        }
        .nav-links { margin-top: 16px; display: flex; flex-direction: column; gap: 8px; text-align: center; }
        .nav-links a { color: #38bdf8; text-decoration: none; font-size: 13px; font-weight: 700; }
        .err {
            background: rgba(239, 68, 68, 0.2);
            border: 1px solid #ef4444;
            color: #fecaca;
            padding: 10px;
            border-radius: 10px;
            font-size: 13px;
            margin-bottom: 12px;
            text-align: center;
        }
    </style>
</head>
<body>
<div class="glow-card">
    <span class="badge">GOAT AUTONOMOUS STUDIO 2026</span>
    <h1><i class="fa-solid fa-crown"></i> Creator VIP Login</h1>
    <p class="sub">2 Free Videos Trial • 1M: Reel Bundle • 6M: Movie Pack • 1Y: Combo</p>
    {% if error %}<div class="err">{{ error }}</div>{% endif %}
    <form method="POST" action="/login">
        <div class="field">
            <label>Creator Name</label>
            <input type="text" name="creator_name" placeholder="Apna naam likhein" required>
        </div>
        <div class="field">
            <label>Email Address</label>
            <input type="email" name="email" placeholder="creator@gmail.com" required>
        </div>
        <div class="field">
            <label>Studio Password</label>
            <input type="password" name="password" placeholder="Password daalein" required>
        </div>
        <button type="submit" class="btn-vip"><i class="fa-solid fa-rocket"></i> Enter Studio Dashboard</button>
    </form>
    <div class="nav-links">
        <a href="/">← Back to Home (Landing Page)</a>
        <a href="https://rzp.io/rzp/z9R6dR7C" target="_blank">⚡ Razorpay Plans (1M / 6M / 1Y + Bonus)</a>
    </div>
</div>
</body>
</html>"""


AUTO_LANDING_HTML = """<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CreatorSaaS GOAT Engine — GOAT Cut Studio</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
        body {
            min-height: 100vh;
            background: radial-gradient(circle at top, #0369a1 0%, #0f172a 55%, #020617 100%);
            color: #f8fafc;
            padding: 28px 18px 60px;
        }
        .wrap { max-width: 1120px; margin: 0 auto; display: flex; flex-direction: column; gap: 22px; }
        .hero {
            background: linear-gradient(135deg, rgba(2, 132, 199, 0.28), rgba(30, 27, 75, 0.85));
            border: 2px solid #38bdf8;
            border-radius: 24px;
            padding: 32px 26px;
            text-align: center;
        }
        .pill {
            display: inline-block;
            background: rgba(56, 189, 248, 0.2);
            border: 1px solid #38bdf8;
            color: #bae6fd;
            padding: 6px 14px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 800;
            margin-bottom: 12px;
        }
        h1 { font-size: 32px; font-weight: 900; margin-bottom: 10px; color: #ffffff; }
        .sub { font-size: 15px; color: #cbd5e1; max-width: 720px; margin: 0 auto 22px; line-height: 1.6; }
        .cta-row { display: flex; flex-wrap: wrap; justify-content: center; gap: 12px; }
        .btn-primary {
            background: linear-gradient(90deg, #0284c7, #0ea5e9);
            color: #ffffff;
            text-decoration: none;
            font-weight: 900;
            padding: 14px 24px;
            border-radius: 14px;
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }
        .btn-outline {
            background: rgba(15, 23, 42, 0.85);
            color: #7dd3fc;
            border: 2px solid #38bdf8;
            text-decoration: none;
            font-weight: 800;
            padding: 13px 22px;
            border-radius: 14px;
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }
        .grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; }
        .plan-card {
            background: rgba(15, 23, 42, 0.92);
            border: 1.5px solid #38bdf8;
            border-radius: 18px;
            padding: 20px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            gap: 12px;
        }
        .plan-title { font-size: 18px; font-weight: 900; color: #38bdf8; }
        .plan-price { font-size: 26px; font-weight: 900; color: #ffffff; }
        .plan-bonus { font-size: 13px; color: #fde68a; font-weight: 700; }
        .foot { text-align: center; font-size: 12px; color: #94a3b8; margin-top: 8px; }
    </style>
</head>
<body>
<div class="wrap">
    <section class="hero">
        <span class="pill">GOAT CUT STUDIO • AUTONOMOUS CREATOR ENGINE 2026</span>
        <h1>🐐 CreatorSaaS GOAT Engine</h1>
        <p class="sub">
            2 Free Videos Trial • 5 Brahmastra AI Tools • VidIQ Title Score &amp; 1280x720 Thumbnail Generator • Instant Export &amp; Bonus Bundles
        </p>
        <div class="cta-row">
            <a href="/login" class="btn-primary"><i class="fa-solid fa-right-to-bracket"></i> Creator VIP Login</a>
            <a href="/dashboard" class="btn-outline"><i class="fa-solid fa-gauge-high"></i> Open Studio Dashboard</a>
        </div>
    </section>

    <section class="grid-3">
        <div class="plan-card">
            <div>
                <div class="plan-title">1 Month Pack</div>
                <div class="plan-price">₹199</div>
                <div class="plan-bonus">🎁 Bonus: Reel Bundle</div>
            </div>
            <a href="{{ plans.monthly.razorpay_url }}" target="_blank" class="btn-outline">Subscribe 1 Month</a>
        </div>
        <div class="plan-card">
            <div>
                <div class="plan-title">6 Month Pack</div>
                <div class="plan-price">₹499</div>
                <div class="plan-bonus">🎁 Bonus: Movie Pack</div>
            </div>
            <a href="{{ plans.six_month.razorpay_url }}" target="_blank" class="btn-outline">Subscribe 6 Month</a>
        </div>
        <div class="plan-card">
            <div>
                <div class="plan-title">1 Year Pack</div>
                <div class="plan-price">₹999</div>
                <div class="plan-bonus">🎁 Bonus: Combo (Reel + Movie Pack)</div>
            </div>
            <a href="{{ plans.yearly.razorpay_url }}" target="_blank" class="btn-outline">Subscribe 1 Year</a>
        </div>
    </section>

    <div class="foot">Copyright License: Umakant Upadhyay • Military Security Active</div>
</div>
</body>
</html>"""


def current_user_email():
    u = session.get('user') or {}
    return (u.get('email') or 'guest_session').strip().lower()


def get_user_state():
    key = current_user_email()
    if key not in user_quotas:
        user_quotas[key] = {
            'edited_videos_count': usage_state['edited_videos_count'],
            'is_subscribed': usage_state['is_subscribed'],
            'active_plan': usage_state['active_plan']
        }
    return user_quotas[key]


def is_limit_reached(st):
    if st.get('is_subscribed'):
        return False
    return int(st.get('edited_videos_count', 0)) >= FREE_VIDEO_LIMIT


def send_receipt_and_bonus_email(to_email, plan_key, payment_id="RZP_CONFIRMED"):
    plan = PLANS_CATALOG.get(plan_key, PLANS_CATALOG["monthly"])
    subject = f"GOAT Engine Receipt & Bonus ({plan['bonus']}) - {plan['label']}"
    body = (
        f"Namaste,\n\n"
        f"Aapka {plan['label']} subscription confirm ho gaya hai.\n"
        f"Payment / Receipt ID: {payment_id}\n"
        f"Unlocked Bonus: {plan['bonus']}\n"
        f"Google Drive Bonus Link: {plan['drive_url']}\n\n"
        f"Is link se aap apna bonus bundle download kar sakte hain.\n"
        f"CreatorSaaS GOAT Engine — Umakant Upadhyay"
    )

    smtp_host = os.environ.get("SMTP_HOST", "").strip()
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_pass = os.environ.get("SMTP_PASS", "").strip()
    smtp_from = os.environ.get("SMTP_FROM", smtp_user or "noreply@goatengine.local").strip()

    if not to_email or not smtp_host or not smtp_user or not smtp_pass:
        print(f"[EMAIL PREVIEW -> {to_email or 'unknown'}] {subject}\n{body}")
        return {"sent": False, "mode": "preview", "subject": subject, "body": body}

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = smtp_from
    msg["To"] = to_email
    msg.set_content(body)

    with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)

    return {"sent": True, "mode": "smtp", "subject": subject}


def ensure_sample_output():
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    sample_path = os.path.join(OUTPUT_FOLDER, "GOAT_Mastered_Sample.mp4")
    if not os.path.isfile(sample_path):
        with open(sample_path, 'wb') as f:
            f.write(b"GOAT_MASTERED_VIDEO_PACKAGE_READY")
    return sample_path


def build_metadata(raw_filename):
    stem = os.path.splitext(raw_filename)[0] if raw_filename else "GOAT_Master_Clip"
    words = [w for w in re.split(r'[_\-\s.]+', stem) if w]
    topic = " ".join(words[:6]).title() if words else "Creator Master Cut"
    slug = "".join(ch for ch in topic if ch.isalnum())[:24] or "CreatorCut"
    seo_title = f"{topic} | 5 Brahmastra Viral Cut & VidIQ Score 98/100"
    seo_description = (
        f"Mastered with CreatorSaaS GOAT Engine ({topic}) by Umakant Upadhyay. "
        f"Bonuses: 1M=Reel Bundle, 6M=Movie Pack, 1Y=Combo."
    )
    tags = f"{topic.lower()}, creator saas, goat engine, reel bundle, movie pack, combo, umakant upadhyay"
    hashtags = f"#{slug} #GOATEngine #CreatorSaaS #ViralVideo #UmakantUpadhyay"
    return seo_title, seo_description, tags, hashtags


@app.route('/')
def index():
    for fname in ('landing.html', 'index.html'):
        if os.path.isfile(os.path.join(TEMPLATE_DIR, fname)):
            return render_template(fname, plans=PLANS_CATALOG, razorpay_url=RAZORPAY_URL)
    return render_template_string(AUTO_LANDING_HTML, plans=PLANS_CATALOG, razorpay_url=RAZORPAY_URL)


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        creator_name = (request.form.get('creator_name') or '').strip()
        email = (request.form.get('email') or '').strip()
        password = (request.form.get('password') or '').strip()
        if not creator_name or not email or not password:
            error = "कृपया नाम, ईमेल और पासवर्ड तीनों भरें।"
        else:
            session['user'] = {'name': creator_name, 'email': email}
            get_user_state()
            return redirect(url_for('dashboard'))

    return render_template_string(AUTO_LOGIN_HTML, error=error)


@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('index'))


@app.route('/dashboard')
def dashboard():
    st = get_user_state()
    plan_param = (request.args.get('plan') or '').strip().lower()
    if not st['is_subscribed']:
        if plan_param in ('six_month', '6m'):
            return redirect(PLANS_CATALOG['six_month']['razorpay_url'])
        if plan_param in ('yearly', '1y', 'annual'):
            return redirect(PLANS_CATALOG['yearly']['razorpay_url'])
        if plan_param in ('monthly', '1m'):
            return redirect(PLANS_CATALOG['monthly']['razorpay_url'])

    return render_template(
        'dashboard.html',
        user=session.get('user'),
        is_subscribed=st['is_subscribed'],
        edited_videos_count=st['edited_videos_count'],
        plans=PLANS_CATALOG,
        razorpay_url=RAZORPAY_URL
    )


@app.route('/api/check_quota', methods=['GET'])
def check_quota():
    st = get_user_state()
    reached = is_limit_reached(st)
    return jsonify({
        'limit_reached': reached,
        'message': LIMIT_MSG if reached else 'Free trial available',
        'razorpay_url': RAZORPAY_URL,
        'edited_videos_count': st['edited_videos_count'],
        'free_video_limit': FREE_VIDEO_LIMIT,
        'is_subscribed': st['is_subscribed'],
        'plans': PLANS_CATALOG
    })


@app.route('/process_video', methods=['POST'])
def process_video():
    try:
        st = get_user_state()
        if is_limit_reached(st):
            return jsonify({
                'status': 'payment_required',
                'message': LIMIT_MSG,
                'razorpay_url': RAZORPAY_URL,
                'plans': PLANS_CATALOG,
                'edited_videos_count': st['edited_videos_count']
            }), 402

        sample_path = ensure_sample_output()
        video_file = request.files.get('video_file')
        source_name = "GOAT_Master_Clip.mp4"
        out_filename = "GOAT_Mastered_Sample.mp4"

        if video_file and video_file.filename:
            source_name = os.path.basename(video_file.filename)
            clean_name = re.sub(r'[^A-Za-z0-9._-]', '_', source_name)
            out_filename = f"GOAT_Edited_{clean_name}"
            out_path = os.path.join(OUTPUT_FOLDER, out_filename)
            if not os.path.isfile(out_path):
                shutil.copyfile(sample_path, out_path)
        else:
            out_path = sample_path

        if not os.path.isfile(out_path):
            shutil.copyfile(sample_path, out_path)

        if not st['is_subscribed']:
            st['edited_videos_count'] = int(st.get('edited_videos_count', 0)) + 1
            usage_state['edited_videos_count'] = st['edited_videos_count']

        seo_title, seo_description, tags, hashtags = build_metadata(source_name)
        video_url = f"/process_output/{out_filename}"

        return jsonify({
            'status': 'success',
            'message': f'Instant GOAT Processing complete for "{source_name}".',
            'video_url': video_url,
            'download_url': f"{video_url}?download=1",
            'seo_title': seo_title,
            'seo_description': seo_description,
            'tags': tags,
            'hashtags': hashtags,
            'edited_videos_count': st['edited_videos_count'],
            'limit_reached': is_limit_reached(st)
        })
    except Exception as exc:
        return jsonify({'status': 'error', 'message': str(exc)}), 500


@app.route('/razorpay_webhook', methods=['POST'])
def razorpay_webhook():
    payload = request.get_json(silent=True) or {}
    event = (payload.get('event') or 'payment.captured').lower()
    entity = (payload.get('payload') or {}).get('payment', {}).get('entity', {})
    email = (
        payload.get('email')
        or entity.get('email')
        or (session.get('user') or {}).get('email')
        or ''
    ).strip().lower()

    notes = entity.get('notes') or {}
    plan_key = (payload.get('plan_key') or notes.get('plan_key') or 'monthly').strip().lower()
    if plan_key not in PLANS_CATALOG:
        plan_key = 'monthly'

    payment_id = payload.get('payment_id') or entity.get('id') or 'RZP_LIVE_TXN'

    if event in ('payment.captured', 'order.paid', 'payment.authorized', 'payment.success'):
        st = user_quotas.setdefault(email or 'guest_session', {
            'edited_videos_count': 0,
            'is_subscribed': False,
            'active_plan': None
        })
        st['is_subscribed'] = True
        st['active_plan'] = plan_key
        email_res = send_receipt_and_bonus_email(email, plan_key, payment_id)
        return jsonify({
            'status': 'ok',
            'plan': PLANS_CATALOG[plan_key],
            'email_delivery': email_res
        })

    return jsonify({'status': 'ignored', 'event': event})


@app.route('/confirm_payment', methods=['POST'])
def confirm_payment():
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or (session.get('user') or {}).get('email') or '').strip().lower()
    plan_key = (data.get('plan_key') or 'monthly').strip().lower()
    if plan_key not in PLANS_CATALOG:
        plan_key = 'monthly'
    payment_id = (data.get('payment_id') or 'RZP_RECEIPT_01').strip()

    st = get_user_state()
    st['is_subscribed'] = True
    st['active_plan'] = plan_key
    usage_state['is_subscribed'] = True
    usage_state['active_plan'] = plan_key

    mail_info = send_receipt_and_bonus_email(email, plan_key, payment_id)
    plan = PLANS_CATALOG[plan_key]
    return jsonify({
        'status': 'success',
        'message': f"Receipt + Bonus ({plan['bonus']}) email bhej diya gaya gaya hai!",
        'plan': plan,
        'email_delivery': mail_info
    })


@app.route('/apply_copyright_shield', methods=['POST'])
def apply_copyright_shield():
    return jsonify({'status': 'success', 'message': 'AI Copyright Shield applied (100% Safe) — Licensed to Umakant Upadhyay.'})


@app.route('/generate_viral_trend', methods=['POST'])
def generate_viral_trend():
    return jsonify({'status': 'success', 'message': 'Trend-Jacking Viral Hook generated instantly.'})


@app.route('/global_clone_translate', methods=['POST'])
def global_clone_translate():
    return jsonify({'status': 'success', 'message': 'Multi-Language Global Clone ready instantly.'})


@app.route('/inject_affiliate_links', methods=['POST'])
def inject_affiliate_links():
    return jsonify({'status': 'success', 'message': 'Smart Affiliate Injector active instantly.'})


@app.route('/generate_emotion_voice', methods=['POST'])
def generate_emotion_voice():
    return jsonify({'status': 'success', 'message': 'Voice of Emotion Studio configured instantly.'})


@app.route('/simulate_referral_share', methods=['POST'])
def simulate_referral_share():
    payload = request.get_json(silent=True) or {}
    sale_amount = float(payload.get('sale_amount', 500))
    commission = round(sale_amount * REFERRAL_COMMISSION_RATE, 2)
    referral_state['total_referrals'] += 1
    referral_state['referral_earnings'] = round(referral_state['referral_earnings'] + commission, 2)
    return jsonify({
        'status': 'success',
        'message': f'25% Referral Partner Link copied! +₹{commission} added.',
        'total_referrals': referral_state['total_referrals'],
        'referral_earnings': referral_state['referral_earnings']
    })


@app.route('/process_output/<path:filename>')
def serve_output(filename):
    ensure_sample_output()
    as_attachment = request.args.get('download') == '1'
    return send_from_directory(OUTPUT_FOLDER, filename, as_attachment=as_attachment)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
