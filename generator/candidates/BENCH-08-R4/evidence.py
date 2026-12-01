# SPDX-License-Identifier: Apache-2.0
"""Validate the companion evidence envelope, not authenticity or metrology."""
import base64
import hashlib
import json
import math
import re
import uuid
from datetime import datetime


def verify(raw):
    if len(raw) > 262144:
        raise ValueError('ENVELOPE_SIZE')
    env = json.loads(raw)
    if set(env) != {'schema', 'payload_base64', 'sha256'} or env['schema'] != 'freqmed.ios.companion.envelope.v1':
        raise ValueError('ENVELOPE_SCHEMA')
    data = base64.b64decode(env['payload_base64'], validate=True)
    if hashlib.sha256(data).hexdigest() != env['sha256']:
        raise ValueError('DIGEST_MISMATCH')
    p = json.loads(data)
    if set(p) != {'schema','instance_id','snapshot_id','captured_at','hardware_model','metadata','physical_identity_binding','physical_admission'} or p['schema'] != 'freqmed.ios.companion.payload.v1':
        raise ValueError('PAYLOAD_SCHEMA')
    for key in ('instance_id','snapshot_id'):
        if str(uuid.UUID(p[key])) != p[key]:
            raise ValueError('IDENTIFIER')
    if p['instance_id'] == p['snapshot_id']:
        raise ValueError('IDENTIFIER_REUSE')
    if datetime.fromisoformat(p['captured_at'].replace('Z','+00:00')).tzinfo is None:
        raise ValueError('TIMEZONE')
    if not re.fullmatch(r'iPhone[0-9]+,[0-9]+',p['hardware_model']):
        raise ValueError('MODEL')
    m = p['metadata']
    if set(m) != {'schema','device_family','ios_version','session_category','session_mode','reported_input_available','reported_input_port_types','reported_available_port_types','session_reported_rate_hz','effective_rate_verified','activation_requested','microphone_access_requested','samples_acquired','physical_admission'} or m['schema'] != 'freqmed.ios.passive-metadata.v1':
        raise ValueError('METADATA_SCHEMA')
    if any(not isinstance(m[k], str) or not m[k] or len(m[k]) > 128 for k in ('device_family','ios_version','session_category','session_mode')):
        raise ValueError('METADATA_TEXT')
    for key in ('reported_input_port_types','reported_available_port_types'):
        if not isinstance(m[key],list) or len(m[key]) > 64 or any(not isinstance(v,str) or not v or len(v)>128 for v in m[key]):
            raise ValueError('PORTS')
    rate = m['session_reported_rate_hz']
    if rate is not None and (type(rate) not in (int,float) or not math.isfinite(rate) or rate<=0):
        raise ValueError('RATE')
    if (type(m['reported_input_available']) is not bool or
            any(m[k] is not False for k in ('effective_rate_verified','activation_requested','microphone_access_requested')) or
            type(m['samples_acquired']) is not int or m['samples_acquired'] != 0 or
            m['physical_admission'] != 'HARD_DENIED' or p['physical_admission'] != 'HARD_DENIED' or
            p['physical_identity_binding'] != 'NOT_VERIFIED'):
        raise ValueError('PASSIVE_CONTRACT')
    return {'status':'PASS_INTEGRITY_ONLY','hardware_model':p['hardware_model'],
            'ios_version':m['ios_version'],'physical_identity_binding':'NOT_VERIFIED',
            'physical_admission':'HARD_DENIED','effective_rate_verified':False,
            'independent_metrology':'NOT_VERIFIED'}


def self_test():
    # Contract vectors only; no observations are generated or exported.
    p = dict(schema='freqmed.ios.companion.payload.v1',instance_id=str(uuid.uuid4()),snapshot_id=str(uuid.uuid4()),
             captured_at='2026-12-01T10:00:00Z',hardware_model='iPhone1,1',physical_identity_binding='NOT_VERIFIED',physical_admission='HARD_DENIED',
             metadata=dict(schema='freqmed.ios.passive-metadata.v1',device_family='iPhone',ios_version='15.0',session_category='contract',session_mode='contract',reported_input_available=False,reported_input_port_types=[],reported_available_port_types=[],session_reported_rate_hz=None,effective_rate_verified=False,activation_requested=False,microphone_access_requested=False,samples_acquired=0,physical_admission='HARD_DENIED'))
    def pack(v):
        data=json.dumps(v).encode()
        return json.dumps(dict(schema='freqmed.ios.companion.envelope.v1',payload_base64=base64.b64encode(data).decode(),sha256=hashlib.sha256(data).hexdigest())).encode()
    def refused(raw):
        try: verify(raw)
        except (ValueError,TypeError,KeyError): return True
        return False
    import copy
    checks=[verify(pack(p))['status']=='PASS_INTEGRITY_ONLY',verify(pack(p))['physical_identity_binding']=='NOT_VERIFIED',refused(pack(p).replace(b'sha256',b'sha255'))]
    envelope=json.loads(pack(p));envelope['sha256']='0'*64
    checks.append(refused(json.dumps(envelope).encode()))
    for key,value in [('activation_requested',True),('microphone_access_requested',True),('samples_acquired',1),('effective_rate_verified',True),('session_reported_rate_hz',-1),('physical_admission','ALLOWED')]:
        x=copy.deepcopy(p);x['metadata'][key]=value;checks.append(refused(pack(x)))
    for key,value in [('hardware_model','MacBookPro15,1'),('physical_identity_binding','VERIFIED'),('physical_admission','ALLOWED'),('instance_id','bad'),('snapshot_id',p['instance_id']),('captured_at','2026-12-01T10:00:00')]:
        checks.append(refused(pack(dict(p,**{key:value}))))
    if not all(checks): raise RuntimeError('R4_CONTRACT_FAILED '+str([i+1 for i,v in enumerate(checks) if not v]))
    print('BENCH08_R4_EVIDENCE_ASSERTIONS=%d PASS'%len(checks),flush=True)

if __name__ == '__main__':
    import sys
    if sys.argv[1:]==['--self-test']: self_test()
    elif len(sys.argv)==2:
        from pathlib import Path
        path=Path(sys.argv[1])
        if path.stat().st_size>262144: raise ValueError('ENVELOPE_SIZE')
        print(json.dumps(verify(path.read_bytes()),sort_keys=True))
    else: raise SystemExit('USAGE: evidence.py --self-test | export.json')
