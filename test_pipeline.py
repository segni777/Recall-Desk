import unittest
import sqlite3
import pandas as pd
from pipeline import clean


class SnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect('file:reviews.db?mode=ro',uri=True)

    def test_totals(self):
        self.assertEqual(self.db.execute(
            'select sum(products),count(*),sum(exceptions),sum(class_i>0) from queue'
        ).fetchone(), (13274,4621,2,469))

    def test_classifications_preserved(self):
        self.assertEqual(self.db.execute(
            'select count(*) from queue where classes>1').fetchone()[0],2)

    def test_group_preserves_products(self):
        self.assertEqual(self.db.execute(
            "select count(distinct recall_number) from notice where event_id='92373'"
        ).fetchone()[0],123)

    def test_duplicate_ingestion_fails(self):
        first = pd.read_csv('source.csv',nrows=1,dtype=str)
        with self.assertRaisesRegex(ValueError,'Duplicate recall number'):
            clean(pd.concat([first,first],ignore_index=True))

    def test_volume(self):
        self.assertEqual(self.db.execute(
            "select notices,cases from monthly where month='2024-09'"
        ).fetchone(),(506,83))
