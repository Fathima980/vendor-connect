import os
import re
import sqlite3
from datetime import datetime, date, timedelta
from flask import Flask, render_template, request, session, redirect, url_for, flash, abort, jsonify, send_from_directory
import json
import time
import threading
import urllib.request
from collections import Counter

UI = {
    'en': {'find': 'Find', 'bookings': 'Bookings', 'profile': 'Profile', 'home': 'Home', 'requests': 'Requests', 'hours': 'My hours',
           'logout': 'Log out', 'edit': 'Edit my profile', 'status': 'Are you taking jobs today?', 'earnings': 'Your earnings',
           'earned_today': 'Earned today', 'earned_month': 'Earned this month', 'how': 'How you are doing',
           'jobs_total': 'Jobs finished in total', 'jobs_month': 'Jobs finished this month', 'assistant': 'Your business assistant',
           'alerts': 'Job alerts', 'alerts_on': 'On this phone', 'alerts_off': 'Off on this phone', 'near': 'Services near you',
           'comments': 'What customers say', 'choose': 'Choose a language'},
    'hi': {'find': 'खोजें', 'bookings': 'बुकिंग', 'profile': 'प्रोफ़ाइल', 'home': 'होम', 'requests': 'अनुरोध', 'hours': 'मेरे घंटे',
           'logout': 'लॉग आउट', 'edit': 'मेरी प्रोफ़ाइल बदलें', 'status': 'क्या आज आप काम ले रहे हैं?', 'earnings': 'आपकी कमाई',
           'earned_today': 'आज की कमाई', 'earned_month': 'इस महीने की कमाई', 'how': 'आपका काम कैसा चल रहा है',
           'jobs_total': 'कुल पूरे किए गए काम', 'jobs_month': 'इस महीने पूरे किए काम', 'assistant': 'आपका बिज़नेस सहायक',
           'alerts': 'काम की सूचनाएँ', 'alerts_on': 'इस फ़ोन पर चालू', 'alerts_off': 'इस फ़ोन पर बंद', 'near': 'आपके आस-पास की सेवाएँ',
           'comments': 'ग्राहक क्या कहते हैं', 'choose': 'भाषा चुनें'},
    'kn': {'find': 'ಹುಡುಕಿ', 'bookings': 'ಬುಕಿಂಗ್‌ಗಳು', 'profile': 'ಪ್ರೊಫೈಲ್', 'home': 'ಮುಖಪುಟ', 'requests': 'ವಿನಂತಿಗಳು', 'hours': 'ನನ್ನ ಸಮಯ',
           'logout': 'ಲಾಗ್ ಔಟ್', 'edit': 'ನನ್ನ ಪ್ರೊಫೈಲ್ ಬದಲಿಸಿ', 'status': 'ಇಂದು ಕೆಲಸ ತೆಗೆದುಕೊಳ್ಳುತ್ತೀರಾ?', 'earnings': 'ನಿಮ್ಮ ಗಳಿಕೆ',
           'earned_today': 'ಇಂದಿನ ಗಳಿಕೆ', 'earned_month': 'ಈ ತಿಂಗಳ ಗಳಿಕೆ', 'how': 'ನಿಮ್ಮ ಕೆಲಸದ ಸ್ಥಿತಿ',
           'jobs_total': 'ಒಟ್ಟು ಪೂರ್ಣಗೊಂಡ ಕೆಲಸ', 'jobs_month': 'ಈ ತಿಂಗಳು ಪೂರ್ಣಗೊಂಡ ಕೆಲಸ', 'assistant': 'ನಿಮ್ಮ ವ್ಯವಹಾರ ಸಹಾಯಕ',
           'alerts': 'ಕೆಲಸ ಸೂಚನೆಗಳು', 'alerts_on': 'ಈ ಫೋನ್‌ನಲ್ಲಿ ಆನ್', 'alerts_off': 'ಈ ಫೋನ್‌ನಲ್ಲಿ ಆಫ್', 'near': 'ನಿಮ್ಮ ಹತ್ತಿರದ ಸೇವೆಗಳು',
           'comments': 'ಗ್ರಾಹಕರ ಅಭಿಪ್ರಾಯಗಳು', 'choose': 'ಭಾಷೆ ಆಯ್ಕೆ ಮಾಡಿ'},
}

EXTRA_UI = {
    'en': {'st': {'Free': 'Free', 'Busy': 'Busy', 'Later': 'Later'},
           'free_txt': 'Free: customers can book you now.', 'busy_txt': 'Busy: you are working. New bookings are paused.',
           'later_txt': 'Later: you are off for now. New bookings are paused.',
           'alerts_desc': 'Turn on to hear a sound and have each new request read to you.',
           'alerts_desc_on': 'Alerts are on for this phone. You will hear a sound and each new request will be read to you.',
           'last7': 'Last 7 days', 'last7_note': 'Each bar is the number of jobs you finished that day.',
           'rating_head': 'Your rating', 'turn_on': 'Turn on',
           'wd': {'Sun': 'Sun', 'Mon': 'Mon', 'Tue': 'Tue', 'Wed': 'Wed', 'Thu': 'Thu', 'Fri': 'Fri', 'Sat': 'Sat'}},
    'hi': {'st': {'Free': 'खाली', 'Busy': 'व्यस्त', 'Later': 'बाद में'},
           'free_txt': 'Free (खाली): ग्राहक अभी आपको बुक कर सकते हैं।', 'busy_txt': 'Busy (व्यस्त): आप काम पर हैं। नई बुकिंग रुकी हैं।',
           'later_txt': 'Later (बाद में): आप अभी उपलब्ध नहीं हैं। नई बुकिंग रुकी हैं।',
           'alerts_desc': 'चालू करें ताकि हर नए अनुरोध पर आवाज़ सुनाई दे और वह आपको पढ़कर सुनाया जाए।',
           'alerts_desc_on': 'इस फ़ोन पर अलर्ट चालू हैं। हर नए अनुरोध पर आवाज़ आएगी और वह पढ़कर सुनाया जाएगा।',
           'last7': 'पिछले 7 दिन', 'last7_note': 'हर बार उस दिन आपके पूरे किए गए कामों की संख्या है।',
           'rating_head': 'आपकी रेटिंग', 'turn_on': 'चालू करें',
           'wd': {'Sun': 'रवि', 'Mon': 'सोम', 'Tue': 'मंगल', 'Wed': 'बुध', 'Thu': 'गुरु', 'Fri': 'शुक्र', 'Sat': 'शनि'}},
    'kn': {'st': {'Free': 'ಲಭ್ಯ', 'Busy': 'ಬ್ಯುಸಿ', 'Later': 'ನಂತರ'},
           'free_txt': 'Free (ಲಭ್ಯ): ಗ್ರಾಹಕರು ಈಗಲೇ ನಿಮ್ಮನ್ನು ಬುಕ್ ಮಾಡಬಹುದು.', 'busy_txt': 'Busy (ಬ್ಯುಸಿ): ನೀವು ಕೆಲಸದಲ್ಲಿದ್ದೀರಿ. ಹೊಸ ಬುಕಿಂಗ್‌ಗಳು ನಿಲ್ಲಿಸಲಾಗಿದೆ.',
           'later_txt': 'Later (ನಂತರ): ನೀವು ಈಗ ಲಭ್ಯವಿಲ್ಲ. ಹೊಸ ಬುಕಿಂಗ್‌ಗಳು ನಿಲ್ಲಿಸಲಾಗಿದೆ.',
           'alerts_desc': 'ಪ್ರತಿ ಹೊಸ ವಿನಂತಿಗೆ ಶಬ್ದ ಕೇಳಲು ಮತ್ತು ಓದಿ ಹೇಳಲು ಆನ್ ಮಾಡಿ.',
           'alerts_desc_on': 'ಈ ಫೋನ್‌ನಲ್ಲಿ ಎಚ್ಚರಿಕೆಗಳು ಆನ್ ಆಗಿವೆ. ಪ್ರತಿ ಹೊಸ ವಿನಂತಿಗೆ ಶಬ್ದ ಕೇಳಿಸುತ್ತದೆ ಮತ್ತು ಓದಿ ಹೇಳಲಾಗುತ್ತದೆ.',
           'last7': 'ಕಳೆದ 7 ದಿನಗಳು', 'last7_note': 'ಪ್ರತಿ ಬಾರ್ ಆ ದಿನ ನೀವು ಪೂರ್ಣಗೊಳಿಸಿದ ಕೆಲಸಗಳ ಸಂಖ್ಯೆ.',
           'rating_head': 'ನಿಮ್ಮ ರೇಟಿಂಗ್', 'turn_on': 'ಆನ್ ಮಾಡಿ',
           'wd': {'Sun': 'ರವಿ', 'Mon': 'ಸೋಮ', 'Tue': 'ಮಂಗಳ', 'Wed': 'ಬುಧ', 'Thu': 'ಗುರು', 'Fri': 'ಶುಕ್ರ', 'Sat': 'ಶನಿ'}},
}
for _code in ('en', 'hi', 'kn'):
    UI[_code].update(EXTRA_UI[_code])

SERVICE_BLURB = {'Plumber': 'fixes taps, pipes and drains', 'Electrician': 'handles wiring, fans and power problems',
    'Carpenter': 'repairs doors, windows and furniture', 'AC Mechanic': 'services and repairs air conditioners',
    'Cleaner': 'cleans homes and offices', 'Appliance Repair': 'repairs fridges, washing machines and microwaves'}


BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, 'vendor_connect.db')

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-me-before-going-live')

SERVICES = ['Plumber', 'Electrician', 'Carpenter', 'AC Mechanic', 'Cleaner', 'Appliance Repair']
ICONS = {'Plumber': '🔧', 'Electrician': '⚡', 'Carpenter': '🪚', 'AC Mechanic': '❄️', 'Cleaner': '🧹', 'Appliance Repair': '🧺'}
AREAS = {
    'Vijayanagar': (12.3295, 76.5985), 'Gokulam': (12.3125, 76.6425), 'Kuvempunagar': (12.3095, 76.6215),
    'Saraswathipuram': (12.3118, 76.6105), 'Hebbal': (12.3250, 76.6130), 'Yadavagiri': (12.2960, 76.6280),
    'Lakshmipuram': (12.2980, 76.6420), 'Bogadi': (12.2750, 76.6080),
}
LANGUAGES = ['English', 'Hindi', 'Kannada']
VOICE_LANGS = {'English': 'en-IN', 'Hindi': 'hi-IN', 'Kannada': 'kn-IN'}
HOURS = list(range(9, 22))
PROBLEMS = {
    'Plumber': ['Tap leaking', 'Blocked drain', 'Pipe burst', 'Water tank problem', 'Toilet flush issue', 'Geyser not working'],
    'Electrician': ['Power cut', 'Fan not working', 'Wiring problem', 'Lights not working', 'Switchboard sparking', 'UPS not working', 'Inverter problem'],
    'Carpenter': ['Door repair', 'Window repair', 'Furniture repair', 'Lock change', 'Cupboard fixing'],
    'AC Mechanic': ['AC not cooling', 'AC leaking water', 'AC making noise', 'AC servicing', 'AC not switching on'],
    'Cleaner': ['Deep cleaning', 'House cleaning', 'Kitchen cleaning', 'Bathroom cleaning', 'Sofa cleaning'],
    'Appliance Repair': ['Fridge not cooling', 'Washing machine not spinning', 'Microwave not heating', 'Mixer grinder repair', 'Water purifier issue'],
}
SEARCH_WORDS = {
    'Plumber': ['plumb', 'tap', 'pipe', 'drain', 'water', 'toilet', 'leak', 'geyser'],
    'Electrician': ['electric', 'power', 'fan', 'wire', 'wiring', 'light', 'switch', 'inverter', 'ups', 'socket'],
    'Carpenter': ['carpent', 'door', 'window', 'furniture', 'lock', 'cupboard', 'wood'],
    'AC Mechanic': ['ac', 'aircon', 'air con', 'air condition'],
    'Cleaner': ['clean', 'dust', 'sofa', 'house', 'kitchen', 'bathroom'],
    'Appliance Repair': ['appliance', 'fridge', 'refrigerator', 'washing', 'washer', 'microwave', 'mixer', 'purifier', 'machine'],
}
VENDOR_STATUSES = ['Free', 'Busy', 'Later']
BLOCKING = ('accepted', 'quoted', 'confirmed', 'in_progress')
STATUS_TEXT = {
    'requested': 'Waiting for vendor', 'accepted': 'Accepted', 'quoted': 'Quote ready',
    'rejected_quote': 'Quote declined', 'confirmed': 'Confirmed', 'in_progress': 'In progress',
    'completed': 'Completed', 'declined': 'Not available', 'cancelled': 'Cancelled',
}


# ---------- DATABASE ----------

def db():
    conn = sqlite3.connect(DB, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA busy_timeout = 30000')
    return conn


def init_db():
    conn = db()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS vendors (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, phone TEXT NOT NULL UNIQUE,
            area TEXT NOT NULL, languages TEXT DEFAULT 'English', voice_lang TEXT DEFAULT 'en-IN',
            status TEXT DEFAULT 'Free', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS vendor_services (
            vendor_id INTEGER NOT NULL, service TEXT NOT NULL, PRIMARY KEY (vendor_id, service));
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, phone TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL, area TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS slots (
            vendor_id INTEGER NOT NULL, slot_date TEXT NOT NULL, hour INTEGER NOT NULL,
            available INTEGER DEFAULT 1, PRIMARY KEY (vendor_id, slot_date, hour));
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT, vendor_id INTEGER NOT NULL, customer_id INTEGER NOT NULL,
            service TEXT NOT NULL, problem TEXT NOT NULL, address TEXT NOT NULL, slot_date TEXT NOT NULL,
            hour INTEGER NOT NULL, status TEXT DEFAULT 'requested', note TEXT DEFAULT '',
            quote_amount INTEGER, quote_note TEXT DEFAULT '', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            started_at TEXT, finished_at TEXT, minutes INTEGER);
        CREATE TABLE IF NOT EXISTS alerts (request_id INTEGER PRIMARY KEY, count INTEGER DEFAULT 0, last_at REAL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS push_subs (id INTEGER PRIMARY KEY AUTOINCREMENT, vendor_id INTEGER NOT NULL, sub TEXT NOT NULL UNIQUE);
        CREATE TABLE IF NOT EXISTS ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT, request_id INTEGER UNIQUE NOT NULL, vendor_id INTEGER NOT NULL,
            stars INTEGER NOT NULL, comment TEXT DEFAULT '', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    ''')
    migrate(conn)
    if conn.execute('SELECT COUNT(*) FROM vendors').fetchone()[0] == 0:
        seed_demo(conn)
    ensure_slots(conn)
    conn.commit()
    conn.close()


def migrate(conn):
    wanted = {'vendors': [('photo', 'TEXT'), ('place', 'TEXT'), ('lat', 'REAL'), ('lng', 'REAL')],
              'customers': [('place', 'TEXT'), ('lat', 'REAL'), ('lng', 'REAL'), ('address_note', 'TEXT')]}
    for table, cols in wanted.items():
        have = [r[1] for r in conn.execute('PRAGMA table_info(%s)' % table).fetchall()]
        for name, kind in cols:
            if name not in have:
                conn.execute('ALTER TABLE %s ADD COLUMN %s %s' % (table, name, kind))


def seed_demo(conn):
    import random
    rng = random.Random(7)
    vendors = [
        ('Raj Kumar', '9876543210', 'Vijayanagar', 'English,Hindi', ['Plumber']),
        ('Imran Khan', '9944332211', 'Lakshmipuram', 'English,Hindi', ['Plumber']),
        ('Deepak Joshi', '9911003344', 'Hebbal', 'English', ['Plumber']),
        ('Amit Patel', '8765432109', 'Gokulam', 'English,Hindi,Kannada', ['Electrician']),
        ('Kiran Gowda', '9933221100', 'Bogadi', 'English,Kannada', ['Electrician']),
        ('Sunil Reddy', '9900112233', 'Kuvempunagar', 'English,Hindi', ['Electrician']),
        ('Suresh Gowda', '9988776655', 'Hebbal', 'English,Kannada', ['Carpenter']),
        ('Manjunath S', '9877665544', 'Yadavagiri', 'English,Kannada', ['Carpenter']),
        ('Prakash Rao', '9866554433', 'Saraswathipuram', 'English,Hindi', ['Carpenter']),
        ('Mohan Kumar', '9955443322', 'Kuvempunagar', 'English,Kannada', ['AC Mechanic']),
        ('Nagaraj V', '9845121212', 'Vijayanagar', 'English,Hindi', ['AC Mechanic']),
        ('Vinod Shetty', '9812343434', 'Gokulam', 'English', ['AC Mechanic']),
        ('Lakshmi Rao', '9911223344', 'Saraswathipuram', 'English,Kannada', ['Cleaner']),
        ('Shobha N', '9822334455', 'Bogadi', 'English,Kannada', ['Cleaner']),
        ('Geetha Iyer', '9833445566', 'Lakshmipuram', 'English,Hindi', ['Cleaner']),
        ('Ravi Shetty', '9922110099', 'Yadavagiri', 'English,Hindi,Kannada', ['Appliance Repair']),
        ('Farhan Ahmed', '9808090909', 'Hebbal', 'English,Hindi', ['Appliance Repair']),
        ('Naveen Kumar', '9797979797', 'Kuvempunagar', 'English,Kannada', ['Appliance Repair']),
    ]
    for i, (name, phone, area, langs, services) in enumerate(vendors, start=1):
        conn.execute('INSERT INTO vendors (id, name, phone, area, languages, voice_lang, status, place) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                     (i, name, phone, area, langs, 'en-IN', 'Free', area + ', Mysuru'))
        for sv in services:
            conn.execute('INSERT INTO vendor_services (vendor_id, service) VALUES (?, ?)', (i, sv))
    customers = [
        ('Anita Rao', '9000011111', 'anita@example.com', 'Vijayanagar'),
        ('Kiran Shah', '9000022222', 'kiran.s@example.com', 'Vijayanagar'),
        ('Meena Iyer', '9000033333', 'meena@example.com', 'Gokulam'),
        ('Ravi Menon', '9000044444', 'ravi.m@example.com', 'Hebbal'),
        ('Divya Nair', '9000055555', 'divya@example.com', 'Saraswathipuram'),
        ('Arjun Hegde', '9000066666', 'arjun@example.com', 'Kuvempunagar'),
        ('Priya Bhat', '9000077777', 'priya@example.com', 'Lakshmipuram'),
        ('Sanjay Pai', '9000088888', 'sanjay@example.com', 'Bogadi'),
    ]
    conn.executemany('INSERT INTO customers (name, phone, email, area) VALUES (?, ?, ?, ?)', customers)
    cust_ids = [r['id'] for r in conn.execute('SELECT id FROM customers ORDER BY id').fetchall()]
    comments = ['On time and very professional', 'Explained everything clearly', 'Neat and tidy work',
                'Fair price and quick job', 'Would book again', 'Polite and careful', 'Fixed it the same day',
                'Very reliable', 'Did a thorough job', 'Friendly and honest']
    today = date.today()
    for vid, (name, phone, area, langs, services) in enumerate(vendors, start=1):
        sv = services[0]
        for _ in range(rng.randint(2, 5)):
            ago = rng.randint(2, 40)
            d = (today - timedelta(days=ago)).isoformat()
            hour = rng.randint(9, 18)
            amount = rng.randrange(250, 1250, 50)
            minutes = rng.randint(30, 180)
            problem = rng.choice(PROBLEMS[sv])
            cid = rng.choice(cust_ids)
            cur = conn.execute(
                "INSERT INTO requests (vendor_id, customer_id, service, problem, address, slot_date, hour, status, "
                "quote_amount, quote_note, minutes, started_at, finished_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'completed', ?, '', ?, ?, ?)",
                (vid, cid, sv, problem, 'Sample address, Mysuru', d, hour, amount, minutes,
                 d + ' %02d:00:00' % hour, d + ' %02d:00:00' % (hour + 1)))
            stars = rng.choice([4, 5, 5, 5, 4, 3])
            conn.execute('INSERT INTO ratings (request_id, vendor_id, stars, comment) VALUES (?, ?, ?, ?)',
                         (cur.lastrowid, vid, stars, rng.choice(comments)))
    tomorrow = (today + timedelta(days=1)).isoformat()
    cur = conn.execute(
        "INSERT INTO requests (vendor_id, customer_id, service, problem, address, slot_date, hour, status) "
        "VALUES (1, ?, 'Plumber', 'Kitchen tap leaking since morning', '12 Temple Road, Vijayanagar', ?, 11, 'requested')",
        (cust_ids[0], tomorrow))
    conn.execute('INSERT INTO alerts (request_id, count, last_at) VALUES (?, 0, 0)', (cur.lastrowid,))


def next_days(n=7):
    today = date.today()
    return [(today + timedelta(days=i)).isoformat() for i in range(n)]


def ensure_slots(conn):
    for row in conn.execute('SELECT id FROM vendors').fetchall():
        for d in next_days():
            for h in HOURS:
                conn.execute('INSERT OR IGNORE INTO slots (vendor_id, slot_date, hour, available) VALUES (?, ?, ?, 1)',
                             (row['id'], d, h))


def hour_label(h):
    return '%d:00 %s' % (h if h <= 12 else h - 12, 'AM' if h < 12 else 'PM')


def day_label(d):
    return datetime.strptime(d, '%Y-%m-%d').strftime('%A, %d %B')


def when_label(d, h):
    return '%s, %s' % (day_label(d), hour_label(h))


def nearest_area(lat, lng):
    return min(AREAS, key=lambda a: (AREAS[a][0] - lat) ** 2 + (AREAS[a][1] - lng) ** 2)


def future_hours(d):
    """Start times that have not passed yet. Today only shows hours still ahead."""
    now = datetime.now()
    if d == date.today().isoformat():
        return [h for h in HOURS if h > now.hour]
    return list(HOURS)


def slot_open(conn, vid, d, h):
    row = conn.execute('SELECT available FROM slots WHERE vendor_id = ? AND slot_date = ? AND hour = ?', (vid, d, h)).fetchone()
    return bool(row and row['available'])


def slot_blocked(conn, vid, d, h, exclude_id=None):
    row = conn.execute(
        'SELECT COUNT(*) FROM requests WHERE vendor_id = ? AND slot_date = ? AND hour = ? '
        "AND status IN ('accepted','quoted','confirmed','in_progress') AND id != ?",
        (vid, d, h, exclude_id or -1)).fetchone()
    return row[0] > 0


def slot_available(conn, vid, d, h, exclude_id=None):
    return slot_open(conn, vid, d, h) and not slot_blocked(conn, vid, d, h, exclude_id) and h in future_hours(d)


def can_cancel(status, d, h):
    if status in ('requested', 'accepted', 'quoted', 'rejected_quote'):
        return True
    if status == 'confirmed':
        return datetime.now() <= datetime.strptime(d, '%Y-%m-%d').replace(hour=h) - timedelta(hours=2)
    return False


def vendor_rating(conn, vid):
    row = conn.execute('SELECT ROUND(AVG(stars), 1) AS avg, COUNT(*) AS n FROM ratings WHERE vendor_id = ?', (vid,)).fetchone()
    return row['avg'], row['n']


def vendor_services(conn, vid):
    return [r['service'] for r in conn.execute('SELECT service FROM vendor_services WHERE vendor_id = ? ORDER BY service', (vid,)).fetchall()]


def vendor_card(conn, v):
    avg, n = vendor_rating(conn, v['id'])
    return {'id': v['id'], 'name': v['name'], 'area': v['area'], 'languages': v['languages'].split(','),
            'status': v['status'], 'avg': avg, 'n': n, 'services': vendor_services(conn, v['id']),
            'initial': v['name'][0], 'tone': v['id'] % 4}


def current_vendor(conn):
    vid = session.get('vendor_id')
    return conn.execute('SELECT * FROM vendors WHERE id = ?', (vid,)).fetchone() if vid else None


def current_customer(conn):
    cid = session.get('customer_id')
    return conn.execute('SELECT * FROM customers WHERE id = ?', (cid,)).fetchone() if cid else None


def search_services(q):
    q = q.lower().strip()
    tokens = re.findall(r'[a-z/]+', q)
    found = []
    for service, words in SEARCH_WORDS.items():
        if service.lower() in q or any((w in q) if len(w) > 2 else (w in tokens) for w in words):
            found.append(service)
    return found


def vendor_home_stats(conn, vid):
    one = lambda sql, *a: conn.execute(sql, a).fetchone()[0]
    avg, n = vendor_rating(conn, vid)
    week = []
    for i in range(6, -1, -1):
        d = (date.today() - timedelta(days=i)).isoformat()
        week.append({'label': datetime.strptime(d, '%Y-%m-%d').strftime('%a'),
                     'count': one("SELECT COUNT(*) FROM requests WHERE vendor_id = ? AND status = 'completed' AND slot_date = ?", vid, d)})
    top = max([w['count'] for w in week] + [1])
    for w in week:
        w['pct'] = max(6, int(w['count'] / top * 100)) if w['count'] else 6
    busiest = conn.execute("SELECT hour FROM requests WHERE vendor_id = ? AND status = 'completed' GROUP BY hour "
                           "ORDER BY COUNT(*) DESC LIMIT 1", (vid,)).fetchone()
    return {
        'needs_action': one("SELECT COUNT(*) FROM requests WHERE vendor_id = ? AND status IN ('requested','accepted','rejected_quote')", vid),
        'quotes_waiting': one("SELECT COUNT(*) FROM requests WHERE vendor_id = ? AND status = 'quoted'", vid),
        'completed': one("SELECT COUNT(*) FROM requests WHERE vendor_id = ? AND status = 'completed'", vid),
        'month_money': one("SELECT COALESCE(SUM(quote_amount), 0) FROM requests WHERE vendor_id = ? AND status = 'completed' AND COALESCE(finished_at, slot_date) >= ?",
                           vid, date.today().replace(day=1).isoformat()),
        'avg': avg, 'n': n, 'week': week,
        'busiest': hour_label(busiest[0]) if busiest else None,
    }



def vendor_business(conn, vid):
    from collections import Counter
    today = date.today()
    rows = conn.execute("SELECT COALESCE(finished_at, slot_date) AS done_on, slot_date, hour, service, customer_id, quote_amount "
                        "FROM requests WHERE vendor_id = ? AND status = 'completed'", (vid,)).fetchall()
    week_start = (today - timedelta(days=6)).isoformat()
    month_start = today.replace(day=1).isoformat()
    cust = Counter(r['customer_id'] for r in rows)
    top_service = Counter(r['service'] for r in rows).most_common(1)
    top_day = Counter(datetime.strptime(r['slot_date'], '%Y-%m-%d').strftime('%A') for r in rows).most_common(1)
    avg, n = vendor_rating(conn, vid)
    return {
        'earned_today': sum((r['quote_amount'] or 0) for r in rows if r['done_on'][:10] == today.isoformat()),
        'earned_week': sum((r['quote_amount'] or 0) for r in rows if r['done_on'][:10] >= week_start),
        'jobs_month': sum(1 for r in rows if r['done_on'][:10] >= month_start),
        'repeat': sum(1 for k, cnt in cust.items() if cnt > 1),
        'customers': len(cust),
        'top_service': top_service[0][0] if top_service else None,
        'top_day': top_day[0][0] if top_day else None,
        'avg': avg, 'n': n,
    }

STRINGS = {
    'en': {'lang_name': 'English', 'vendor_title': 'Create your vendor profile', 'customer_title': 'Create your account',
           'step': 'Step', 'of': 'of', 'name': 'Full name', 'phone': 'Mobile number', 'email': 'Email',
           'services': 'What work do you do?', 'services_hint': 'Pick every service you offer.',
           'languages': 'Languages you speak', 'languages_hint': 'Tick every language you can talk to customers in.',
           'read_in': 'Read my requests aloud in', 'continue': 'Continue', 'back': 'Back', 'create': 'Create profile',
           'finish': 'Finish', 'loc_title': 'Share your location', 'loc_text': 'We use your location to show you to customers nearby. Your exact address is never shared, only your area.',
           'loc_text_customer': 'We use your location to show you vendors and services around you.',
           'use_loc': 'Use my location', 'loc_ok': 'Location shared', 'photo': 'Profile photo (optional)',
           'photo_hint': 'A clear photo helps customers trust you. JPG or PNG, under 2 MB.', 'already': 'Already have an account?',
           'login': 'Log in', 'new_here': 'New here?', 'show_help': 'Show help near you', 'allow_loc': 'Allow location'},
    'hi': {'lang_name': 'हिन्दी', 'vendor_title': 'अपनी वेंडर प्रोफ़ाइल बनाएँ', 'customer_title': 'अपना खाता बनाएँ',
           'step': 'चरण', 'of': 'में से', 'name': 'आपका पूरा नाम', 'phone': 'मोबाइल नंबर', 'email': 'ईमेल',
           'services': 'आप कौन सा काम करते हैं?', 'services_hint': 'आप जो सेवाएँ देते हैं, उन्हें चुनें।',
           'languages': 'आप जो भाषाएँ बोलते हैं', 'languages_hint': 'जिन भाषाओं में आप ग्राहकों से बात कर सकते हैं, उन्हें चुनें।',
           'read_in': 'मेरे अनुरोध किस भाषा में पढ़कर सुनाए जाएँ', 'continue': 'आगे बढ़ें', 'back': 'वापस', 'create': 'प्रोफ़ाइल बनाएँ',
           'finish': 'समाप्त करें', 'loc_title': 'अपनी लोकेशन साझा करें', 'loc_text': 'आपकी लोकेशन से हम आपको आस-पास के ग्राहकों को दिखाते हैं। आपका सटीक पता कभी साझा नहीं होता, केवल आपका इलाका।',
           'loc_text_customer': 'हम आपकी लोकेशन का इस्तेमाल आपके आस-पास के वेंडर और सेवाएँ दिखाने के लिए करते हैं।',
           'use_loc': 'मेरी लोकेशन इस्तेमाल करें', 'loc_ok': 'लोकेशन साझा हो गई', 'photo': 'प्रोफ़ाइल फ़ोटो (वैकल्पिक)',
           'photo_hint': 'साफ़ फ़ोटो से ग्राहकों का भरोसा बढ़ता है। JPG या PNG, 2 MB से कम।', 'already': 'पहले से खाता है?',
           'login': 'लॉग इन करें', 'new_here': 'नए हैं?', 'show_help': 'आस-पास की मदद देखें', 'allow_loc': 'लोकेशन की अनुमति दें'},
    'kn': {'lang_name': 'ಕನ್ನಡ', 'vendor_title': 'ನಿಮ್ಮ ವೆಂಡರ್ ಪ್ರೊಫೈಲ್ ರಚಿಸಿ', 'customer_title': 'ನಿಮ್ಮ ಖಾತೆ ರಚಿಸಿ',
           'step': 'ಹಂತ', 'of': 'ರಲ್ಲಿ', 'name': 'ಪೂರ್ಣ ಹೆಸರು', 'phone': 'ಮೊಬೈಲ್ ಸಂಖ್ಯೆ', 'email': 'ಇಮೇಲ್',
           'services': 'ನೀವು ಯಾವ ಕೆಲಸ ಮಾಡುತ್ತೀರಿ?', 'services_hint': 'ನೀವು ನೀಡುವ ಎಲ್ಲಾ ಸೇವೆಗಳನ್ನು ಆಯ್ಕೆ ಮಾಡಿ.',
           'languages': 'ನೀವು ಮಾತನಾಡುವ ಭಾಷೆಗಳು', 'languages_hint': 'ಗ್ರಾಹಕರೊಂದಿಗೆ ಮಾತನಾಡಬಹುದಾದ ಎಲ್ಲಾ ಭಾಷೆಗಳನ್ನು ಆಯ್ಕೆ ಮಾಡಿ.',
           'read_in': 'ನನ್ನ ವಿನಂತಿಗಳನ್ನು ಯಾವ ಭಾಷೆಯಲ್ಲಿ ಓದಿ ಹೇಳಬೇಕು', 'continue': 'ಮುಂದುವರಿಸಿ', 'back': 'ಹಿಂದೆ',
           'create': 'ಪ್ರೊಫೈಲ್ ರಚಿಸಿ', 'finish': 'ಮುಗಿಸಿ', 'loc_title': 'ನಿಮ್ಮ ಸ್ಥಳ ಹಂಚಿಕೊಳ್ಳಿ',
           'loc_text': 'ಹತ್ತಿರದ ಗ್ರಾಹಕರಿಗೆ ನಿಮ್ಮನ್ನು ತೋರಿಸಲು ನಿಮ್ಮ ಸ್ಥಳ ಬಳಸುತ್ತೇವೆ. ನಿಮ್ಮ ಸಂಪೂರ್ಣ ವಿಳಾಸ ಎಂದಿಗೂ ಹಂಚಿಕೊಳ್ಳುವುದಿಲ್ಲ, ಕೇವಲ ನಿಮ್ಮ ಪ್ರದೇಶ ಮಾತ್ರ.',
           'loc_text_customer': 'ನಿಮ್ಮ ಸುತ್ತಮುತ್ತಲಿನ ವೆಂಡರ್‌ಗಳು ಮತ್ತು ಸೇವೆಗಳನ್ನು ತೋರಿಸಲು ನಾವು ನಿಮ್ಮ ಸ್ಥಳವನ್ನು ಬಳಸುತ್ತೇವೆ.',
           'use_loc': 'ನನ್ನ ಸ್ಥಳ ಬಳಸಿ', 'loc_ok': 'ಸ್ಥಳ ಹಂಚಿಕೊಳ್ಳಲಾಗಿದೆ', 'photo': 'ಪ್ರೊಫೈಲ್ ಫೋಟೋ (ಐಚ್ಛಿಕ)',
           'photo_hint': 'ಸ್ಪಷ್ಟ ಫೋಟೋ ಗ್ರಾಹಕರ ನಂಬಿಕೆ ಹೆಚ್ಚಿಸುತ್ತದೆ. JPG ಅಥವಾ PNG, 2 MB ಗಿಂತ ಕಡಿಮೆ.',
           'already': 'ಈಗಾಗಲೇ ಖಾತೆ ಇದೆಯೇ?', 'login': 'ಲಾಗ್ ಇನ್', 'new_here': 'ಹೊಸಬರೇ?',
           'show_help': 'ಹತ್ತಿರದ ಸಹಾಯ ನೋಡಿ', 'allow_loc': 'ಸ್ಥಳಕ್ಕೆ ಅನುಮತಿ ನೀಡಿ'},
}


def pick_lang():
    if request.args.get('lang') in STRINGS:
        session['lang'] = request.args.get('lang')
    return session.get('lang', 'en')


def place_name(lat, lng, fallback):
    """Neighbourhood name for a point (OpenStreetMap). Falls back to the nearest Mysuru area."""
    try:
        url = 'https://nominatim.openstreetmap.org/reverse?format=json&zoom=18&lat=%s&lon=%s' % (lat, lng)
        req = urllib.request.Request(url, headers={'User-Agent': 'VendorConnect-student-project/1.0'})
        with urllib.request.urlopen(req, timeout=4) as resp:
            address = json.loads(resp.read().decode()).get('address', {})
        for key in ('neighbourhood', 'suburb', 'quarter', 'residential', 'hamlet', 'village', 'locality'):
            if address.get(key):
                road = address.get('road')
                house = address.get('house_number')
                if road and house:
                    return '%s %s, %s, Mysuru' % (house, road, address[key])
                if road:
                    return '%s, %s, Mysuru' % (road, address[key])
                return '%s, Mysuru' % address[key]
    except Exception:
        pass
    return '%s, Mysuru' % fallback


def save_photo(vid, upload):
    if not upload or not upload.filename:
        return None
    ext = os.path.splitext(upload.filename)[1].lower()
    if ext not in ('.jpg', '.jpeg', '.png'):
        return None
    data = upload.read(2 * 1024 * 1024 + 1)
    if len(data) > 2 * 1024 * 1024:
        return None
    folder = os.path.join(BASE, 'static', 'uploads')
    os.makedirs(folder, exist_ok=True)
    name = 'vendor_%d%s' % (vid, ext)
    with open(os.path.join(folder, name), 'wb') as fh:
        fh.write(data)
    return name


def save_place(conn, table, row_id, f, area):
    try:
        lat, lng = float(f.get('lat')), float(f.get('lng'))
    except (TypeError, ValueError):
        return
    conn.execute('UPDATE %s SET lat = ?, lng = ?, place = ? WHERE id = ?' % table,
                 (lat, lng, place_name(lat, lng, area), row_id))


SVC_LOCAL = {'hi': {'Plumber': 'प्लंबर', 'Electrician': 'इलेक्ट्रीशियन', 'Carpenter': 'बढ़ई', 'AC Mechanic': 'एसी मैकेनिक', 'Cleaner': 'सफ़ाई', 'Appliance Repair': 'उपकरण मरम्मत'},
             'kn': {'Plumber': 'ಪ್ಲಂಬರ್', 'Electrician': 'ಎಲೆಕ್ಟ್ರೀಷಿಯನ್', 'Carpenter': 'ಬಡಗಿ', 'AC Mechanic': 'ಎಸಿ ಮೆಕ್ಯಾನಿಕ್', 'Cleaner': 'ಸ್ವಚ್ಛತೆ', 'Appliance Repair': 'ಉಪಕರಣ ದುರಸ್ತಿ'}}
WD_FULL = {'en': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
           'hi': ['सोमवार', 'मंगलवार', 'बुधवार', 'गुरुवार', 'शुक्रवार', 'शनिवार', 'रविवार'],
           'kn': ['ಸೋಮವಾರ', 'ಮಂಗಳವಾರ', 'ಬುಧವಾರ', 'ಗುರುವಾರ', 'ಶುಕ್ರವಾರ', 'ಶನಿವಾರ', 'ಭಾನುವಾರ']}
WD_SHORT = {'en': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            'hi': ['सोम', 'मंगल', 'बुध', 'गुरु', 'शुक्र', 'शनि', 'रवि'],
            'kn': ['ಸೋಮ', 'ಮಂಗಳ', 'ಬುಧ', 'ಗುರು', 'ಶುಕ್ರ', 'ಶನಿ', 'ಭಾನು']}
MONTHS = {'en': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
          'hi': ['जन.', 'फ़र.', 'मार्च', 'अप्रै.', 'मई', 'जून', 'जुला.', 'अग.', 'सित.', 'अक्टू.', 'नव.', 'दिस.'],
          'kn': ['ಜನ', 'ಫೆಬ್ರ', 'ಮಾರ್ಚ್', 'ಏಪ್ರಿ', 'ಮೇ', 'ಜೂನ್', 'ಜುಲೈ', 'ಆಗ', 'ಸೆಪ್ಟೆಂ', 'ಅಕ್ಟೋ', 'ನವೆಂ', 'ಡಿಸೆಂ']}
INS = {
 'en': {'t_welcome': 'Welcome aboard', 't_peak': 'Peak time for your work', 't_open': 'Open hours this week',
        't_value': 'Average job value', 't_missed': 'Requests you missed', 't_next': 'Your next best move',
        't_weekly': 'Your week at a glance', 'welcome_txt': 'Keep your hours open. I will start sharing what I learn here as soon as your first requests come in.',
        'peak_txt': '{svc} requests are busiest on {day} around {hour}. Keep that time free.',
        'peak_few': 'I need at least five requests in Mysuru before I can spot a pattern. So far there are {n}.',
        'open_txt': 'You have {n} free hour(s) in the next 7 days that nobody has booked yet.', 'open_full': 'All your hours in the next 7 days are booked. Great work.',
        'value_txt': 'Your average job this month is ₹{avg}.', 'value_prev': ' Last month it was ₹{last}.', 'value_none': 'Finish your first job and I will show your average job value here.',
        'missed_txt': 'You declined {n} request(s) in the last 30 days. Replying faster could bring in about ₹{est}.', 'missed_none': 'You have not declined any requests in the last 30 days.',
        'next_busy': 'Reply to new requests within the hour. Quick replies win more jobs.', 'next_open': 'You have plenty of open hours. Ask your past customers to book you again to fill them.',
        'next_review': 'Ask every happy customer to leave a review. Ratings bring in new customers.',
        'weekly_jobs': 'Jobs this week', 'weekly_money': 'Earned this week', 'weekly_free': 'Free hours left', 'weekly_rating': 'Your rating',
        'tip_peak': 'Keep your tallest bars free for these customers.', 'tip_open': 'Open more hours on your busiest days to catch more requests.',
        'tip_value': 'Quote clearly and explain what is included to keep your average healthy.', 'tip_missed': 'Reply within the hour. Quick replies win more jobs.',
        'tip_default': 'Check this page each week. Small changes add up.', 'd_peak': '{svc} start times customers choose most across Mysuru. Taller bars mean busier times.',
        'd_open': 'Free hours you still have for each of the next 7 days. Hours already booked are not counted.', 'd_value': 'Average amount you earned per finished job, month by month.',
        'd_missed': 'Requests you declined, counted per week over the last month.', 'svc_default': 'your work', 'and': 'and',
        'tap': 'Tap to explore ›', 'hi_bubble': 'Hi {name}! Tap any card to see the details.', 'tip_label': 'Tip'},
 'hi': {'t_welcome': 'स्वागत है', 't_peak': 'आपके काम का सबसे व्यस्त समय', 't_open': 'इस हफ़्ते खाली घंटे',
        't_value': 'काम की औसत कमाई', 't_missed': 'जो अनुरोध आपने छोड़े', 't_next': 'आपका अगला बेहतर कदम',
        't_weekly': 'आपका हफ़्ता एक नज़र में', 'welcome_txt': 'अपने घंटे खुले रखें। जैसे ही आपके पहले अनुरोध आएँगे, मैं यहाँ सीखी हुई बातें बताना शुरू करूँगा।',
        'peak_txt': '{svc} के अनुरोध {day} को {hour} के आसपास सबसे ज़्यादा आते हैं। उस समय को खाली रखें।',
        'peak_few': 'पैटर्न पहचानने के लिए मुझे मैसूरु में कम से कम पाँच अनुरोध चाहिए। अभी {n} हैं।',
        'open_txt': 'अगले 7 दिनों में आपके {n} खाली घंटे हैं जिन्हें अभी किसी ने बुक नहीं किया।', 'open_full': 'अगले 7 दिनों के आपके सभी घंटे बुक हैं। शाबाश!',
        'value_txt': 'इस महीने आपके हर काम की औसत कमाई ₹{avg} है।', 'value_prev': ' पिछले महीने यह ₹{last} थी।', 'value_none': 'अपना पहला काम पूरा करें, फिर मैं यहाँ औसत कमाई दिखाऊँगा।',
        'missed_txt': 'पिछले 30 दिनों में आपने {n} अनुरोध ठुकराए। तेज़ जवाब देने से लगभग ₹{est} तक की कमाई हो सकती थी।', 'missed_none': 'पिछले 30 दिनों में आपने कोई अनुरोध नहीं ठुकराया।',
        'next_busy': 'नए अनुरोधों का एक घंटे के अंदर जवाब दें। तेज़ जवाब से ज़्यादा काम मिलते हैं।', 'next_open': 'आपके पास बहुत खाली समय है। पुराने ग्राहकों से दोबारा बुक करने को कहें।',
        'next_review': 'हर खुश ग्राहक से रिव्यू माँगें। अच्छी रेटिंग से नए ग्राहक आते हैं।',
        'weekly_jobs': 'इस हफ़्ते के काम', 'weekly_money': 'इस हफ़्ते की कमाई', 'weekly_free': 'बचे खाली घंटे', 'weekly_rating': 'आपकी रेटिंग',
        'tip_peak': 'अपने सबसे ऊँचे बार वाले समय ये ग्राहक के लिए खाली रखें।', 'tip_open': 'व्यस्त दिनों में और घंटे खोलें ताकि ज़्यादा अनुरोध मिलें।',
        'tip_value': 'कीमत साफ़ बताएँ और बताएँ कि क्या-क्या शामिल है, ताकि औसत कमाई बनी रहे।', 'tip_missed': 'एक घंटे के अंदर जवाब दें। तेज़ जवाब से ज़्यादा काम मिलते हैं।',
        'tip_default': 'हर हफ़्ते यह पेज देखें। छोटे बदलाव भी असर करते हैं।', 'd_peak': '{svc} के लिए मैसूरु में ग्राहक सबसे ज़्यादा जो समय चुनते हैं। ऊँचा बार मतलब ज़्यादा व्यस्त समय।',
        'd_open': 'अगले 7 दिनों के हर दिन के लिए आपके बचे खाली घंटे। जो घंटे बुक हो चुके हैं, वे नहीं गिने गए।', 'd_value': 'हर महीने, हर पूरे किए गए काम पर आपकी औसत कमाई।',
        'd_missed': 'पिछले एक महीने में हर हफ़्ते आपके ठुकराए गए अनुरोध।', 'svc_default': 'आपके काम', 'and': 'और',
        'tap': 'विवरण देखने के लिए टैप करें ›', 'hi_bubble': 'नमस्ते {name}! विवरण देखने के लिए कोई भी कार्ड टैप करें।', 'tip_label': 'सुझाव'},
 'kn': {'t_welcome': 'ಸ್ವಾಗತ', 't_peak': 'ನಿಮ್ಮ ಕೆಲಸದ ಅತ್ಯಂತ ಬ್ಯುಸಿ ಸಮಯ', 't_open': 'ಈ ವಾರದ ಖಾಲಿ ಗಂಟೆಗಳು',
        't_value': 'ಕೆಲಸದ ಸರಾಸರಿ ಗಳಿಕೆ', 't_missed': 'ನೀವು ತಪ್ಪಿಸಿದ ವಿನಂತಿಗಳು', 't_next': 'ನಿಮ್ಮ ಮುಂದಿನ ಉತ್ತಮ ಹೆಜ್ಜೆ',
        't_weekly': 'ಈ ವಾರದ ಒಂದು ನೋಟ', 'welcome_txt': 'ನಿಮ್ಮ ಗಂಟೆಗಳನ್ನು ತೆರೆದಿಡಿ. ನಿಮ್ಮ ಮೊದಲ ವಿನಂತಿ ಬಂದಾಗ ನಾನು ಇಲ್ಲಿ ಕಲಿತ ವಿಷಯಗಳನ್ನು ಹಂಚಿಕೊಳ್ಳಲು ಪ್ರಾರಂಭಿಸುತ್ತೇನೆ.',
        'peak_txt': '{svc} ವಿನಂತಿಗಳು {day} ದಿನ ಸುಮಾರು {hour} ಕ್ಕೆ ಹೆಚ್ಚು ಬರುತ್ತವೆ. ಆ ಸಮಯವನ್ನು ಖಾಲಿ ಇಡಿ.',
        'peak_few': 'ಮಾದರಿ ಗುರುತಿಸಲು ಮೈಸೂರಿನಲ್ಲಿ ಕನಿಷ್ಠ ಐದು ವಿನಂತಿಗಳು ಬೇಕು. ಈಗ {n} ಇವೆ.',
        'open_txt': 'ಮುಂದಿನ 7 ದಿನಗಳಲ್ಲಿ ನಿಮಗೆ {n} ಖಾಲಿ ಗಂಟೆಗಳಿವೆ, ಯಾರೂ ಇನ್ನೂ ಬುಕ್ ಮಾಡಿಲ್ಲ.', 'open_full': 'ಮುಂದಿನ 7 ದಿನಗಳ ನಿಮ್ಮ ಎಲ್ಲಾ ಗಂಟೆಗಳು ಬುಕ್ ಆಗಿವೆ. ಅದ್ಭುತ!',
        'value_txt': 'ಈ ತಿಂಗಳು ನಿಮ್ಮ ಪ್ರತಿ ಕೆಲಸದ ಸರಾಸರಿ ಗಳಿಕೆ ₹{avg}.', 'value_prev': ' ಹಿಂದಿನ ತಿಂಗಳು ಇದು ₹{last} ಆಗಿತ್ತು.', 'value_none': 'ನಿಮ್ಮ ಮೊದಲ ಕೆಲಸ ಮುಗಿಸಿ, ಆಗ ಸರಾಸರಿ ಗಳಿಕೆ ಇಲ್ಲಿ ತೋರಿಸುತ್ತೇನೆ.',
        'missed_txt': 'ಕಳೆದ 30 ದಿನಗಳಲ್ಲಿ ನೀವು {n} ವಿನಂತಿಗಳನ್ನು ತಿರಸ್ಕರಿಸಿದ್ದೀರಿ. ವೇಗವಾಗಿ ಉತ್ತರಿಸಿದ್ದರೆ ಸುಮಾರು ₹{est} ಗಳಿಸಬಹುದಿತ್ತು.', 'missed_none': 'ಕಳೆದ 30 ದಿನಗಳಲ್ಲಿ ನೀವು ಯಾವುದೇ ವಿನಂತಿಯನ್ನು ತಿರಸ್ಕರಿಸಿಲ್ಲ.',
        'next_busy': 'ಹೊಸ ವಿನಂತಿಗಳಿಗೆ ಒಂದು ಗಂಟೆಯೊಳಗೆ ಉತ್ತರಿಸಿ. ವೇಗದ ಉತ್ತರದಿಂದ ಹೆಚ್ಚು ಕೆಲಸ ಸಿಗುತ್ತದೆ.', 'next_open': 'ನಿಮಗೆ ಸಾಕಷ್ಟು ಖಾಲಿ ಗಂಟೆಗಳಿವೆ. ಹಿಂದಿನ ಗ್ರಾಹಕರನ್ನು ಮತ್ತೆ ಬುಕ್ ಮಾಡಲು ಕೇಳಿ.',
        'next_review': 'ಸಂತೋಷದ ಪ್ರತಿ ಗ್ರಾಹಕರನ್ನು ವಿಮರ್ಶೆ ಬರೆಯಲು ಕೇಳಿ. ಉತ್ತಮ ರೇಟಿಂಗ್ ಹೊಸ ಗ್ರಾಹಕರನ್ನು ತರುತ್ತದೆ.',
        'weekly_jobs': 'ಈ ವಾರದ ಕೆಲಸಗಳು', 'weekly_money': 'ಈ ವಾರದ ಗಳಿಕೆ', 'weekly_free': 'ಉಳಿದ ಖಾಲಿ ಗಂಟೆಗಳು', 'weekly_rating': 'ನಿಮ್ಮ ರೇಟಿಂಗ್',
        'tip_peak': 'ನಿಮ್ಮ ಅತಿ ಎತ್ತರದ ಬಾರ್‌ಗಳ ಸಮಯವನ್ನು ಈ ಗ್ರಾಹಕರಿಗೆ ಖಾಲಿ ಇಡಿ.', 'tip_open': 'ಬ್ಯುಸಿ ದಿನಗಳಲ್ಲಿ ಹೆಚ್ಚು ಗಂಟೆ ತೆರೆಯಿರಿ, ಹೆಚ್ಚು ವಿನಂತಿ ಸಿಗುತ್ತದೆ.',
        'tip_value': 'ಬೆಲೆ ಸ್ಪಷ್ಟವಾಗಿ ತಿಳಿಸಿ ಮತ್ತು ಏನು ಸೇರಿದೆ ಎಂದು ವಿವರಿಸಿ.', 'tip_missed': 'ಒಂದು ಗಂಟೆಯೊಳಗೆ ಉತ್ತರಿಸಿ. ವೇಗದ ಉತ್ತರ ಹೆಚ್ಚು ಕೆಲಸ ತರುತ್ತದೆ.',
        'tip_default': 'ಪ್ರತಿ ವಾರ ಈ ಪುಟ ನೋಡಿ. ಸಣ್ಣ ಬದಲಾವಣೆಗಳೂ ಪರಿಣಾಮ ಬೀರುತ್ತವೆ.', 'd_peak': '{svc} ಗಾಗಿ ಮೈಸೂರಿನಲ್ಲಿ ಗ್ರಾಹಕರು ಹೆಚ್ಚು ಆಯ್ಕೆ ಮಾಡುವ ಸಮಯ. ಎತ್ತರದ ಬಾರ್ ಅಂದರೆ ಹೆಚ್ಚು ಬ್ಯುಸಿ ಸಮಯ.',
        'd_open': 'ಮುಂದಿನ 7 ದಿನಗಳ ಪ್ರತಿ ದಿನಕ್ಕೆ ನಿಮ್ಮ ಉಳಿದ ಖಾಲಿ ಗಂಟೆಗಳು. ಬುಕ್ ಆದ ಗಂಟೆಗಳನ್ನು ಎಣಿಸಿಲ್ಲ.', 'd_value': 'ತಿಂಗಳಿಂದ ತಿಂಗಳಿಗೆ, ಪೂರ್ಣಗೊಂಡ ಪ್ರತಿ ಕೆಲಸದ ಸರಾಸರಿ ಗಳಿಕೆ.',
        'd_missed': 'ಕಳೆದ ತಿಂಗಳು ಪ್ರತಿ ವಾರ ನೀವು ತಿರಸ್ಕರಿಸಿದ ವಿನಂತಿಗಳು.', 'svc_default': 'ನಿಮ್ಮ ಕೆಲಸ', 'and': 'ಮತ್ತು',
        'tap': 'ವಿವರ ನೋಡಲು ಟ್ಯಾಪ್ ಮಾಡಿ ›', 'hi_bubble': 'ನಮಸ್ತೆ {name}! ವಿವರ ನೋಡಲು ಯಾವುದೇ ಕಾರ್ಡ್ ಟ್ಯಾಪ್ ಮಾಡಿ.', 'tip_label': 'ಸಲಹೆ'},
}


INS['en'].update({'tagline': 'Local help, on time.', 'cust_title': 'For customers', 'vend_title': 'For vendors',
    'cust_steps': 'Sign up once with your name, number and email.|Pick the service you need, for example plumber.|Choose a vendor, a day and a time, then describe the problem.|Confirm the price the vendor sends you.',
    'vend_steps': 'Sign up once with the services you offer.|Set the hours you are free.|Accept a request, then send your price.|Finish the job and build your rating.',
    'log_cust': 'Customer log in', 'log_vend': 'Vendor log in', 'btn_cust': 'Customer', 'btn_vend': 'Vendor'})
INS['hi'].update({'tagline': 'स्थानीय मदद, समय पर।', 'cust_title': 'ग्राहकों के लिए', 'vend_title': 'वेंडर के लिए',
    'cust_steps': 'एक बार अपना नाम, नंबर और ईमेल देकर साइन अप करें।|जिस सेवा की ज़रूरत है उसे चुनें, जैसे प्लंबर।|एक वेंडर, दिन और समय चुनें, फिर समस्या बताएँ।|वेंडर जो कीमत भेजे उसकी पुष्टि करें।',
    'vend_steps': 'जो सेवाएँ आप देते हैं, उनके साथ एक बार साइन अप करें।|वे घंटे सेट करें जब आप खाली हैं।|अनुरोध स्वीकार करें, फिर अपनी कीमत भेजें।|काम पूरा करें और अपनी रेटिंग बनाएँ।',
    'log_cust': 'ग्राहक लॉग इन', 'log_vend': 'वेंडर लॉग इन', 'btn_cust': 'ग्राहक', 'btn_vend': 'वेंडर'})
INS['kn'].update({'tagline': 'ಸ್ಥಳೀಯ ಸಹಾಯ, ಸಮಯಕ್ಕೆ ಸರಿಯಾಗಿ.', 'cust_title': 'ಗ್ರಾಹಕರಿಗಾಗಿ', 'vend_title': 'ವೆಂಡರ್‌ಗಳಿಗಾಗಿ',
    'cust_steps': 'ಒಮ್ಮೆ ನಿಮ್ಮ ಹೆಸರು, ಸಂಖ್ಯೆ ಮತ್ತು ಇಮೇಲ್ ನೀಡಿ ಸೈನ್ ಅಪ್ ಮಾಡಿ.|ನಿಮಗೆ ಬೇಕಾದ ಸೇವೆ ಆಯ್ಕೆ ಮಾಡಿ, ಉದಾಹರಣೆಗೆ ಪ್ಲಂಬರ್.|ವೆಂಡರ್, ದಿನ ಮತ್ತು ಸಮಯ ಆಯ್ಕೆ ಮಾಡಿ, ನಂತರ ಸಮಸ್ಯೆ ವಿವರಿಸಿ.|ವೆಂಡರ್ ಕಳುಹಿಸುವ ಬೆಲೆಯನ್ನು ದೃಢೀಕರಿಸಿ.',
    'vend_steps': 'ನೀವು ನೀಡುವ ಸೇವೆಗಳೊಂದಿಗೆ ಒಮ್ಮೆ ಸೈನ್ ಅಪ್ ಮಾಡಿ.|ನೀವು ಖಾಲಿ ಇರುವ ಗಂಟೆಗಳನ್ನು ನಿಗದಿಪಡಿಸಿ.|ವಿನಂತಿಯನ್ನು ಸ್ವೀಕರಿಸಿ, ನಂತರ ನಿಮ್ಮ ಬೆಲೆ ಕಳುಹಿಸಿ.|ಕೆಲಸ ಮುಗಿಸಿ ನಿಮ್ಮ ರೇಟಿಂಗ್ ಬೆಳೆಸಿ.',
    'log_cust': 'ಗ್ರಾಹಕ ಲಾಗ್ ಇನ್', 'log_vend': 'ವೆಂಡರ್ ಲಾಗ್ ಇನ್', 'btn_cust': 'ಗ್ರಾಹಕ', 'btn_vend': 'ವೆಂಡರ್'})



RQ = {
 'en': {'title': 'Requests', 'sub': 'Accept, quote and manage your jobs', 'new': 'New requests', 'send': 'Send your price',
         'wait_cust': 'Waiting for the customer to agree', 'confirmed': 'Confirmed jobs', 'declined': 'Declined', 'history': 'History',
         'problem': 'The problem', 'accept': 'Accept', 'decline': 'Decline', 'read': 'Read aloud', 'start': 'Start job', 'finish': 'Finish job',
         'reopen': 'Reopen', 'suggest': 'Suggest another time', 'suggest_btn': 'Suggest this time', 'new_day': 'New day', 'new_time': 'New start time',
         'price_label': 'The price you want for this job (₹)', 'note_label': 'Note for the customer (optional)', 'note_ph': 'e.g. Includes parts and cleanup',
         'send_btn': 'Send price', 'declined_again': 'The customer declined your last quote. Send a new one.', 'agreed': 'Agreed price',
         'customer': 'Customer', 'phone': 'Phone', 'address': 'Address', 'new_empty': 'No new requests right now. Keep your hours open to get more.',
         'jobs_empty': 'No confirmed jobs yet.', 'wh_title': 'My working hours',
         'wh_sub': 'Hours are free by default. Untick any hour you are busy. Customers can only book ticked hours.',
         'wh_toggle': 'Toggle day', 'wh_save': 'Save my windows', 'wh_booked': ' · booked', 'flash_saved': 'Your windows are saved.',
         'rating_none': 'Appears after your first finished job', 'reviews_word': 'reviews'},
 'hi': {'title': 'अनुरोध', 'sub': 'अनुरोध स्वीकार करें, कीमत भेजें और अपने काम संभालें', 'new': 'नए अनुरोध', 'send': 'अपनी कीमत भेजें',
         'wait_cust': 'ग्राहक की सहमति का इंतज़ार', 'confirmed': 'पक्के काम', 'declined': 'ठुकराए गए', 'history': 'इतिहास',
         'problem': 'समस्या', 'accept': 'स्वीकार करें', 'decline': 'ठुकराएँ', 'read': 'ज़ोर से पढ़ें', 'start': 'काम शुरू करें', 'finish': 'काम पूरा करें',
         'reopen': 'फिर खोलें', 'suggest': 'कोई और समय सुझाएँ', 'suggest_btn': 'यह समय सुझाएँ', 'new_day': 'नया दिन', 'new_time': 'नया शुरुआती समय',
         'price_label': 'इस काम के लिए आपकी कीमत (₹)', 'note_label': 'ग्राहक के लिए नोट (वैकल्पिक)', 'note_ph': 'जैसे: पार्ट्स और सफ़ाई शामिल है',
         'send_btn': 'कीमत भेजें', 'declined_again': 'ग्राहक ने आपकी पिछली कीमत ठुकरा दी। नई कीमत भेजें।', 'agreed': 'तय कीमत',
         'customer': 'ग्राहक', 'phone': 'फ़ोन', 'address': 'पता', 'new_empty': 'अभी कोई नया अनुरोध नहीं। ज़्यादा अनुरोध के लिए अपने घंटे खुले रखें।',
         'jobs_empty': 'अभी कोई पक्का काम नहीं।', 'wh_title': 'मेरे काम के घंटे',
         'wh_sub': 'घंटे डिफ़ॉल्ट रूप से खाली हैं। जिस घंटे आप व्यस्त हों, उसे अनटिक करें। ग्राहक केवल टिक किए गए घंटे बुक कर सकते हैं।',
         'wh_toggle': 'दिन बदलें', 'wh_save': 'मेरे घंटे सेव करें', 'wh_booked': ' · बुक है', 'flash_saved': 'आपके घंटे सेव हो गए।',
         'rating_none': 'पहला काम पूरा होने पर दिखेगी', 'reviews_word': 'समीक्षाएँ'},
 'kn': {'title': 'ವಿನಂತಿಗಳು', 'sub': 'ವಿನಂತಿ ಸ್ವೀಕರಿಸಿ, ಬೆಲೆ ಕಳುಹಿಸಿ ಮತ್ತು ನಿಮ್ಮ ಕೆಲಸ ನಿರ್ವಹಿಸಿ', 'new': 'ಹೊಸ ವಿನಂತಿಗಳು', 'send': 'ನಿಮ್ಮ ಬೆಲೆ ಕಳುಹಿಸಿ',
         'wait_cust': 'ಗ್ರಾಹಕರ ಒಪ್ಪಿಗೆಗಾಗಿ ಕಾಯಲಾಗುತ್ತಿದೆ', 'confirmed': 'ದೃಢೀಕರಿಸಿದ ಕೆಲಸಗಳು', 'declined': 'ತಿರಸ್ಕರಿಸಿದವು', 'history': 'ಇತಿಹಾಸ',
         'problem': 'ಸಮಸ್ಯೆ', 'accept': 'ಸ್ವೀಕರಿಸಿ', 'decline': 'ತಿರಸ್ಕರಿಸಿ', 'read': 'ಓದಿ ಹೇಳಿ', 'start': 'ಕೆಲಸ ಆರಂಭಿಸಿ', 'finish': 'ಕೆಲಸ ಮುಗಿಸಿ',
         'reopen': 'ಮತ್ತೆ ತೆರೆಯಿರಿ', 'suggest': 'ಬೇರೆ ಸಮಯ ಸೂಚಿಸಿ', 'suggest_btn': 'ಈ ಸಮಯ ಸೂಚಿಸಿ', 'new_day': 'ಹೊಸ ದಿನ', 'new_time': 'ಹೊಸ ಆರಂಭ ಸಮಯ',
         'price_label': 'ಈ ಕೆಲಸಕ್ಕೆ ನಿಮ್ಮ ಬೆಲೆ (₹)', 'note_label': 'ಗ್ರಾಹಕರಿಗೆ ಟಿಪ್ಪಣಿ (ಐಚ್ಛಿಕ)', 'note_ph': 'ಉದಾ: ಭಾಗಗಳು ಮತ್ತು ಸ್ವಚ್ಛತೆ ಸೇರಿದೆ',
         'send_btn': 'ಬೆಲೆ ಕಳುಹಿಸಿ', 'declined_again': 'ಗ್ರಾಹಕರು ನಿಮ್ಮ ಹಿಂದಿನ ಬೆಲೆಯನ್ನು ತಿರಸ್ಕರಿಸಿದ್ದಾರೆ. ಹೊಸ ಬೆಲೆ ಕಳುಹಿಸಿ.', 'agreed': 'ಒಪ್ಪಿದ ಬೆಲೆ',
         'customer': 'ಗ್ರಾಹಕ', 'phone': 'ಫೋನ್', 'address': 'ವಿಳಾಸ', 'new_empty': 'ಈಗ ಹೊಸ ವಿನಂತಿ ಇಲ್ಲ. ಹೆಚ್ಚು ವಿನಂತಿಗಳಿಗಾಗಿ ನಿಮ್ಮ ಗಂಟೆಗಳನ್ನು ತೆರೆದಿಡಿ.',
         'jobs_empty': 'ಇನ್ನೂ ದೃಢೀಕರಿಸಿದ ಕೆಲಸಗಳಿಲ್ಲ.', 'wh_title': 'ನನ್ನ ಕೆಲಸದ ಸಮಯ',
         'wh_sub': 'ಗಂಟೆಗಳು ಡೀಫಾಲ್ಟ್ ಆಗಿ ಖಾಲಿ ಇವೆ. ನೀವು ಬ್ಯುಸಿ ಇರುವ ಗಂಟೆಯನ್ನು ಅನ್‌ಟಿಕ್ ಮಾಡಿ. ಗ್ರಾಹಕರು ಟಿಕ್ ಮಾಡಿದ ಗಂಟೆಗಳನ್ನು ಮಾತ್ರ ಬುಕ್ ಮಾಡಬಹುದು.',
         'wh_toggle': 'ದಿನ ಬದಲಿಸಿ', 'wh_save': 'ನನ್ನ ಗಂಟೆಗಳನ್ನು ಉಳಿಸಿ', 'wh_booked': ' · ಬುಕ್ ಆಗಿದೆ', 'flash_saved': 'ನಿಮ್ಮ ಗಂಟೆಗಳನ್ನು ಉಳಿಸಲಾಗಿದೆ.',
         'rating_none': 'ಮೊದಲ ಕೆಲಸ ಮುಗಿದ ನಂತರ ತೋರಿಸಲಾಗುತ್ತದೆ', 'reviews_word': 'ವಿಮರ್ಶೆಗಳು'},
}
for _c in ('en', 'hi', 'kn'):
    UI[_c].update({'rating_none': RQ[_c]['rating_none'], 'reviews_word': RQ[_c]['reviews_word']})

UI['en'].update({'alerts_desc': 'Turn ON so your phone rings when a new request arrives.', 'alerts_desc_on': 'Alerts are on. Your phone rings for each new request.'})
UI['hi'].update({'alerts_desc': 'चालू करें ताकि नया अनुरोध आने पर फ़ोन बजे।', 'alerts_desc_on': 'अलर्ट चालू हैं। हर नए अनुरोध पर फ़ोन बजेगा।'})
UI['kn'].update({'alerts_desc': 'ಹೊಸ ವಿನಂತಿ ಬಂದಾಗ ಫೋನ್ ರಿಂಗ್ ಆಗಲು ON ಮಾಡಿ.', 'alerts_desc_on': 'ಎಚ್ಚರಿಕೆಗಳು ಆನ್ ಆಗಿವೆ. ಪ್ರತಿ ಹೊಸ ವಿನಂತಿಗೆ ಫೋನ್ ರಿಂಗ್ ಆಗುತ್ತದೆ.'})
INS['en'].update({'t_own': 'Your busiest hours', 't_market': 'Mysuru peak for your service', 'd_own': 'Your own requests by hour. Taller bars mean more of your jobs start then.',
  'own_txt': '{day} around {hour} is your busiest time, from your {n} jobs so far.', 'own_none': 'This appears once you have a few orders. It is based only on your own jobs.'})
INS['hi'].update({'t_own': 'आपके सबसे व्यस्त घंटे', 't_market': 'मैसूरु में आपकी सेवा का व्यस्त समय', 'd_own': 'घंटे के अनुसार आपके अपने अनुरोध। ऊँचा बार मतलब उस समय ज़्यादा काम।',
  'own_txt': '{day} को लगभग {hour} बजे आपका सबसे व्यस्त समय है, अब तक के {n} कामों से।', 'own_none': 'कुछ अनुरोध आने पर यह दिखेगा। यह केवल आपके अपने कामों पर आधारित है।'})
INS['kn'].update({'t_own': 'ನಿಮ್ಮ ಅತ್ಯಂತ ಬ್ಯುಸಿ ಗಂಟೆಗಳು', 't_market': 'ಮೈಸೂರಿನಲ್ಲಿ ನಿಮ್ಮ ಸೇವೆಯ ಬ್ಯುಸಿ ಸಮಯ', 'd_own': 'ಗಂಟೆಯ ಪ್ರಕಾರ ನಿಮ್ಮ ಸ್ವಂತ ವಿನಂತಿಗಳು. ಎತ್ತರದ ಬಾರ್ ಅಂದರೆ ಆ ಸಮಯದಲ್ಲಿ ಹೆಚ್ಚು ಕೆಲಸ.',
  'own_txt': '{day} ದಿನ ಸುಮಾರು {hour} ಗಂಟೆಗೆ ನಿಮ್ಮ ಅತ್ಯಂತ ಬ್ಯುಸಿ ಸಮಯ, ಇದುವರೆಗಿನ {n} ಕೆಲಸಗಳಿಂದ.', 'own_none': 'ಕೆಲವು ವಿನಂತಿಗಳು ಬಂದ ನಂತರ ಇದು ತೋರಿಸುತ್ತದೆ. ಇದು ನಿಮ್ಮ ಸ್ವಂತ ಕೆಲಸಗಳ ಆಧಾರದ ಮೇಲೆ ಮಾತ್ರ.'})

STATUS_I18N = {
 'en': {'requested': 'Waiting for you', 'accepted': 'Accepted', 'quoted': 'Price sent', 'rejected_quote': 'Price declined', 'confirmed': 'Confirmed', 'in_progress': 'In progress', 'completed': 'Completed', 'declined': 'Declined', 'cancelled': 'Cancelled'},
 'hi': {'requested': 'आपका इंतज़ार', 'accepted': 'स्वीकार किया', 'quoted': 'कीमत भेजी', 'rejected_quote': 'कीमत ठुकराई', 'confirmed': 'पक्का', 'in_progress': 'चल रहा है', 'completed': 'पूरा हुआ', 'declined': 'ठुकराया', 'cancelled': 'रद्द'},
 'kn': {'requested': 'ನಿಮಗಾಗಿ ಕಾಯುತ್ತಿದೆ', 'accepted': 'ಸ್ವೀಕರಿಸಲಾಗಿದೆ', 'quoted': 'ಬೆಲೆ ಕಳುಹಿಸಲಾಗಿದೆ', 'rejected_quote': 'ಬೆಲೆ ತಿರಸ್ಕರಿಸಲಾಗಿದೆ', 'confirmed': 'ದೃಢೀಕರಿಸಲಾಗಿದೆ', 'in_progress': 'ನಡೆಯುತ್ತಿದೆ', 'completed': 'ಪೂರ್ಣಗೊಂಡಿದೆ', 'declined': 'ತಿರಸ್ಕರಿಸಲಾಗಿದೆ', 'cancelled': 'ರದ್ದಾಗಿದೆ'},
}

INS['en'].update({'parts_note': 'You pay the vendor for the service only. Parts and materials are charged separately. The vendor will tell you the cost of any parts before fitting them, and you confirm before you pay.',
  'chip1': 'Leaking tap', 'chip2': 'Fan not working', 'chip3': 'Switch not working', 'chip4': 'Needs deep cleaning'})
INS['hi'].update({'parts_note': 'आप वेंडर को केवल सेवा के लिए भुगतान करते हैं। पार्ट्स और सामान अलग से लगते हैं। कोई भी पार्ट लगाने से पहले वेंडर उसकी कीमत बताएगा, और भुगतान से पहले आप पुष्टि करेंगे।',
  'chip1': 'नल से पानी टपक रहा है', 'chip2': 'पंखा नहीं चल रहा', 'chip3': 'स्विच काम नहीं कर रहा', 'chip4': 'गहरी सफ़ाई चाहिए'})
INS['kn'].update({'parts_note': 'ನೀವು ವೆಂಡರ್‌ಗೆ ಸೇವೆಗೆ ಮಾತ್ರ ಪಾವತಿಸುತ್ತೀರಿ. ಭಾಗಗಳು ಮತ್ತು ಸಾಮಗ್ರಿಗಳನ್ನು ಪ್ರತ್ಯೇಕವಾಗಿ ವಿಧಿಸಲಾಗುತ್ತದೆ. ಯಾವುದೇ ಭಾಗ ಅಳವಡಿಸುವ ಮೊದಲು ವೆಂಡರ್ ಅದರ ವೆಚ್ಚವನ್ನು ತಿಳಿಸುತ್ತಾರೆ, ಪಾವತಿಸುವ ಮೊದಲು ನೀವು ದೃಢೀಕರಿಸುತ್ತೀರಿ.',
  'chip1': 'ನಲ್ಲಿ ಸೋರುತ್ತಿದೆ', 'chip2': 'ಫ್ಯಾನ್ ಕೆಲಸ ಮಾಡುತ್ತಿಲ್ಲ', 'chip3': 'ಸ್ವಿಚ್ ಕೆಲಸ ಮಾಡುತ್ತಿಲ್ಲ', 'chip4': 'ಆಳವಾದ ಸ್ವಚ್ಛತೆ ಬೇಕು'})

def ltext(lang, key, **kw):
    table = INS.get(lang, INS['en'])
    return table[key].format(**kw) if kw else table[key]


def day_name(lang, d):
    return WD_FULL.get(lang, WD_FULL['en'])[d.weekday()]


def day_short(lang, d):
    return WD_SHORT.get(lang, WD_SHORT['en'])[d.weekday()]


def month_short(lang, m):
    return MONTHS.get(lang, MONTHS['en'])[m - 1]


def open_free_hours(conn, vid):
    n = 0
    for d in next_days():
        for h in future_hours(d):
            if slot_open(conn, vid, d, h) and not slot_blocked(conn, vid, d, h):
                n += 1
    return n


def vendor_insights(conn, v, lang='en'):
    vid = v['id']
    services = vendor_services(conn, vid)
    today = date.today()
    total = conn.execute('SELECT COUNT(*) FROM requests WHERE vendor_id = ?', (vid,)).fetchone()[0]
    svc_names = [SVC_LOCAL.get(lang, {}).get(x, x) for x in services]
    svc_text = (' %s ' % ltext(lang, 'and')).join(svc_names).lower() if services else ltext(lang, 'svc_default')
    cards = []
    if total == 0:
        cards.append({'key': 'welcome', 'title': ltext(lang, 't_welcome'), 'icon': '✨', 'tone': 't-violet', 'text': ltext(lang, 'welcome_txt')})
    if services:
        marks = ','.join('?' * len(services))
        rows = conn.execute("SELECT slot_date, hour FROM requests WHERE service IN (%s) AND status NOT IN ('declined', 'cancelled')" % marks, services).fetchall()
    else:
        rows = []
    if len(rows) >= 5:
        (dname, hour), _ = Counter((day_name(lang, datetime.strptime(r['slot_date'], '%Y-%m-%d').date()), r['hour']) for r in rows).most_common(1)[0]
        text, icon = ltext(lang, 'peak_txt', svc=svc_text, day=dname, hour=hour_label(hour)), '🔥'
    else:
        text, icon = ltext(lang, 'peak_few', n=len(rows)), '📡'
    own = conn.execute("SELECT slot_date, hour FROM requests WHERE vendor_id = ? AND status NOT IN ('declined', 'cancelled')", (vid,)).fetchall()
    if len(own) >= 2:
        (oday, ohour), _ = Counter((day_name(lang, datetime.strptime(r['slot_date'], '%Y-%m-%d').date()), r['hour']) for r in own).most_common(1)[0]
        own_text = ltext(lang, 'own_txt', day=oday, hour=hour_label(ohour), n=len(own))
    else:
        own_text = ltext(lang, 'own_none')
    cards.append({'key': 'peak', 'title': ltext(lang, 't_own'), 'icon': '📈', 'tone': 't-green', 'text': own_text})
    cards.append({'key': 'market', 'title': ltext(lang, 't_market'), 'icon': icon, 'tone': 't-amber', 'text': text})
    n_open = open_free_hours(conn, vid)
    cards.append({'key': 'open', 'title': ltext(lang, 't_open'), 'icon': '🗓️', 'tone': 't-green',
                  'text': ltext(lang, 'open_txt', n=n_open) if n_open else ltext(lang, 'open_full')})
    done = conn.execute("SELECT COALESCE(finished_at, slot_date) AS done_on, quote_amount FROM requests "
                        "WHERE vendor_id = ? AND status = 'completed'", (vid,)).fetchall()
    this_m = today.strftime('%Y-%m')
    last_m = (today.replace(day=1) - timedelta(days=1)).strftime('%Y-%m')
    this_vals = [r['quote_amount'] or 0 for r in done if r['done_on'][:7] == this_m]
    last_vals = [r['quote_amount'] or 0 for r in done if r['done_on'][:7] == last_m]
    if this_vals:
        text = ltext(lang, 'value_txt', avg='{:,}'.format(round(sum(this_vals) / len(this_vals))))
        if last_vals:
            text += ltext(lang, 'value_prev', last='{:,}'.format(round(sum(last_vals) / len(last_vals))))
    else:
        text = ltext(lang, 'value_none')
    cards.append({'key': 'value', 'title': ltext(lang, 't_value'), 'icon': '💰', 'tone': 't-pink', 'text': text})
    since = (today - timedelta(days=30)).isoformat()
    declined = conn.execute("SELECT service FROM requests WHERE vendor_id = ? AND status = 'declined' AND slot_date >= ?", (vid, since)).fetchall()
    if declined:
        avg_price = conn.execute("SELECT COALESCE(AVG(quote_amount), 400) FROM requests WHERE status = 'completed' AND service IN (%s)"
                                 % ','.join('?' * len(services)), services).fetchone()[0] if services else 400
        text = ltext(lang, 'missed_txt', n=len(declined), est='{:,}'.format(round(len(declined) * avg_price)))
    else:
        text = ltext(lang, 'missed_none')
    cards.append({'key': 'missed', 'title': ltext(lang, 't_missed'), 'icon': '⏱️', 'tone': 't-amber', 'text': text})
    cards.append({'key': 'next', 'title': ltext(lang, 't_next'), 'icon': '🚀', 'tone': 't-violet',
                  'text': ltext(lang, 'next_busy') if declined else (ltext(lang, 'next_open') if n_open > 20 else ltext(lang, 'next_review'))})
    week_start = (today - timedelta(days=6)).isoformat()
    wk = [r for r in done if r['done_on'][:10] >= week_start]
    money = sum(r['quote_amount'] or 0 for r in wk)
    avg, n = vendor_rating(conn, vid)
    weekly = {'key': 'weekly', 'type': 'weekly', 'title': ltext(lang, 't_weekly'), 'icon': '📊', 'tone': 't-blue', 'text': '',
              'stats': [{'label': ltext(lang, 'weekly_jobs'), 'value': len(wk)},
                        {'label': ltext(lang, 'weekly_money'), 'value': '₹' + '{:,}'.format(money)},
                        {'label': ltext(lang, 'weekly_free'), 'value': n_open},
                        {'label': ltext(lang, 'weekly_rating'), 'value': ('%s ★' % avg) if n else '—'}]}
    cards.insert(1 if cards and cards[0]['key'] == 'welcome' else 0, weekly)
    order = ['welcome', 'weekly', 'peak', 'market', 'value', 'open', 'missed', 'next']
    cards.sort(key=lambda c: order.index(c['key']) if c['key'] in order else 99)
    return cards


def insight_detail(conn, v, key, lang='en'):
    vid = v['id']
    services = vendor_services(conn, vid)
    today = date.today()
    svc_names = [SVC_LOCAL.get(lang, {}).get(x, x) for x in services]
    svc_text = (' %s ' % ltext(lang, 'and')).join(svc_names).lower() if services else ltext(lang, 'svc_default')
    if key == 'peak':
        counts = {}
        for r in conn.execute("SELECT hour, COUNT(*) AS n FROM requests WHERE vendor_id = ? AND status NOT IN ('declined', 'cancelled') GROUP BY hour", (vid,)).fetchall():
            counts[r['hour']] = r['n']
        bars = [(hour_label(h), counts.get(h, 0)) for h in HOURS]
        text, tip = ltext(lang, 'd_own'), ltext(lang, 'tip_peak')
        tone, icon, title = 't-green', '📈', ltext(lang, 't_own')
    elif key == 'market':
        counts = {}
        if services:
            marks = ','.join('?' * len(services))
            for r in conn.execute("SELECT hour, COUNT(*) AS n FROM requests WHERE service IN (%s) "
                                  "AND status NOT IN ('declined', 'cancelled') GROUP BY hour" % marks, services).fetchall():
                counts[r['hour']] = r['n']
        bars = [(hour_label(h), counts.get(h, 0)) for h in HOURS]
        text, tip = ltext(lang, 'd_peak', svc=svc_text), ltext(lang, 'tip_peak')
        tone, icon, title = 't-amber', '🔥', ltext(lang, 't_market')
    elif key == 'open':
        bars = []
        for d in next_days():
            dt = datetime.strptime(d, '%Y-%m-%d').date()
            n = sum(1 for h in future_hours(d) if slot_open(conn, vid, d, h) and not slot_blocked(conn, vid, d, h))
            bars.append(('%s %d' % (day_short(lang, dt), dt.day), n))
        text, tip = ltext(lang, 'd_open'), ltext(lang, 'tip_open')
        tone, icon, title = 't-green', '🗓️', ltext(lang, 't_open')
    elif key == 'value':
        done = conn.execute("SELECT COALESCE(finished_at, slot_date) AS d, quote_amount FROM requests "
                            "WHERE vendor_id = ? AND status = 'completed'", (vid,)).fetchall()
        bars = []
        joined = datetime.strptime(v['created_at'][:10], '%Y-%m-%d').date()
        bars = []
        y, m = joined.year, joined.month
        while (y, m) <= (today.year, today.month) and len(bars) < 24:
            month_key = '%04d-%02d' % (y, m)
            vals = [r['quote_amount'] or 0 for r in done if r['d'][:7] == month_key]
            bars.append((month_short(lang, m), round(sum(vals) / len(vals)) if vals else 0))
            m += 1
            if m > 12:
                m = 1
                y += 1
        text, tip = ltext(lang, 'd_value'), ltext(lang, 'tip_value')
        tone, icon, title = 't-pink', '💰', ltext(lang, 't_value')
    elif key == 'missed':
        bars = []
        for w in range(3, -1, -1):
            end_day = today - timedelta(days=7 * w)
            start_day = end_day - timedelta(days=6)
            n = conn.execute("SELECT COUNT(*) FROM requests WHERE vendor_id = ? AND status = 'declined' "
                             "AND slot_date BETWEEN ? AND ?", (vid, start_day.isoformat(), end_day.isoformat())).fetchone()[0]
            bars.append(('%d %s' % (start_day.day, month_short(lang, start_day.month)), n))
        text, tip = ltext(lang, 'd_missed'), ltext(lang, 'tip_missed')
        tone, icon, title = 't-amber', '⏱️', ltext(lang, 't_missed')
    elif key in ('next', 'welcome'):
        bars = []
        card = next((c for c in vendor_insights(conn, v, lang) if c['key'] == key), None)
        text = card['text'] if card else ltext(lang, 'tip_default')
        tip = ltext(lang, 'tip_default')
        tone, icon = 't-violet', ('🚀' if key == 'next' else '✨')
        title = ltext(lang, 't_next') if key == 'next' else ltext(lang, 't_welcome')
    else:
        abort(404)
    top = max([val for _, val in bars] + [1])
    return {'title': title, 'text': text, 'tip': tip, 'tip_label': ltext(lang, 'tip_label'), 'bars': bars, 'top': top, 'tone': tone, 'icon': icon}


@app.route('/api/vendor/state')
def api_vendor_state():
    conn = db()
    v = current_vendor(conn)
    if not v:
        conn.close()
        return jsonify({'items': [], 'latest': None, 'voice_lang': 'en-IN'})
    rows = conn.execute(
        "SELECT r.id, r.status, r.service, r.problem, r.slot_date, r.hour, c.name AS customer_name, COALESCE(a.count, 0) AS count "
        "FROM requests r JOIN customers c ON c.id = r.customer_id LEFT JOIN alerts a ON a.request_id = r.id "
        "WHERE r.vendor_id = ? AND r.status IN ('requested','accepted','rejected_quote','quoted','confirmed','in_progress')",
        (v['id'],)).fetchall()
    items = [{'id': r['id'], 'status': r['status'], 'count': r['count']} for r in rows]
    latest = None
    waiting = [r for r in rows if r['status'] == 'requested']
    if waiting:
        r = max(waiting, key=lambda x: x['id'])
        latest = {'text': summary_for_voice(r, v['voice_lang'], r['customer_name']), 'lang': v['voice_lang']}
    conn.close()
    return jsonify({'items': items, 'latest': latest, 'voice_lang': v['voice_lang']})


@app.route('/vendor/insights-data')
def vendor_insights_data():
    conn = db()
    v = current_vendor(conn)
    if not v:
        conn.close()
        return jsonify([])
    cards = vendor_insights(conn, v)
    conn.close()
    return jsonify(cards)


def summary_for_voice(r, lang, name=''):
    when = when_label(r['slot_date'], r['hour'])
    code = {'hi-IN': 'hi', 'kn-IN': 'kn'}.get(lang, 'en')
    svc = SVC_LOCAL.get(code, {}).get(r['service'], r['service'])
    problem = r['problem'] or ''
    if code == 'hi':
        return 'नया ग्राहक आपका इंतज़ार कर रहा है: %s। सेवा: %s। समस्या: %s। समय: %s। कृपया स्वीकार करें या अस्वीकार करें।' % (name, svc, problem, when)
    if code == 'kn':
        return 'ಹೊಸ ಗ್ರಾಹಕ ನಿಮಗಾಗಿ ಕಾಯುತ್ತಿದ್ದಾರೆ: %s. ಸೇವೆ: %s. ಸಮಸ್ಯೆ: %s. ಸಮಯ: %s. ದಯವಿಟ್ಟು ಸ್ವೀಕರಿಸಿ ಅಥವಾ ನಿರಾಕರಿಸಿ.' % (name, svc, problem, when)
    return 'New customer waiting for you: %s. Service: %s. The problem: %s. Time: %s. Please accept or decline.' % (name, svc, problem, when)


def cur_ui():
    key = 'ui_vendor' if request.path.startswith('/vendor') else 'ui_customer'
    return session.get(key, 'en')


@app.before_request
def remember_ui_language():
    ui = request.args.get('ui')
    if ui in UI:
        if request.path.startswith('/vendor'):
            session['ui_vendor'] = ui
        elif request.path.startswith('/customer'):
            session['ui_customer'] = ui
        else:
            session['ui_vendor'] = ui
            session['ui_customer'] = ui


@app.context_processor
def inject_globals():
    p = request.path
    role = None
    if p.startswith('/vendor') and session.get('vendor_id') and p not in ('/vendor/signup', '/vendor/login'):
        role = 'vendor'
    elif p.startswith('/customer') and session.get('customer_id') and p not in ('/customer/signup', '/customer/login'):
        role = 'customer'
    lang = session.get('lang', 'en')
    ui = cur_ui()
    return {'U': UI[ui], 'I': INS.get(ui, INS['en']), 'ui': ui, 'T': STRINGS[lang], 'lang': lang, 'role': role, 'hour_label': hour_label, 'day_label': day_label, 'when_label': when_label,
            'STATUS_TEXT': STATUS_TEXT, 'ICONS': ICONS, 'LANGUAGES': LANGUAGES, 'AREAS': list(AREAS),
            'SERVICES': SERVICES}


# ---------- ENTRY ----------

@app.route('/')
def index():
    return render_template('index.html', has_customer=bool(session.get('customer_id')),
                           has_vendor=bool(session.get('vendor_id')),
                           video_exists=os.path.exists(os.path.join(BASE, 'static', 'video.mp4')))


@app.route('/how-it-works')
def how_it_works():
    return render_template('how_it_works.html')


@app.route('/manifest.json')
def manifest():
    return jsonify({
        'name': 'Vendor Connect', 'short_name': 'Vendor Connect', 'start_url': '/', 'display': 'standalone',
        'background_color': '#0B1230', 'theme_color': '#0B1230',
        'icons': [{'src': '/static/icon.svg', 'sizes': 'any', 'type': 'image/svg+xml'}],
    })


# ---------- SIGN-UP (shared steps) ----------

def read_location(f):
    try:
        return nearest_area(float(f.get('lat')), float(f.get('lng')))
    except (TypeError, ValueError):
        area = f.get('area', '')
        return area if area in AREAS else None


# ---------- VENDOR ----------

@app.route('/vendor/signup', methods=['GET', 'POST'])
def vendor_signup():
    pick_lang()
    if session.get('vendor_id'):
        return redirect(url_for('vendor_home'))
    if request.method == 'POST':
        f = request.form
        name = f.get('name', '').strip()
        phone = f.get('phone', '').strip()
        services = [s for s in f.getlist('services') if s in SERVICES]
        langs = [l for l in f.getlist('languages') if l in LANGUAGES]
        voice = VOICE_LANGS.get(f.get('voice_lang'), 'en-IN')
        area = read_location(f)
        if not name or len(''.join(c for c in phone if c.isdigit())) < 10:
            flash('Please enter your name and a 10-digit mobile number.', 'error')
        elif not services:
            flash('Pick at least one service you provide.', 'error')
        elif not area:
            flash('Please share your location or choose your area.', 'error')
        elif not langs:
            flash('Tick at least one language you speak.', 'error')
        else:
            conn = db()
            try:
                cur = conn.execute('INSERT INTO vendors (name, phone, area, languages, voice_lang, status) VALUES (?, ?, ?, ?, ?, ?)',
                                   (name, phone, area, ','.join(langs), voice, 'Free'))
                conn.commit()
                save_place(conn, 'vendors', cur.lastrowid, f, area)
                photo = save_photo(cur.lastrowid, request.files.get('photo_camera') or request.files.get('photo_gallery'))
                if photo:
                    conn.execute('UPDATE vendors SET photo = ? WHERE id = ?', (photo, cur.lastrowid))
                for s in services:
                    conn.execute('INSERT INTO vendor_services (vendor_id, service) VALUES (?, ?)', (cur.lastrowid, s))
                ensure_slots(conn)
                conn.commit()
                session['vendor_id'] = cur.lastrowid
                conn.close()
                flash('Welcome to Vendor Connect. Your profile is live.', 'ok')
                return redirect(url_for('vendor_home'))
            except sqlite3.IntegrityError:
                flash('This number already has a profile. Please log in instead.', 'error')
            conn.close()
    return render_template('vendor_signup.html')


@app.route('/vendor/login', methods=['GET', 'POST'])
def vendor_login():
    if request.method == 'POST':
        conn = db()
        v = conn.execute('SELECT id FROM vendors WHERE phone = ?', (request.form.get('phone', '').strip(),)).fetchone()
        conn.close()
        if v:
            session['vendor_id'] = v['id']
            return redirect(url_for('vendor_home'))
        flash('We could not find a vendor with this number.', 'error')
    return render_template('vendor_login.html')


@app.route('/vendor/logout', methods=['GET', 'POST'])
def vendor_logout():
    conn = db(); v = current_vendor(conn); conn.close()
    if not v:
        return redirect(url_for('index'))
    if request.method == 'POST':
        typed = ''.join(ch for ch in request.form.get('phone', '') if ch.isdigit())
        if typed and typed == ''.join(ch for ch in v['phone'] if ch.isdigit()):
            session.pop('vendor_id', None)
            return redirect(url_for('index'))
        flash('That number does not match this account.', 'error')
    return render_template('logout_confirm.html', who='vendor', back=url_for('vendor_home'),
                           action=url_for('vendor_logout'))


@app.route('/vendor')
def vendor_home():
    conn = db()
    v = current_vendor(conn)
    if not v:
        conn.close()
        return redirect(url_for('vendor_login'))
    stats = vendor_home_stats(conn, v['id'])
    nxt = conn.execute("SELECT r.*, c.name AS customer_name FROM requests r JOIN customers c ON c.id = r.customer_id "
                       "WHERE r.vendor_id = ? AND r.status IN ('confirmed','in_progress') ORDER BY r.slot_date, r.hour LIMIT 1",
                       (v['id'],)).fetchone()
    biz = vendor_business(conn, v['id'])
    cards = vendor_insights(conn, v, cur_ui())
    reviews = conn.execute('SELECT r.stars, r.comment, c.name AS who FROM ratings r JOIN requests q ON q.id = r.request_id '
                           'JOIN customers c ON c.id = q.customer_id WHERE r.vendor_id = ? ORDER BY r.id DESC LIMIT 3', (v['id'],)).fetchall()
    conn.close()
    return render_template('vendor_home.html', vendor=v, stats=stats, nxt=nxt, biz=biz, cards=cards, reviews=reviews, statuses=VENDOR_STATUSES)


@app.route('/vendor/status', methods=['POST'])
def vendor_status():
    conn = db()
    v = current_vendor(conn)
    if v and request.form.get('status') in VENDOR_STATUSES:
        conn.execute('UPDATE vendors SET status = ? WHERE id = ?', (request.form['status'], v['id']))
        conn.commit()
    conn.close()
    return redirect(url_for('vendor_home'))


@app.route('/vendor/windows', methods=['GET', 'POST'])
def vendor_windows():
    conn = db()
    v = current_vendor(conn)
    if not v:
        conn.close()
        return redirect(url_for('vendor_login'))
    days = next_days()
    if request.method == 'POST':
        chosen = set(request.form.getlist('open'))
        for d in days:
            for h in HOURS:
                on = 1 if ('%s|%d' % (d, h)) in chosen else 0
                conn.execute('INSERT INTO slots (vendor_id, slot_date, hour, available) VALUES (?, ?, ?, ?) '
                             'ON CONFLICT(vendor_id, slot_date, hour) DO UPDATE SET available = excluded.available',
                             (v['id'], d, h, on))
        conn.commit()
        conn.close()
        flash(RQ[cur_ui()]['flash_saved'], 'ok')
        return redirect(url_for('vendor_windows'))
    grid = []
    for d in days:
        hours = []
        for h in HOURS:
            hours.append({'hour': h, 'label': hour_label(h), 'open': slot_open(conn, v['id'], d, h),
                          'past': h not in future_hours(d), 'key': '%s|%d' % (d, h),
                          'booked': slot_blocked(conn, v['id'], d, h)})
        grid.append({'date': d, 'label': day_label(d), 'hours': hours})
    conn.close()
    return render_template('vendor_windows.html', vendor=v, grid=grid, R=RQ[cur_ui()])


def request_card(conn, r, vendor):
    item = dict(r)
    item['when'] = when_label(r['slot_date'], r['hour'])
    item['show_contact'] = r['status'] in ('confirmed', 'in_progress', 'completed')
    c = conn.execute('SELECT name, phone FROM customers WHERE id = ?', (r['customer_id'],)).fetchone()
    item['customer_name'] = c['name']
    item['customer_initial'] = c['name'][0]
    item['customer_phone'] = c['phone'] if item['show_contact'] else None
    item['address'] = r['address'] if item['show_contact'] else None
    item['speech_lang'] = {'en': 'en-IN', 'hi': 'hi-IN', 'kn': 'kn-IN'}.get(cur_ui(), 'en-IN')
    item['summary'] = summary_for_voice(r, item['speech_lang'], c['name'])
    lang = cur_ui()
    item['service_local'] = SVC_LOCAL.get(lang, {}).get(r['service'], r['service'])
    item['status_label'] = STATUS_I18N.get(lang, STATUS_I18N['en']).get(r['status'], r['status'])
    return item


@app.route('/vendor/requests')
def vendor_requests():
    conn = db()
    v = current_vendor(conn)
    if not v:
        conn.close()
        return redirect(url_for('vendor_login'))
    rows = conn.execute('SELECT * FROM requests WHERE vendor_id = ? ORDER BY slot_date, hour, id DESC', (v['id'],)).fetchall()
    cards = [request_card(conn, r, v) for r in rows]
    conn.close()
    sections = {
        'new': [c for c in cards if c['status'] == 'requested'],
        'quote': [c for c in cards if c['status'] in ('accepted', 'rejected_quote')],
        'waiting': [c for c in cards if c['status'] == 'quoted'],
        'jobs': [c for c in cards if c['status'] in ('confirmed', 'in_progress')],
        'declined': [c for c in cards if c['status'] == 'declined'],
        'history': [c for c in cards if c['status'] in ('completed', 'cancelled')],
    }
    return render_template('vendor_requests.html', vendor=v, sections=sections, days=next_days(), hours=HOURS, R=RQ[cur_ui()])


@app.route('/vendor/requests/<int:rid>/<action>', methods=['POST'])
def vendor_request_action(rid, action):
    conn = db()
    v = current_vendor(conn)
    if not v:
        conn.close()
        return redirect(url_for('vendor_login'))
    r = conn.execute('SELECT * FROM requests WHERE id = ? AND vendor_id = ?', (rid, v['id'])).fetchone()
    if not r:
        conn.close()
        abort(404)
    f = request.form
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    msg, kind = None, 'ok'

    if action == 'accept' and r['status'] == 'requested':
        if not slot_available(conn, v['id'], r['slot_date'], r['hour'], exclude_id=rid):
            msg, kind = 'That start time is taken or no longer open. Decline or suggest another time.', 'error'
        else:
            conn.execute("UPDATE requests SET status = 'accepted' WHERE id = ?", (rid,))
            msg = 'Accepted. Now send your quote.'
    elif action == 'decline' and r['status'] == 'requested':
        conn.execute("UPDATE requests SET status = 'declined' WHERE id = ?", (rid,))
        msg = 'Declined. You can reopen it or suggest another time.'
    elif action == 'reopen' and r['status'] == 'declined':
        if not slot_available(conn, v['id'], r['slot_date'], r['hour'], exclude_id=rid):
            msg, kind = 'That time is no longer free. Suggest another time instead.', 'error'
        else:
            conn.execute("UPDATE requests SET status = 'requested' WHERE id = ?", (rid,))
            msg = 'Reopened.'
    elif action == 'suggest' and r['status'] in ('declined', 'requested'):
        try:
            d, h = f.get('new_date', ''), int(f.get('new_hour', ''))
        except ValueError:
            d, h = '', 0
        if d not in next_days() or h not in HOURS:
            msg, kind = 'Please choose a date in the next 7 days and a start time.', 'error'
        elif not slot_available(conn, v['id'], d, h, exclude_id=rid):
            msg, kind = 'That time is not free. Please choose another.', 'error'
        else:
            conn.execute("UPDATE requests SET slot_date = ?, hour = ?, status = 'requested', note = ? WHERE id = ?",
                         (d, h, 'Vendor suggested %s instead.' % when_label(d, h), rid))
            msg = 'New time suggested. The customer will see it.'
    elif action == 'quote' and r['status'] in ('accepted', 'rejected_quote'):
        try:
            amount = int(f.get('amount', ''))
        except ValueError:
            amount = 0
        if amount <= 0:
            msg, kind = 'Please enter the amount in rupees.', 'error'
        else:
            conn.execute("UPDATE requests SET status = 'quoted', quote_amount = ?, quote_note = ? WHERE id = ?",
                         (amount, f.get('note', '').strip()[:300], rid))
            msg = 'Quote sent. The customer will confirm it.'
    elif action == 'start' and r['status'] == 'confirmed':
        conn.execute("UPDATE requests SET status = 'in_progress', started_at = ? WHERE id = ?", (now, rid))
        msg = 'Job started.'
    elif action == 'finish' and r['status'] == 'in_progress':
        started = datetime.strptime(r['started_at'], '%Y-%m-%d %H:%M:%S') if r['started_at'] else datetime.now()
        minutes = max(1, round((datetime.now() - started).total_seconds() / 60))
        conn.execute("UPDATE requests SET status = 'completed', finished_at = ?, minutes = ? WHERE id = ?", (now, minutes, rid))
        msg = 'Job finished. Well done.'
    else:
        msg, kind = 'That step is not available right now.', 'error'
    conn.commit()
    conn.close()
    if msg:
        flash(msg, kind)
    return redirect(url_for('vendor_requests'))


# ---------- CUSTOMER ----------

@app.route('/customer/signup', methods=['GET', 'POST'])
def customer_signup():
    pick_lang()
    if session.get('customer_id'):
        return redirect(url_for('customer_home'))
    if request.method == 'POST':
        f = request.form
        name = f.get('name', '').strip()
        phone = f.get('phone', '').strip()
        email = f.get('email', '').strip()
        area = read_location(f)
        if not name or len(''.join(c for c in phone if c.isdigit())) < 10:
            flash('Please enter your name and a 10-digit mobile number.', 'error')
        elif '@' not in email or '.' not in email.split('@')[-1]:
            flash('Please enter a valid email address.', 'error')
        elif not area:
            flash('Please share your location or choose your area.', 'error')
        else:
            conn = db()
            try:
                cur = insert_retry(conn, 'INSERT INTO customers (name, phone, email, area) VALUES (?, ?, ?, ?)', (name, phone, email, area))
                conn.commit()
                save_place(conn, 'customers', cur.lastrowid, f, area)
                conn.commit()
                session['customer_id'] = cur.lastrowid
                conn.close()
                return redirect(url_for('customer_home'))
            except sqlite3.IntegrityError:
                flash('This number already has an account. Please log in instead.', 'error')
            conn.close()
    return render_template('customer_signup.html')


@app.route('/customer/login', methods=['GET', 'POST'])
def customer_login():
    if request.method == 'POST':
        conn = db()
        c = conn.execute('SELECT id FROM customers WHERE phone = ?', (request.form.get('phone', '').strip(),)).fetchone()
        conn.close()
        if c:
            session['customer_id'] = c['id']
            return redirect(url_for('customer_home'))
        flash('No account with this number. Please sign up.', 'error')
    return render_template('customer_login.html')


@app.route('/customer/logout', methods=['GET', 'POST'])
def customer_logout():
    conn = db(); c = current_customer(conn); conn.close()
    if not c:
        return redirect(url_for('index'))
    if request.method == 'POST':
        typed = ''.join(ch for ch in request.form.get('phone', '') if ch.isdigit())
        if typed and typed == ''.join(ch for ch in c['phone'] if ch.isdigit()):
            session.pop('customer_id', None)
            return redirect(url_for('index'))
        flash('That number does not match this account.', 'error')
    return render_template('logout_confirm.html', who='customer', back=url_for('customer_profile'),
                           action=url_for('customer_logout'))


@app.route('/customer')
def customer_home():
    conn = db()
    c = current_customer(conn)
    if not c:
        conn.close()
        return redirect(url_for('customer_login'))
    q = request.args.get('q', '').strip()
    matched = search_services(q) if q else []
    nearby_rows = conn.execute('SELECT * FROM vendors WHERE area = ?', (c['area'],)).fetchall()
    rows = nearby_rows or conn.execute('SELECT * FROM vendors').fetchall()
    vendors = sorted([vendor_card(conn, v) for v in rows], key=lambda x: (-(x['avg'] or 0), -x['n']))[:6]
    service_cards = []
    for sv in SERVICES:
        near = conn.execute('SELECT COUNT(DISTINCT v.id) FROM vendors v JOIN vendor_services x ON x.vendor_id = v.id '
                            'WHERE x.service = ? AND v.area = ?', (sv, c['area'])).fetchone()[0]
        total = conn.execute('SELECT COUNT(DISTINCT v.id) FROM vendors v JOIN vendor_services x ON x.vendor_id = v.id '
                             'WHERE x.service = ?', (sv,)).fetchone()[0]
        service_cards.append({'name': sv, 'icon': ICONS[sv], 'near': near, 'total': total})
    to_rate = conn.execute("SELECT r.id, r.vendor_id, v.name AS vendor_name FROM requests r JOIN vendors v ON v.id = r.vendor_id "
                           "LEFT JOIN ratings x ON x.request_id = r.id WHERE r.customer_id = ? AND r.status = 'completed' AND x.id IS NULL "
                           "ORDER BY r.id DESC", (c['id'],)).fetchall()
    conn.close()
    return render_template('customer_home.html', to_rate=to_rate, customer=c, q=q, matched=matched, vendors=vendors, service_cards=service_cards,
                           nearby=bool(nearby_rows))


@app.route('/customer/services/<service>')
def customer_service(service):
    if service not in SERVICES:
        abort(404)
    conn = db()
    c = current_customer(conn)
    if not c:
        conn.close()
        return redirect(url_for('customer_login'))
    rows = conn.execute('SELECT DISTINCT v.* FROM vendors v JOIN vendor_services s ON s.vendor_id = v.id WHERE s.service = ?',
                        (service,)).fetchall()
    cards = [vendor_card(conn, v) for v in rows]
    conn.close()
    cards.sort(key=lambda x: (x['area'] != c['area'], -(x['avg'] or 0), x['name']))
    return render_template('customer_service.html', service=service, vendors=cards, customer=c)


@app.route('/customer/vendors/<int:vid>')
def customer_vendor(vid):
    conn = db()
    c = current_customer(conn)
    if not c:
        conn.close()
        return redirect(url_for('customer_login'))
    v = conn.execute('SELECT * FROM vendors WHERE id = ?', (vid,)).fetchone()
    if not v:
        conn.close()
        abort(404)
    card = vendor_card(conn, v)
    reviews = conn.execute('SELECT r.stars, r.comment, cu.name AS who FROM ratings r '
                           'JOIN requests q ON q.id = r.request_id JOIN customers cu ON cu.id = q.customer_id '
                           'WHERE r.vendor_id = ? ORDER BY r.id DESC LIMIT 10', (vid,)).fetchall()
    jobs_done = conn.execute("SELECT COUNT(*) FROM requests WHERE vendor_id = ? AND status = 'completed'", (vid,)).fetchone()[0]
    repeat = conn.execute("SELECT COUNT(*) FROM (SELECT customer_id FROM requests WHERE vendor_id = ? AND status = 'completed' "
                          "GROUP BY customer_id HAVING COUNT(*) > 1)", (vid,)).fetchone()[0]
    services_list = vendor_services(conn, vid)
    member = datetime.strptime(v['created_at'][:10], '%Y-%m-%d').strftime('%B %Y')
    conn.close()
    blurbs = [SERVICE_BLURB.get(x, x.lower()) for x in services_list]
    about = '%s %s across Mysuru.' % (v['name'].title(), ' and '.join(blurbs))
    card['photo'] = v['photo']
    card['place'] = v['place'] or (v['area'] + ', Mysuru')
    return render_template('customer_vendor.html', v=card, reviews=reviews, jobs_done=jobs_done, customer=c,
                           repeat=repeat, member=member, about=about)


@app.route('/customer/vendors/<int:vid>/book', methods=['GET', 'POST'])
def customer_book(vid):
    conn = db()
    c = current_customer(conn)
    if not c:
        conn.close()
        return redirect(url_for('customer_login'))
    v = conn.execute('SELECT * FROM vendors WHERE id = ?', (vid,)).fetchone()
    if not v:
        conn.close()
        abort(404)
    offered = vendor_services(conn, vid)
    service = request.values.get('service', offered[0] if offered else '')
    if service not in offered:
        service = offered[0]
    if request.method == 'POST':
        f = request.form
        problem = f.get('problem', '').strip()[:500]
        address = f.get('address', '').strip()[:300]
        d = f.get('date', '')
        try:
            h = int(f.get('hour', ''))
        except ValueError:
            h = None
        if not problem:
            flash('Tell the vendor what is wrong. Type it, speak it, or tap a suggestion.', 'error')
        elif len(address) < 10:
            flash('Please enter your full address. It is shared only after you confirm the quote.', 'error')
        elif d not in next_days() or h not in HOURS:
            flash('Please choose a day and start time.', 'error')
        elif v['status'] != 'Free' or not slot_available(conn, vid, d, h):
            flash('That start time is no longer free. Please choose another.', 'error')
        elif conn.execute("SELECT 1 FROM requests WHERE vendor_id = ? AND customer_id = ? AND slot_date = ? AND hour = ? "
                          "AND status IN ('requested','accepted','quoted','rejected_quote','confirmed','in_progress')",
                          (vid, c['id'], d, h)).fetchone():
            flash('You already have a request with this vendor at that time.', 'error')
        else:
            cur = conn.execute("INSERT INTO requests (vendor_id, customer_id, service, problem, address, slot_date, hour, status) "
                               "VALUES (?, ?, ?, ?, ?, ?, ?, 'requested')", (vid, c['id'], service, problem, address, d, h))
            conn.commit()
            rid = cur.lastrowid
            conn.execute('INSERT OR IGNORE INTO alerts (request_id, count, last_at) VALUES (?, 0, 0)', (rid,))
            conn.close()
            return redirect(url_for('customer_request_detail', rid=rid, sent=1))
    open_days = {}
    for d in next_days():
        hours = [h for h in future_hours(d) if slot_available(conn, vid, d, h)] if v['status'] == 'Free' else []
        if hours:
            open_days[d] = hours
    conn.close()
    return render_template('customer_book.html', v=v, service=service, offered=offered,
                           problems=PROBLEMS.get(service, []), open_days=open_days, customer=c, form=request.form,
                           voice_langs=VOICE_LANGS)


@app.route('/customer/requests')
def customer_requests():
    conn = db()
    c = current_customer(conn)
    if not c:
        conn.close()
        return redirect(url_for('customer_login'))
    rows = conn.execute('SELECT r.*, v.name AS vendor_name FROM requests r JOIN vendors v ON v.id = r.vendor_id '
                        'WHERE r.customer_id = ? ORDER BY r.id DESC', (c['id'],)).fetchall()
    conn.close()
    return render_template('customer_requests.html', requests=rows, customer=c)


@app.route('/customer/requests/<int:rid>')
def customer_request_detail(rid):
    conn = db()
    c = current_customer(conn)
    if not c:
        conn.close()
        return redirect(url_for('customer_login'))
    r = conn.execute('SELECT r.*, v.name AS vendor_name, v.phone AS vendor_phone, v.id AS vid FROM requests r '
                     'JOIN vendors v ON v.id = r.vendor_id WHERE r.id = ? AND r.customer_id = ?', (rid, c['id'])).fetchone()
    if not r:
        conn.close()
        abort(404)
    rated = conn.execute('SELECT stars, comment FROM ratings WHERE request_id = ?', (rid,)).fetchone()
    conn.close()
    steps = [('requested', 'Sent'), ('accepted', 'Accepted'), ('quoted', 'Quote'), ('confirmed', 'Confirmed'), ('completed', 'Done')]
    order = {'requested': 0, 'accepted': 1, 'rejected_quote': 1, 'quoted': 2, 'confirmed': 3, 'in_progress': 3, 'completed': 4}
    return render_template('customer_request_detail.html', r=r, steps=steps, current=order.get(r['status'], -1),
                           can_cancel=can_cancel(r['status'], r['slot_date'], r['hour']),
                           show_contact=r['status'] in ('confirmed', 'in_progress', 'completed'),
                           rated=rated, sent=request.args.get('sent'), customer=c)


@app.route('/customer/requests/<int:rid>/<action>', methods=['POST'])
def customer_request_action(rid, action):
    conn = db()
    c = current_customer(conn)
    if not c:
        conn.close()
        return redirect(url_for('customer_login'))
    r = conn.execute('SELECT * FROM requests WHERE id = ? AND customer_id = ?', (rid, c['id'])).fetchone()
    if not r:
        conn.close()
        abort(404)
    f = request.form
    msg, kind = None, 'ok'
    if action == 'confirm' and r['status'] == 'quoted':
        conn.execute("UPDATE requests SET status = 'confirmed' WHERE id = ?", (rid,))
        msg = 'Quote confirmed. Your booking is set.'
    elif action == 'reject' and r['status'] == 'quoted':
        conn.execute("UPDATE requests SET status = 'rejected_quote' WHERE id = ?", (rid,))
        msg = 'Quote declined. The vendor can send a new one.'
    elif action == 'cancel':
        if not can_cancel(r['status'], r['slot_date'], r['hour']):
            msg, kind = 'This request can no longer be cancelled online. Please call the vendor.', 'error'
        else:
            conn.execute("UPDATE requests SET status = 'cancelled' WHERE id = ?", (rid,))
            conn.commit()
            conn.close()
            flash('Request cancelled. The vendor has been told.', 'ok')
            return redirect(url_for('customer_request_detail', rid=rid))
    elif action == 'rate' and r['status'] == 'completed':
        try:
            stars = int(f.get('stars', ''))
        except ValueError:
            stars = 0
        if not 1 <= stars <= 5:
            msg, kind = 'Please choose 1 to 5 stars.', 'error'
        else:
            try:
                conn.execute('INSERT INTO ratings (request_id, vendor_id, stars, comment) VALUES (?, ?, ?, ?)',
                             (rid, r['vendor_id'], stars, f.get('comment', '').strip()[:300]))
                msg = 'Thank you for rating this job.'
            except sqlite3.IntegrityError:
                msg, kind = 'You have already rated this job.', 'error'
    else:
        msg, kind = 'That step is not available right now.', 'error'
    conn.commit()
    conn.close()
    flash(msg, kind)
    return redirect(url_for('customer_request_detail', rid=rid))


@app.route('/insights')
def insights():
    conn = db()
    total = conn.execute("SELECT COUNT(*) FROM requests WHERE status = 'completed'").fetchone()[0]
    avg_rating = conn.execute('SELECT ROUND(AVG(stars), 1) FROM ratings').fetchone()[0]
    avg_minutes = conn.execute("SELECT ROUND(AVG(minutes)) FROM requests WHERE status = 'completed'").fetchone()[0]
    busiest = conn.execute("SELECT hour FROM requests WHERE status = 'completed' GROUP BY hour ORDER BY COUNT(*) DESC LIMIT 1").fetchone()
    demand = conn.execute("SELECT v.area, r.service, COUNT(*) AS n FROM requests r JOIN vendors v ON v.id = r.vendor_id "
                          "WHERE r.status NOT IN ('declined','cancelled') GROUP BY v.area, r.service ORDER BY v.area, n DESC").fetchall()
    by_service = conn.execute("SELECT service, COUNT(*) AS n FROM requests WHERE status NOT IN ('declined','cancelled') "
                              "GROUP BY service ORDER BY n DESC").fetchall()
    conn.close()
    top = {}
    for row in demand:
        top.setdefault(row['area'], {'service': row['service'], 'count': row['n']})
    return render_template('insights.html', total=total, avg_rating=avg_rating, avg_minutes=avg_minutes,
                           busiest=hour_label(busiest[0]) if busiest else None, top=top,
                           by_service=[dict(r) for r in by_service], areas=list(AREAS))



# ---------- NEW-REQUEST ALERTS ----------
# A vendor's phone rings when a request arrives, again 2 minutes later, and once more 5 minutes after that.
BASE_PUSH_PRIVATE = os.path.join(BASE, 'vapid_private.pem')
BASE_PUSH_PUBLIC = os.path.join(BASE, 'vapid_public.txt')


def push_ready():
    try:
        import pywebpush  # noqa: F401
    except ImportError:
        return False
    return os.path.exists(BASE_PUSH_PRIVATE) and os.path.exists(BASE_PUSH_PUBLIC)


def ensure_vapid():
    """Create the notification keys once. Needs the pywebpush package installed on your laptop."""
    if os.path.exists(BASE_PUSH_PRIVATE):
        return
    try:
        import base64
        from py_vapid import Vapid01
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
        v = Vapid01()
        v.generate_keys()
        v.save_key(BASE_PUSH_PRIVATE)
        raw = v.public_key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
        with open(BASE_PUSH_PUBLIC, 'w') as fh:
            fh.write(base64.urlsafe_b64encode(raw).decode().rstrip('='))
    except Exception as e:
        print('Phone notifications are off:', e)


def send_push(conn, vendor_id, title, body):
    if not push_ready():
        return
    try:
        from pywebpush import webpush
    except ImportError:
        return
    for row in conn.execute('SELECT sub FROM push_subs WHERE vendor_id = ?', (vendor_id,)).fetchall():
        try:
            webpush(subscription_info=json.loads(row['sub']),
                    data=json.dumps({'title': title, 'body': body, 'url': '/vendor/requests'}),
                    vapid_private_key=BASE_PUSH_PRIVATE,
                    vapid_claims={'sub': 'mailto:hello@vendorconnect.local'})
        except Exception as e:
            print('Notification not delivered:', e)


def claim_due_rings():
    """Rings that are due now. 1st ring: at request time. 2nd: 2 minutes later. 3rd: 5 minutes after the 2nd. Then stop."""
    now = time.time()
    to_push = []
    conn = db()
    try:
        rows = conn.execute(
            "SELECT r.id, r.vendor_id, r.service, COALESCE(a.count, 0) AS cnt, COALESCE(a.last_at, 0) AS last "
            "FROM requests r LEFT JOIN alerts a ON a.request_id = r.id WHERE r.status = 'requested'").fetchall()
        for r in rows:
            due = r['cnt'] == 0 or (r['cnt'] == 1 and now - r['last'] >= 120) or (r['cnt'] == 2 and now - r['last'] >= 300)
            if due:
                conn.execute('INSERT INTO alerts (request_id, count, last_at) VALUES (?, 1, ?) '
                             'ON CONFLICT(request_id) DO UPDATE SET count = count + 1, last_at = ?', (r['id'], now, now))
                to_push.append((r['vendor_id'], r['service']))
        conn.commit()
    finally:
        conn.close()
    # notifications are sent after the database is released, so they never block sign-ups
    for vendor_id, service in to_push:
        conn2 = db()
        try:
            send_push(conn2, vendor_id, 'New job request', '%s needs help. Open Vendor Connect to respond.' % service)
            conn2.commit()
        finally:
            conn2.close()


def alert_loop():
    while True:
        try:
            claim_due_rings()
        except Exception as e:
            print('Alert check failed:', e)
        time.sleep(15)


@app.route('/api/vendor/pending')
def api_vendor_pending():
    conn = db()
    v = current_vendor(conn)
    if not v:
        conn.close()
        return jsonify([])
    rows = conn.execute("SELECT r.id, r.service, COALESCE(a.count, 0) AS count FROM requests r "
                        "LEFT JOIN alerts a ON a.request_id = r.id WHERE r.vendor_id = ? AND r.status = 'requested'",
                        (v['id'],)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route('/api/push/key')
def api_push_key():
    if not push_ready():
        return jsonify({'key': None})
    with open(BASE_PUSH_PUBLIC) as fh:
        return jsonify({'key': fh.read().strip()})


@app.route('/api/push/subscribe', methods=['POST'])
def api_push_subscribe():
    conn = db()
    v = current_vendor(conn)
    if not v:
        conn.close()
        return jsonify({'ok': False}), 401
    conn.execute('INSERT OR IGNORE INTO push_subs (vendor_id, sub) VALUES (?, ?)',
                 (v['id'], json.dumps(request.get_json(silent=True) or {})))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


@app.route('/sw.js')
def service_worker():
    return send_from_directory(os.path.join(BASE, 'static'), 'sw.js', mimetype='application/javascript')


@app.route('/vendor/insight/<key>')
def vendor_insight(key):
    conn = db()
    v = current_vendor(conn)
    if not v:
        conn.close()
        return redirect(url_for('vendor_login'))
    d = insight_detail(conn, v, key, cur_ui())
    conn.close()
    return render_template('vendor_insight.html', d=d)


@app.route('/vendor/profile', methods=['GET', 'POST'])
def vendor_profile():
    conn = db()
    v = current_vendor(conn)
    if not v:
        conn.close()
        return redirect(url_for('vendor_login'))
    if request.method == 'POST':
        f = request.form
        name = f.get('name', '').strip()
        services = [x for x in f.getlist('services') if x in SERVICES]
        langs = [x for x in f.getlist('languages') if x in LANGUAGES]
        voice = VOICE_LANGS.get(f.get('voice_lang'), 'en-IN')
        if not name or not services or not langs:
            flash('Please keep your name, at least one service and at least one language.', 'error')
        else:
            conn.execute('UPDATE vendors SET name = ?, languages = ?, voice_lang = ? WHERE id = ?',
                         (name, ','.join(langs), voice, v['id']))
            conn.execute('DELETE FROM vendor_services WHERE vendor_id = ?', (v['id'],))
            for x in services:
                conn.execute('INSERT INTO vendor_services (vendor_id, service) VALUES (?, ?)', (v['id'], x))
            photo = save_photo(v['id'], request.files.get('photo_camera') or request.files.get('photo_gallery'))
            if photo:
                conn.execute('UPDATE vendors SET photo = ? WHERE id = ?', (photo, v['id']))
            conn.commit()
            conn.close()
            flash('Your profile is saved.', 'ok')
            return redirect(url_for('vendor_home'))
    selected = vendor_services(conn, v['id'])
    conn.close()
    return render_template('vendor_profile_edit.html', vendor=v, selected=selected)


@app.route('/customer/address-note', methods=['POST'])
def customer_address_note():
    conn = db()
    c = current_customer(conn)
    if c:
        note = (request.form.get('note') or '').strip()[:200]
        conn.execute('UPDATE customers SET address_note = ? WHERE id = ?', (note, c['id']))
        conn.commit()
    conn.close()
    return redirect(url_for('customer_home'))


def insert_retry(conn, sql, params):
    """Retries an insert for a few seconds if the database is briefly busy."""
    for attempt in range(10):
        try:
            return conn.execute(sql, params)
        except sqlite3.OperationalError as e:
            if 'locked' not in str(e).lower() or attempt == 9:
                raise
            time.sleep(1.5)


@app.route('/customer/update-location', methods=['POST'])
def customer_update_location():
    conn = db()
    c = current_customer(conn)
    if not c:
        conn.close()
        return jsonify({'place': None}), 401
    data = request.get_json(silent=True) or {}
    try:
        lat, lng = float(data.get('lat')), float(data.get('lng'))
    except (TypeError, ValueError):
        conn.close()
        return jsonify({'place': None}), 400
    area = nearest_area(lat, lng)
    save_place(conn, 'customers', c['id'], {'lat': str(lat), 'lng': str(lng)}, area)
    conn.execute('UPDATE customers SET area = ? WHERE id = ?', (area, c['id']))
    conn.commit()
    place = conn.execute('SELECT place FROM customers WHERE id = ?', (c['id'],)).fetchone()['place']
    conn.close()
    return jsonify({'place': place})


@app.route('/customer/profile')
def customer_profile():
    conn = db()
    c = current_customer(conn)
    if not c:
        conn.close()
        return redirect(url_for('customer_login'))
    total = conn.execute('SELECT COUNT(*) FROM requests WHERE customer_id = ?', (c['id'],)).fetchone()[0]
    done = conn.execute("SELECT COUNT(*) FROM requests WHERE customer_id = ? AND status = 'completed'", (c['id'],)).fetchone()[0]
    conn.close()
    return render_template('customer_profile.html', customer=c, total=total, done=done)


init_db()
ensure_vapid()
if os.environ.get('RENDER') is None or os.environ.get('ENABLE_ALERTS') == '1':
    threading.Thread(target=alert_loop, daemon=True).start()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print('Vendor Connect is running at http://localhost:%d' % port)
    app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)
