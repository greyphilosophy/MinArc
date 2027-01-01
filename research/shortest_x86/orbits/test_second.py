import unittest
from . import second
from .joint import read


class SecondTests(unittest.TestCase):
    def test_control(self):
        self.assertEqual(second.audit()['total'], 569139)
        for name in second.MENU:
            src, _ = second.render(name)
            self.assertIn('if(file>=10){', src)
            self.assertIn('else active=correction[0];', src)

    def test_prefix(self):
        cells = read('second.json')
        for row in cells['isolated']['forecast']['rows']:
            row['groups'][0]['ideal_bytes'] += 0.1
        with self.assertRaisesRegex(ValueError, 'first group'):
            second.check(cells)
