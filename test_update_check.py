import unittest,json
import update_check as u
import validate_acceptance_pt as a
def release(tag,pre=True):
    return {'tag_name':tag,'draft':False,'prerelease':pre,'assets':[{'name':'EinwardSetup-'+tag[1:]+'.exe','state':'uploaded','digest':'sha256:'+'a'*64,'browser_download_url':'https://untrusted.invalid/x'}]}
class UpdateTests(unittest.TestCase):
    def test_numeric(self):self.assertGreater(u.version('0.12.0-beta'),u.version('0.9.0-beta'))
    def test_stable(self):self.assertGreater(u.version('1.0.0'),u.version('1.0.0-beta'))
    def test_url(self):
        x=u.select([release('v0.12.0-beta')],'0.11.0-beta')
        self.assertEqual(x['url'],u.BASE+'v0.12.0-beta')
    def test_channel(self):self.assertIsNone(u.select([release('v2.0.0-beta')],'1.0.0',False))
    def test_draft(self):
        x=release('v1.0.0');x['draft']=True
        self.assertIsNone(u.select([x],'0.9.0-beta'))
    def test_missing_asset(self):
        x=release('v1.0.0');x['assets']=[]
        self.assertIsNone(u.select([x],'0.9.0-beta'))
    def test_tag(self):self.assertIsNone(u.select([release('v1.0.0/evil')],'0.9.0-beta'))
    def test_old(self):self.assertIsNone(u.select([release('v0.11.0-beta')],'0.12.0-beta'))
    def test_scores(self):
        self.assertTrue(a.score('data','{"n":2.0}',{'n':2}))
        self.assertFalse(a.score('data','{"n":true}',{'n':1}))
        self.assertFalse(a.score('research','{"x":0}',{'x':False}))
        self.assertFalse(a.score('universal','{"ordem":["b","a"]}',{'ordem':['a','b']}))
        self.assertFalse(a.score('creator','Privacidade 100% garantida',None))
if __name__=='__main__':unittest.main()
