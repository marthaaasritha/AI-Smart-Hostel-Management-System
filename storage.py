"""SQLite storage and validation for the hostel demonstration app."""
from pathlib import Path
import sqlite3
import random
from smart_engine import maintenance_score

DB = Path(__file__).parent / 'hostel.db'


def connect():
    connection = sqlite3.connect(DB)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys=ON')
    return connection


def initialize():
    with connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS rooms (
          id TEXT PRIMARY KEY, block TEXT NOT NULL, capacity INTEGER NOT NULL CHECK(capacity > 0),
          maintenance INTEGER NOT NULL DEFAULT 0 CHECK(maintenance IN (0,1)));
        CREATE TABLE IF NOT EXISTS students (
          id TEXT PRIMARY KEY, name TEXT NOT NULL, department TEXT NOT NULL,
          year INTEGER NOT NULL, phone TEXT DEFAULT '', room_id TEXT REFERENCES rooms(id),
          fee_due REAL NOT NULL DEFAULT 20000 CHECK(fee_due >= 0),
          fee_paid REAL NOT NULL DEFAULT 0 CHECK(fee_paid >= 0));
        CREATE TABLE IF NOT EXISTS complaints (
          id INTEGER PRIMARY KEY AUTOINCREMENT, student_id TEXT NOT NULL REFERENCES students(id),
          category TEXT NOT NULL, description TEXT NOT NULL,
          priority TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Pending', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS visitors (
          id INTEGER PRIMARY KEY AUTOINCREMENT, visitor TEXT NOT NULL, student_id TEXT NOT NULL REFERENCES students(id),
          purpose TEXT NOT NULL, checkin TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, checkout TEXT);
        ''')
        if c.execute('SELECT COUNT(*) FROM rooms').fetchone()[0] == 0:
            c.executemany('INSERT INTO rooms (id, block, capacity) VALUES (?,?,?)',
                [(f'{block}-{i:02d}', block, 3) for block in 'ABCD' for i in range(1, 11)])
        if c.execute('SELECT COUNT(*) FROM students').fetchone()[0] == 0:
            rng = random.Random(42)
            demo = []
            for i in range(1, 66):
                block = 'ABCD'[(i - 1) // 17] if i <= 51 else 'D'
                rid = f'{block}-{((i - 1) % 17) // 2 + 1:02d}'
                demo.append((f'STU{i:03d}', f'Demo Student {i}', rng.choice(['CSE','AI & ML','ECE','MBA']), rng.randint(1,4), rid,
                             20000, rng.choice([0, 5000, 10000, 20000])))
            c.executemany('INSERT INTO students (id,name,department,year,room_id,fee_due,fee_paid) VALUES (?,?,?,?,?,?,?)', demo)
        if c.execute('SELECT COUNT(*) FROM complaints').fetchone()[0] == 0:
            c.executemany('INSERT INTO complaints(student_id,category,description,priority,status) VALUES(?,?,?,?,?)',
                [('STU001','Plumbing','Leaking water tap','High','Pending'),
                 ('STU006','Internet','Wi-Fi signal is weak','Medium','In Progress'),
                 ('STU012','Electrical','Room light not working','Medium','Resolved')])


def read(query, args=()):
    with connect() as c:
        return [dict(x) for x in c.execute(query,args).fetchall()]


def add_student(sid, name, dept, year, phone):
    with connect() as c:
        c.execute('INSERT INTO students (id,name,department,year,phone) VALUES (?,?,?,?,?)',
                  (sid.strip(),name.strip(),dept.strip(),int(year),phone.strip()))



def delete_student(sid):
    """Delete a student and their linked demo complaints/visits, freeing their bed.

    Returns (complaint_count, visitor_count) for display in the UI.
    """
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        student = c.execute('SELECT id FROM students WHERE id=?', (sid,)).fetchone()
        if student is None:
            raise ValueError('Student not found. Refresh the dashboard.')
        complaint_count = c.execute('SELECT COUNT(*) FROM complaints WHERE student_id=?', (sid,)).fetchone()[0]
        visitor_count = c.execute('SELECT COUNT(*) FROM visitors WHERE student_id=?', (sid,)).fetchone()[0]
        c.execute('DELETE FROM complaints WHERE student_id=?', (sid,))
        c.execute('DELETE FROM visitors WHERE student_id=?', (sid,))
        c.execute('DELETE FROM meal_tokens WHERE student_id=?', (sid,))
        c.execute('DELETE FROM students WHERE id=?', (sid,))
        return complaint_count, visitor_count


def add_room(block, room_number, capacity):
    """Add one room; its ID is BLOCK-NUMBER (for example A-11)."""
    block = block.strip().upper()
    number = room_number.strip().upper()
    if not block or not number or '-' in block or '-' in number:
        raise ValueError('Provide a valid block and room number.')
    if int(capacity) < 1:
        raise ValueError('Bed capacity must be at least 1.')
    rid = f'{block}-{number}'
    with connect() as c:
        c.execute('INSERT INTO rooms(id,block,capacity) VALUES(?,?,?)', (rid,block,int(capacity)))
    return rid


def add_rooms_bulk(block, start_number, count, capacity):
    """Add sequential room numbers atomically: A-11, A-12, ..."""
    block = block.strip().upper()
    start_number, count, capacity = int(start_number), int(count), int(capacity)
    if not block or '-' in block or start_number < 1 or count < 1 or count > 500 or capacity < 1:
        raise ValueError('Invalid block, room range, or bed capacity.')
    rooms = [(f'{block}-{i:02d}', block, capacity) for i in range(start_number, start_number + count)]
    with connect() as c:
        c.executemany('INSERT INTO rooms(id,block,capacity) VALUES(?,?,?)', rooms)
    return rooms


def update_room(room_id, capacity, maintenance):
    """Keep existing allocations safe while editing bed capacity/status."""
    capacity = int(capacity)
    if capacity < 1:
        raise ValueError('Room capacity must be at least 1.')
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        occupied = c.execute('SELECT COUNT(*) FROM students WHERE room_id=?', (room_id,)).fetchone()[0]
        if capacity < occupied:
            raise ValueError(f'Cannot reduce capacity below {occupied} currently allocated student(s).')
        result = c.execute('UPDATE rooms SET capacity=?, maintenance=? WHERE id=?',
                           (capacity, int(bool(maintenance)), room_id))
        if result.rowcount != 1:
            raise ValueError('Room not found.')


def delete_room(room_id):
    """Delete only an unoccupied room; protect student allocations."""
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        occupied = c.execute('SELECT COUNT(*) FROM students WHERE room_id=?', (room_id,)).fetchone()[0]
        if occupied:
            raise ValueError(f'This room has {occupied} allocated student(s). Release them first.')
        result = c.execute('DELETE FROM rooms WHERE id=?', (room_id,))
        if result.rowcount != 1:
            raise ValueError('Room not found.')


def allocate(sid, rid):
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        student = c.execute('SELECT room_id FROM students WHERE id=?',(sid,)).fetchone()
        room = c.execute('SELECT capacity,maintenance FROM rooms WHERE id=?',(rid,)).fetchone()
        if not student or not room:
            raise ValueError('Student or room not found.')
        if student['room_id']:
            raise ValueError('Release the student’s existing room first.')
        if room['maintenance']:
            raise ValueError('Room is under maintenance.')
        occupancy = c.execute('SELECT COUNT(*) FROM students WHERE room_id=?',(rid,)).fetchone()[0]
        if occupancy >= room['capacity']:
            raise ValueError('Room is already full.')
        c.execute('UPDATE students SET room_id=? WHERE id=?',(rid,sid))


def release(sid):
    with connect() as c:
        c.execute('UPDATE students SET room_id=NULL WHERE id=?',(sid,))


def pay(sid, amount):
    if amount <= 0:
        raise ValueError('Payment amount must be positive.')
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        row = c.execute('SELECT fee_due,fee_paid FROM students WHERE id=?',(sid,)).fetchone()
        if row is None:
            raise ValueError('Student not found.')
        if amount > row['fee_due'] - row['fee_paid'] + 0.001:
            raise ValueError('Payment exceeds remaining balance.')
        c.execute('UPDATE students SET fee_paid=fee_paid+? WHERE id=?',(amount,sid))


def register_complaint(sid, category, description):
    if not description.strip():
        raise ValueError('Describe the complaint.')
    priority = maintenance_score(category, description)['priority']
    with connect() as c:
        c.execute('INSERT INTO complaints(student_id,category,description,priority) VALUES (?,?,?,?)',
                  (sid,category,description.strip(),priority))
    return priority


def update_complaint(cid, status):
    with connect() as c:
        c.execute('UPDATE complaints SET status=? WHERE id=?',(status,cid))


def checkin(visitor, sid, purpose):
    if not visitor.strip() or not purpose.strip():
        raise ValueError('Visitor name and purpose are required.')
    with connect() as c:
        c.execute('INSERT INTO visitors(visitor,student_id,purpose) VALUES(?,?,?)',(visitor.strip(),sid,purpose.strip()))


def checkout(vid):
    with connect() as c:
        c.execute('UPDATE visitors SET checkout=CURRENT_TIMESTAMP WHERE id=? AND checkout IS NULL',(vid,))


def recommend(sid):
    student = read('SELECT room_id FROM students WHERE id=?',(sid,))
    if not student or student[0]['room_id']:
        return None
    options = read('''SELECT r.id,r.block,r.capacity,COUNT(s.id) AS occupied
        FROM rooms r LEFT JOIN students s ON s.room_id=r.id
        WHERE r.maintenance=0 GROUP BY r.id HAVING COUNT(s.id)<r.capacity
        ORDER BY occupied DESC,r.block,r.id LIMIT 1''')
    return options[0] if options else None
