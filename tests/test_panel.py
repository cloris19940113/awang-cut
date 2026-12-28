import unittest
from scripts.panel_mask import mask

class Panel(unittest.TestCase):
    def test_white_type_inside(self):
        white=b'\xff'*12
        row=bytes([255,255,30,30,255,255,255,30,30,30,255,255])
        alpha=mask(white+row+white,12,3)
        self.assertEqual(alpha[:12]+alpha[-12:],bytes(24))
        self.assertEqual(alpha[12:24],bytes(3)+bytes([255])*6+bytes(3))
    def test_short(self):
        with self.assertRaises(ValueError):mask(b'',2,3)
