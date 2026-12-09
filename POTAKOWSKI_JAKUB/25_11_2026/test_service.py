"""Isolated in-memory integration tests against the supplied dataset."""
import sqlite3
import unittest
from pathlib import Path

import service

ROOT = Path(__file__).resolve().parent


class WorkshopServiceCase(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.execute('PRAGMA foreign_keys = ON')
        for filename in ('schema.sql','seed.sql'):
            self.db.executescript((ROOT/'database'/filename).read_text(encoding='utf-8'))

    def tearDown(self):
        self.db.close()

    def test_create_and_read(self):
        new_id = service.create_order(self.db, 12, 4, 'Noise from axle')
        self.assertEqual(service.get_order(self.db,new_id)['description'], 'Noise from axle')
        self.assertEqual(service.get_order(self.db,new_id)['status'], 'received')

    def test_vehicle_does_not_exist(self):
        count = self.db.execute('SELECT COUNT(*) FROM service_orders').fetchone()[0]
        with self.assertRaises(LookupError):
            service.create_order(self.db, 100, 1, 'New job')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM service_orders').fetchone()[0], count)

    def test_mechanic_inactive(self):
        with self.assertRaises(ValueError):
            service.create_order(self.db, 12, 5, 'New job')

    def test_completed_order_cannot_change(self):
        with self.assertRaises(ValueError):
            service.add_service_to_order(self.db, 1, 5, 2, 900)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM order_services WHERE order_id=1').fetchone()[0],2)
        self.assertEqual(service.get_order(self.db,1)['status'],'completed')

    def test_empty_order_cannot_finish(self):
        new_id = service.create_order(self.db, 12, 1, 'Just created')
        with self.assertRaises(ValueError):
            service.complete_order(self.db,new_id)
        self.assertIsNone(service.get_order(self.db,new_id)['completed_at'])

    def test_append_changes_status_and_finish(self):
        new_id = service.create_order(self.db, 12, 4, 'Inspect tyres')
        service.add_service_to_order(self.db, new_id, 4, 1.25, 300)
        self.assertEqual(service.get_order(self.db,new_id)['status'],'in_progress')
        service.complete_order(self.db,new_id)
        self.assertEqual(service.get_order(self.db,new_id)['total_price'],300)
        self.assertEqual(service.get_order(self.db,new_id)['status'],'completed')

    def test_duplicate_line_does_not_change_order(self):
        previous=service.get_order(self.db,5)
        with self.assertRaises(ValueError):
            service.add_service_to_order(self.db,5,3,1,50)
        self.assertEqual(service.get_order(self.db,5),previous)

    def test_cancelled_order_cannot_finish(self):
        with self.assertRaises(ValueError):
            service.complete_order(self.db,12)


if __name__=='__main__':
    unittest.main()
