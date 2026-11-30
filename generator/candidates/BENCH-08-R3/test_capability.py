# SPDX-License-Identifier: Apache-2.0
import copy
import unittest
import capability as c

class Contract(unittest.TestCase):
    def setUp(self):
        # Structural contract vectors, never exported as observed hardware.
        self.snap = {'descriptors':{'pair':{'O':{'nominal_rate_hz':44100,'channels':2}}}}
        self.saved = c.BASELINE
        c.BASELINE = c.fingerprint(self.snap)
        self.addCleanup(setattr, c, 'BASELINE', self.saved)
        off = dict(authorization='NONE',certification='NOT_ISSUED',stream_opened=False,
                   physical_output='NOT_PERFORMED',physical_measurement='NOT_PERFORMED')
        self.old = dict(off,schema='freqmed.bench08.readonly.v1',capture_sha256=c.BASELINE,
                        snapshot=self.snap,metadata_stable=True,host_model='MacBookPro15,1',machine='x86_64')
        self.r2 = dict(off,schema='freqmed.bench08.r2.v1',baseline_capture_sha256=c.BASELINE,
                       host_model='MacBookPro15,1',metadata_stable=True,model_uid_match=True,
                       target=dict(identity_sha256=c.TARGET,model_uid_sha256=c.MODEL,transport_fourcc='ccwd',
                                   transport_code=int.from_bytes(b'ccwd','big'),reported_manufacturer='Apple Inc.',
                                   reported_name='iPhone contract vector',input_channels=1,output_channels=0),
                       qualification={'target_status':'IDENTITY_REPORTED_ONLY'})
    def test_denial(self):
        r=c.assess(self.old,self.r2)
        self.assertEqual(r['physical_admission'],'HARD_DENIED')
        self.assertEqual(r['g2'],'NOT_CERTIFIED')
        self.assertEqual(r['g3'],'NOT_AUTHORIZED')
    def test_rate_not_inferred(self):
        r=c.assess(self.old,self.r2)
        self.assertIsNone(r['continuity']['effective_sample_rate_hz'])
        self.assertIsNone(r['autonomous_ios']['effective_sample_rate_hz'])
    def test_not_autonomous(self):
        self.assertEqual(c.assess(self.old,self.r2)['autonomous_ios']['status'],'SOURCE_CANDIDATE_ONLY')
    def test_snapshot_mutation(self):
        self.snap['descriptors']['pair']['O']['channels']=3
        with self.assertRaises(ValueError):c.assess(self.old,self.r2)
    def test_target_mutations(self):
        for k,v in [('identity_sha256','x'),('model_uid_sha256','x'),('transport_fourcc','virt'),('transport_code',0),('reported_manufacturer','Other'),('reported_name','Unknown'),('input_channels',2),('output_channels',1)]:
            with self.subTest(k=k):
                b=copy.deepcopy(self.r2);b['target'][k]=v
                with self.assertRaises(ValueError):c.assess(self.old,b)
    def test_activation_refused(self):
        for k,v in [('authorization','YES'),('stream_opened',True),('physical_output','PERFORMED'),('physical_measurement','PERFORMED'),('certification','ISSUED')]:
            with self.subTest(k=k):
                b=dict(self.r2,**{k:v})
                with self.assertRaises(ValueError):c.assess(self.old,b)
    def test_owner_fields(self):
        self.assertEqual(c.owner_fields('iPhone 15 Pro Max','18.1'),('iPhone 15 Pro Max','18.1'))
        with self.assertRaises(ValueError):c.owner_fields('other','18.1')
        with self.assertRaises(ValueError):c.owner_fields(None,'unknown')
    def test_no_private_name(self):
        self.assertNotIn('iPhone contract vector',str(c.assess(self.old,self.r2)))

if __name__=='__main__':unittest.main(verbosity=2)
