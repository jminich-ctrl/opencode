import unittest


class MuestraQueFalla(unittest.TestCase):
    def test_uno(self):
        self.assertEqual(1, 2)
