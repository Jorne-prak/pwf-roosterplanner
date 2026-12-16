import unittest
import pandas as pd
from pwf_release_gate_v010 import controleer_dekking,RoosterControleFout
class Tests(unittest.TestCase):
 def setUp(self):
  self.data={'Lesbehoefte':pd.DataFrame([{'leerling':'TEST001','vak':'Techniek','aantal_blokken':2}])}
  self.rows=pd.DataFrame([{'leerling':'TEST001','vak':'Techniek','dag':'Ma','blok':1,'docent':'D1','lokaal':'L1'},
                           {'leerling':'TEST001','vak':'Techniek','dag':'Ma','blok':2,'docent':'D1','lokaal':'L1'}])
 def test_complete(self):
  r=controleer_dekking(self.data,self.rows);self.assertTrue(r['volledig']);self.assertEqual(r['gevraagd'],2)
 def test_missing(self):self.assertFalse(controleer_dekking(self.data,self.rows.iloc[:1])['volledig'])
 def test_extra(self):self.assertFalse(controleer_dekking(self.data,pd.concat([self.rows,self.rows.iloc[:1]]))['volledig'])
 def test_collision(self):
  rows=self.rows.copy();rows.loc[1,'blok']=1
  self.assertFalse(controleer_dekking(self.data,rows)['volledig'])
 def test_schema(self):
  with self.assertRaises(RoosterControleFout):controleer_dekking(self.data,self.rows.drop(columns=['docent']))
if __name__=='__main__':unittest.main(verbosity=2)
