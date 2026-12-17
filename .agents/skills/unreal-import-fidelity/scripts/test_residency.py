import unittest
from residency import audit


class TestResidency(unittest.TestCase):
    albedo = '96 M_Hand Albedo 4096x4096 mips 13/13 srgb 1 format 56'
    oxide = '1 T_Oxide 2048x1024 12/12'

    def test_order_independent(self):
        rows = [self.albedo, self.oxide, self.oxide]
        self.assertTrue(audit(rows, rows[::-1])['passed'])

    def test_channels(self):
        for a, b in [('srgb 1', 'srgb 0'), ('format 56', 'format 23'), ('M_Hand', 'Fallback'),
                     ('13/13', '9/9'), ('96 ', '99 ')]:
            r = audit([self.albedo], [self.albedo.replace(a, b)])
            self.assertFalse(r['passed'])
            self.assertEqual(len(r['missing']), 1)

    def test_shared(self):
        r = audit([self.oxide]*3, [self.oxide]*2)
        self.assertFalse(r['passed'])
        self.assertEqual(r['missing'][0]['uses'], 1)

    def test_partial(self):
        r = audit([self.oxide], [self.oxide.replace('12/12', '7/12')])
        self.assertEqual(r['incomplete'][0]['highestResident'], [64, 32])
        self.assertFalse(r['passed'])

    def test_no_mips(self):
        r = audit([self.oxide], [self.oxide.replace('12/12', '0/12')])
        self.assertIsNone(r['incomplete'][0]['highestResident'])

    def test_malformed(self):
        for rows in ([], ['bad'], [self.oxide.replace('12/12', '13/12')],
                     [self.oxide.replace('12/12', '13/13')]):
            with self.assertRaises(ValueError):
                audit([self.oxide], rows)
        with self.assertRaises(ValueError):
            audit([self.albedo.replace('13/13', '8/13')], [self.albedo])
