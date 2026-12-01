# SPDX-License-Identifier: Apache-2.0
import copy
import hashlib
import unittest
from datetime import datetime, timedelta, timezone
import admission as a

class Contract(unittest.TestCase):
    def setUp(self):
        self.now=datetime.now(timezone.utc)
        self.d=dict(udid='A'*40,model='iPhone1,1')
        self.cert=b'contract certificate bytes'
        self.ids={hashlib.sha1(self.cert).hexdigest().upper()}
        self.p=dict(ExpirationDate=self.now+timedelta(days=1),Platform=['iOS'],ProvisionedDevices=[self.d['udid']],TeamIdentifier=['ABCDEFGHIJ'],ApplicationIdentifierPrefix=['ABCDEFGHIJ'],DeveloperCertificates=[self.cert],Entitlements={'get-task-allow':True,'application-identifier':'ABCDEFGHIJ.'+a.BUNDLE,'com.apple.developer.team-identifier':'ABCDEFGHIJ'})
    def test_exact(self): self.assertEqual(len(a.profile_match(self.p,self.d,self.ids,self.now)),1)
    def test_wildcard(self):
        self.p['Entitlements']['application-identifier']='ABCDEFGHIJ.*'
        self.assertEqual(len(a.profile_match(self.p,self.d,self.ids,self.now)),1)
    def test_wrong_device(self): self.assertFalse(a.profile_match(self.p,dict(self.d,udid='B'*40),self.ids,self.now))
    def test_expired(self):
        self.p['ExpirationDate']=self.now
        self.assertFalse(a.profile_match(self.p,self.d,self.ids,self.now))
    def test_wrong_cert(self): self.assertFalse(a.profile_match(self.p,self.d,set(),self.now))
    def test_wrong_app(self):
        self.p['Entitlements']['application-identifier']='ABCDEFGHIJ.com.other.*'
        self.assertFalse(a.profile_match(self.p,self.d,self.ids,self.now))
    def test_distribution(self):
        self.p['Entitlements']['get-task-allow']=False
        self.assertFalse(a.profile_match(self.p,self.d,self.ids,self.now))
    def test_device_filter(self):
        row=dict(identifier='A'*36,hardwareProperties=dict(udid='B'*40,productType='iPhone1,1',platform='iOS',reality='physical'),connectionProperties=dict(transportType='wired',pairingState='paired'),deviceProperties=dict(developerModeStatus='enabled'))
        doc=dict(info=dict(outcome='success'),result=dict(devices=[row]))
        self.assertEqual(len(a.candidates(doc)),1)
        for k,v in [('transportType','localNetwork'),('pairingState','unpaired')]:
            x=copy.deepcopy(doc);x['result']['devices'][0]['connectionProperties'][k]=v
            self.assertFalse(a.candidates(x))
        row['hardwareProperties']['reality']='simulated'
        self.assertFalse(a.candidates(doc))
    def test_file_manifest(self): self.assertEqual(len(a.FILES),13)
if __name__=='__main__': unittest.main(verbosity=2)
