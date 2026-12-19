"""Automated checks for one-token-per-meal, serving limits, and timetable rules."""
import sqlite3
import pytest
import mess

@pytest.fixture
def db(tmp_path):
    path = tmp_path/'test_mess.db'
    def connect():
        c=sqlite3.connect(path)
        c.row_factory=sqlite3.Row
        c.execute('PRAGMA foreign_keys=ON')
        return c
    with connect() as c:
        c.execute('CREATE TABLE students(id TEXT PRIMARY KEY, name TEXT)')
        c.executemany('INSERT INTO students(id,name) VALUES(?,?)', [('S1','One'),('S2','Two'),('S3','Three')])
    mess.init(connect)
    return connect

def test_schedule_defaults_and_edit(db):
    assert len(mess.schedule(db))==3
    mess.change_schedule(db,'Lunch','12:00','14:30','Rice and vegetables','Same 1 plate per student',100)
    lunch = next(x for x in mess.schedule(db) if x['meal']=='Lunch')
    assert (lunch['start_time'],lunch['portion'])==('12:00','Same 1 plate per student')
    with pytest.raises(ValueError):
        mess.change_schedule(db,'Lunch','15:00','14:00','Rice','A plate',100)

def test_unique_token_and_one_time_redeem(db):
    code=mess.issue_one(db,'S1','2026-11-16','Lunch')
    with pytest.raises(ValueError,match='already has'):
        mess.issue_one(db,'S1','2026-11-16','Lunch')
    assert mess.redeem(db,code,demo_override=True)=='Lunch'
    with pytest.raises(ValueError,match='already redeemed'):
        mess.redeem(db,code,demo_override=True)
    assert mess.tokens(db,'2026-11-16','Lunch')[0]['status']=='Redeemed'

def test_bulk_does_not_duplicate_and_enforces_limit(db):
    mess.change_schedule(db,'Breakfast','07:30','09:00','Idli','Two idlis',2)
    result=mess.issue_bulk(db,'2026-11-16','Breakfast')
    assert result=={'issued':2,'already_had':0,'no_capacity':1}
    assert mess.issue_bulk(db,'2026-11-16','Breakfast')=={'issued':0,'already_had':2,'no_capacity':1}
    assert len(mess.tokens(db,'2026-11-16','Breakfast'))==2

def test_token_requires_valid_time_without_override(db):
    code=mess.issue_one(db,'S1','2020-01-01','Dinner')
    with pytest.raises(ValueError,match='Outside scheduled'):
        mess.redeem(db,code)

def test_unknown_student_cannot_receive_token(db):
    with pytest.raises(ValueError,match='Student not found'):
        mess.issue_one(db,'missing','2026-11-16','Lunch')
