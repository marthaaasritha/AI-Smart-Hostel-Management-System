import unittest
import pandas as pd
from smart_engine import occupancy_summary, maintenance_score, simulate_arrivals, smart_alerts


class SmartEngineTests(unittest.TestCase):
    def setUp(self):
        self.rooms = pd.DataFrame([
            {'id':'A-01','block':'A','capacity':3,'occupied':2,'available':1,'maintenance':0},
            {'id':'A-02','block':'A','capacity':2,'occupied':0,'available':2,'maintenance':1},
        ])
        self.students = pd.DataFrame([
            {'id':'S1','room_id':'A-01','fee_due':20000,'fee_paid':10000},
            {'id':'S2','room_id':None,'fee_due':20000,'fee_paid':20000},
        ])

    def test_occupancy(self):
        self.assertEqual(occupancy_summary(self.rooms)['available'],3)
        self.assertAlmostEqual(occupancy_summary(self.rooms)['rate'],40)

    def test_priority_explainer(self):
        self.assertEqual(maintenance_score('Electrical','sparking and smoke')['priority'],'Critical')
        self.assertEqual(maintenance_score('Furniture','chair')['priority'],'Low')

    def test_scenario_excludes_maintenance(self):
        self.assertEqual(simulate_arrivals(self.rooms,3)['shortage'],2)
        self.assertEqual(simulate_arrivals(self.rooms,3,3)['shortage'],0)

    def test_alerts(self):
        alerts=smart_alerts(self.rooms,self.students,pd.DataFrame(columns=['id','category','description','status']))
        self.assertTrue(any(a['area']=='Maintenance' for a in alerts))
        self.assertTrue(any('without assigned rooms' in a['title'].lower() for a in alerts))

if __name__ == '__main__':
    unittest.main()
