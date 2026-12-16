"""Sanity checks for the perspective patch measurement."""
import unittest
import numpy as np
from feature_view import feature_view


class Project(unittest.TestCase):
    points = np.array([[-2, 10, 1], [2, 10, 1], [-2, 10, -1], [2, 10, -1]])
    normals = np.array([[0, -1, 0]] * 4)

    def test_perspective(self):
        base = feature_view(self.points, self.normals, 1000, 600, 90)
        self.assertTrue(base['inside'])
        self.assertEqual(base['center_px'], [500, 300])
        self.assertEqual(base['spans_px'], [100, 200])
        self.assertEqual(base['facing'], 1)
        far = feature_view(self.points + [0, 10, 0], -self.normals, 1000, 600, 90)
        self.assertEqual(far['spans_px'], [50, 100])
        self.assertEqual(far['facing'], -1)

    def test_clipping(self):
        self.assertFalse(feature_view(self.points + [9, 0, 0], self.normals, 1000, 600, 90)['inside'])
        for points, normals in [(self.points, self.normals * 0), (self.points * -1, self.normals),
                                (self.points, self.normals * np.nan)]:
            with self.assertRaises(ValueError):
                feature_view(points, normals, 1000, 600, 90)


if __name__ == '__main__':
    unittest.main()
