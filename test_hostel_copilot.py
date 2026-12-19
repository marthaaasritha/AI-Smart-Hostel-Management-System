import pandas as pd
from hostel_copilot import detect_intent, parse_arrivals, respond


def data():
    rooms=pd.DataFrame([{'id':'A-01','block':'A','capacity':3,'occupied':2,'available':1,'maintenance':0},
                        {'id':'B-02','block':'B','capacity':3,'occupied':0,'available':3,'maintenance':1}])
    students=pd.DataFrame([{'id':'S1','room_id':'A-01','fee_due':20000,'fee_paid':5000},
                           {'id':'S2','room_id':None,'fee_due':20000,'fee_paid':20000}])
    complaints=pd.DataFrame([{'id':1,'category':'Electrical','description':'smoke','status':'Pending'}])
    visitors=pd.DataFrame([{'id':1,'checkout':None}])
    return rooms,students,complaints,visitors


def test_routing():
    assert detect_intent('What if 80 new students arrive?')=='scenario'
    assert detect_intent('Show all complaints')=='complaints'
    assert detect_intent('unpaid fees')=='fees'


def test_arrival_input():
    assert parse_arrivals('100 new students arrive')==100
    assert parse_arrivals('1500 new students arrive') is None
    assert parse_arrivals('hello') is None


def test_available_maintenance_filter():
    message, trace=respond('How many beds available?',*data())
    assert '1' in message
    assert 'maintenance' in message
    assert len(trace)>=3


def test_scenario_and_no_mutation():
    r,s,c,v=data()
    before=r.copy(deep=True)
    message,_=respond('What if 5 new students arrive?',r,s,c,v,'Prompt chaining')
    assert '4' in message and '2' in message
    pd.testing.assert_frame_equal(before,r)


def test_missing_intent():
    message,_=respond('Tell me a joke',*data())
    assert 'could not confidently' in message


def test_critical_priority():
    message,_=respond('Show urgent complaints',*data())
    assert 'Critical' in message
