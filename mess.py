"""Fair-portion hostel mess tokens, using the same SQLite database as the dashboard.

A token means eligibility for ONE standard meal portion, not proof of nutritional
adequacy or actual serving quantity. The physical serving is performed by staff.
"""
from datetime import date, datetime, time
from zoneinfo import ZoneInfo
import secrets
import sqlite3

MEALS = ('Breakfast', 'Lunch', 'Dinner')
TZ = ZoneInfo('Asia/Kolkata')
DEFAULTS = (
    ('Breakfast', '07:30', '09:00', 'Idli / Dosa / Upma', '1 standard breakfast plate', 500),
    ('Lunch', '12:30', '14:00', 'Rice, dal, curry and curd', 'Rice 200 g + dal 150 ml + curry 100 g', 500),
    ('Dinner', '19:00', '20:30', 'Rice or chapati with dal and curry', '1 standard dinner plate', 500),
)


def now_local():
    return datetime.now(TZ)


def init(connect):
    """Create tables safely without resetting existing student or room records."""
    with connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS meal_schedule (
          meal TEXT PRIMARY KEY CHECK(meal IN ('Breakfast','Lunch','Dinner')),
          start_time TEXT NOT NULL, end_time TEXT NOT NULL,
          menu TEXT NOT NULL, portion TEXT NOT NULL,
          token_limit INTEGER NOT NULL CHECK(token_limit > 0));
        CREATE TABLE IF NOT EXISTS meal_tokens (
          code TEXT PRIMARY KEY, student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
          meal_date TEXT NOT NULL, meal TEXT NOT NULL REFERENCES meal_schedule(meal),
          status TEXT NOT NULL DEFAULT 'Issued' CHECK(status IN ('Issued','Redeemed')),
          issued_at TEXT NOT NULL, redeemed_at TEXT,
          UNIQUE(student_id, meal_date, meal));
        CREATE INDEX IF NOT EXISTS idx_meal_tokens_date_meal ON meal_tokens(meal_date,meal);
        ''')
        for entry in DEFAULTS:
            c.execute('''INSERT OR IGNORE INTO meal_schedule
              (meal,start_time,end_time,menu,portion,token_limit) VALUES(?,?,?,?,?,?)''', entry)


def validate_window(start, end):
    try:
        first = time.fromisoformat(start)
        last = time.fromisoformat(end)
    except (TypeError, ValueError):
        raise ValueError('Meal timings must be in HH:MM format.')
    if first >= last:
        raise ValueError('Ending time must be later than starting time.')
    return True


def change_schedule(connect, meal, start, end, menu, portion, limit):
    validate_window(start, end)
    if meal not in MEALS:
        raise ValueError('Unknown meal type.')
    if not menu.strip() or not portion.strip():
        raise ValueError('Menu and standard portion must not be empty.')
    if not 1 <= int(limit) <= 100000:
        raise ValueError('Token limit must be between 1 and 100,000.')
    with connect() as c:
        c.execute('''UPDATE meal_schedule SET start_time=?,end_time=?,menu=?,portion=?,token_limit=? WHERE meal=?''',
                  (start, end, menu.strip(), portion.strip(), int(limit), meal))


def schedule(connect):
    with connect() as c:
        return [dict(row) for row in c.execute('''SELECT * FROM meal_schedule
             ORDER BY CASE meal WHEN 'Breakfast' THEN 1 WHEN 'Lunch' THEN 2 ELSE 3 END''')]


def tokens(connect, day=None, meal=None):
    stmt = '''SELECT t.code, t.student_id, s.name AS student_name, t.meal_date, t.meal,
           t.status, t.issued_at, t.redeemed_at FROM meal_tokens t
           JOIN students s ON s.id=t.student_id WHERE 1=1'''
    args = []
    if day is not None:
        stmt += ' AND t.meal_date=?'
        args.append(str(day))
    if meal is not None:
        stmt += ' AND t.meal=?'
        args.append(meal)
    stmt += ' ORDER BY t.meal_date DESC,t.meal,t.student_id'
    with connect() as c:
        return [dict(row) for row in c.execute(stmt, args)]


def issue_one(connect, student_id, day, meal):
    if meal not in MEALS:
        raise ValueError('Select a valid meal.')
    day = date.fromisoformat(str(day)).isoformat()
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        if c.execute('SELECT 1 FROM students WHERE id=?',(student_id,)).fetchone() is None:
            raise ValueError('Student not found.')
        settings = c.execute('SELECT token_limit FROM meal_schedule WHERE meal=?',(meal,)).fetchone()
        count = c.execute('SELECT COUNT(*) FROM meal_tokens WHERE meal_date=? AND meal=?',(day,meal)).fetchone()[0]
        existing = c.execute('SELECT code FROM meal_tokens WHERE student_id=? AND meal_date=? AND meal=?',
                             (student_id,day,meal)).fetchone()
        if existing:
            raise ValueError('This student already has a token for this meal and date.')
        if count >= settings['token_limit']:
            raise ValueError('Meal token limit reached. Please review dining capacity.')
        code = 'MEAL-' + secrets.token_hex(5).upper()
        c.execute('''INSERT INTO meal_tokens(code,student_id,meal_date,meal,issued_at)
                     VALUES (?,?,?,?,?)''',(code,student_id,day,meal,now_local().isoformat(timespec='seconds')))
        return code


def issue_bulk(connect, day, meal):
    """Issue one token per student; don't overwrite redeemed or existing tokens.

    Returns counts (issued, already_had, no_capacity). Atomic across all students.
    """
    if meal not in MEALS:
        raise ValueError('Select a valid meal.')
    day = date.fromisoformat(str(day)).isoformat()
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        limit_row = c.execute('SELECT token_limit FROM meal_schedule WHERE meal=?',(meal,)).fetchone()
        if not limit_row:
            raise ValueError('Meal schedule missing.')
        count = c.execute('SELECT COUNT(*) FROM meal_tokens WHERE meal_date=? AND meal=?',(day,meal)).fetchone()[0]
        missing = c.execute('''SELECT s.id FROM students s WHERE NOT EXISTS
            (SELECT 1 FROM meal_tokens t WHERE t.student_id=s.id AND t.meal_date=? AND t.meal=?)
            ORDER BY s.id''',(day,meal)).fetchall()
        all_count = c.execute('SELECT COUNT(*) FROM students').fetchone()[0]
        issued = 0
        for student in missing:
            if count >= limit_row['token_limit']:
                break
            code = 'MEAL-' + secrets.token_hex(5).upper()
            c.execute('INSERT INTO meal_tokens(code,student_id,meal_date,meal,issued_at) VALUES(?,?,?,?,?)',
                      (code,student['id'],day,meal,now_local().isoformat(timespec='seconds')))
            count += 1
            issued += 1
        return {'issued':issued,'already_had':all_count-len(missing),'no_capacity':len(missing)-issued}


def within_serving_window(day, start, end, current=None):
    """Check whether a token may be served now (Asia/Kolkata).

    >>> within_serving_window('2026-11-16', '12:00', '14:00', datetime(2026,11,16,13,0,tzinfo=TZ))
    True
    >>> within_serving_window('2026-11-16', '12:00', '14:00', datetime(2026,11,16,15,0,tzinfo=TZ))
    False
    """
    current = current or now_local()
    return str(day) == current.date().isoformat() and time.fromisoformat(start) <= current.time().replace(tzinfo=None) <= time.fromisoformat(end)


def redeem(connect, code, demo_override=False):
    """Redeem a token once. Staff should verify student and serve the posted portion."""
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        token = c.execute('''SELECT t.status,t.meal_date,t.meal,m.start_time,m.end_time
           FROM meal_tokens t JOIN meal_schedule m ON m.meal=t.meal WHERE t.code=?''',
           (code.strip(),)).fetchone()
        if token is None:
            raise ValueError('Unknown token code.')
        if token['status'] == 'Redeemed':
            raise ValueError('Token already redeemed; duplicate serving blocked.')
        if not demo_override and not within_serving_window(token['meal_date'],token['start_time'],token['end_time']):
            raise ValueError('Outside scheduled serving time/date. Use demo override only for supervised testing.')
        c.execute('''UPDATE meal_tokens SET status='Redeemed',redeemed_at=?
             WHERE code=? AND status='Issued' ''',(now_local().isoformat(timespec='seconds'),code.strip()))
        return token['meal']
