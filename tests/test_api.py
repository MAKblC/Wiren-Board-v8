import unittest
from app import create_app
class ApiTest(unittest.TestCase):
    def setUp(self):
        self.client=create_app({'simulation':True}).test_client()
    def test_index(self):
        self.assertEqual(self.client.get('/').status_code,200)
    def test_status(self):
        self.assertTrue(self.client.get('/api/status').json['simulation'])
    def test_switch(self):
        self.assertEqual(self.client.post('/api/control',json={'device':'pump','state':True}).status_code,200)
        self.assertTrue(self.client.get('/api/status').json['actuators']['pump'])
    def test_invalid(self):
        for data in [[],{'device':[],'state':True},{'device':'pump','state':1},{'device':'bad','state':True}]:
            self.assertEqual(self.client.post('/api/control',json=data).status_code,400)
    def test_origin(self):
        self.assertEqual(self.client.post('/api/control',json={'device':'pump','state':True},headers={'Origin':'http://other.example'}).status_code,403)
if __name__=='__main__':unittest.main()
