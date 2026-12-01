import unittest
from demo import Demo, END

class TestDemo(unittest.TestCase):
    def test_fragment(self):
        d=Demo(); self.assertEqual(d.feed(b'P\xff'),[]); self.assertEqual(d.feed(b'\xff\xff'),[b'P'])
    def test_multiple(self):
        d=Demo(); self.assertEqual(d.feed(b'junk'+END+b'B'+END+b'P'+END),[b'B',b'P'])
    def test_count(self):
        d=Demo(); self.assertIn(b'nCount.val=1'+END,d.reply(b'B')); self.assertIn(b'nCount.val=1'+END,d.reply(b'P')); self.assertIn(b'vaAge.val=0'+END,d.reply(b'P'))

if __name__=='__main__': unittest.main()
