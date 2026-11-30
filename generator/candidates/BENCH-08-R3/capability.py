# SPDX-License-Identifier: Apache-2.0
"""Offline capability classification. No audio or hardware access."""
import hashlib
import json
import re

BASELINE = 'dc17722b6daff6840ed8b3f7d5b9eebf6ad8645a555c5bcd10b97b27ea17c4d4'
TARGET = '6367c96a54df1b9f9cfe4969db9a2d6bf9341051c5982587d80856535ebc4881'
MODEL = '79e2a3f58709b345f35433751b6e15d1f7573c585a7488326d03d64b2e35f56a'

def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

def assess(old, target, phone_model=None, ios_version=None):
    if (old.get('schema') != 'freqmed.bench08.readonly.v1' or old.get('capture_sha256') != BASELINE
            or fingerprint(old['snapshot']) != BASELINE or old.get('metadata_stable') is not True
            or old.get('host_model') != 'MacBookPro15,1' or old.get('machine') != 'x86_64'):
        raise ValueError('BENCH08_BASELINE')
    if (target.get('schema') != 'freqmed.bench08.r2.v1' or target.get('baseline_capture_sha256') != BASELINE
            or target.get('host_model') != old['host_model'] or target.get('metadata_stable') is not True
            or target.get('model_uid_match') is not True):
        raise ValueError('R2_BASELINE')
    t = target.get('target') or {}
    q = target.get('qualification') or {}
    if (t.get('identity_sha256') != TARGET or t.get('model_uid_sha256') != MODEL
            or t.get('transport_fourcc') != 'ccwd' or t.get('transport_code') != int.from_bytes(b'ccwd','big')
            or t.get('reported_manufacturer') != 'Apple Inc.' or 'iphone' not in str(t.get('reported_name','')).lower()
            or t.get('input_channels') != 1 or t.get('output_channels') != 0
            or q.get('target_status') != 'IDENTITY_REPORTED_ONLY'):
        raise ValueError('R2_TARGET')
    for r in (old, target):
        if (r.get('authorization') != 'NONE' or r.get('certification') != 'NOT_ISSUED'
                or r.get('stream_opened') is not False or r.get('physical_output') != 'NOT_PERFORMED'
                or r.get('physical_measurement') != 'NOT_PERFORMED'):
            raise ValueError('NONEMISSION_CONTRACT')
    pair = old['snapshot']['descriptors']['pair']
    return {'schema':'freqmed.bench08.r3.v1','host_model':old['host_model'],
            'baseline_capture_sha256':BASELINE,'r2_report_sha256':fingerprint(target),
            'mac_nominal_rate_hz':pair['O']['nominal_rate_hz'],
            'mac_output_channels':pair['O']['channels'],
            'continuity':{'status':'DECLARED_IPHONE_INPUT','transport':'ccwd','channels':1,
                          'clock_independence':'NOT_VERIFIED','effective_sample_rate_hz':None},
            'autonomous_ios':{'status':'SOURCE_CANDIDATE_ONLY','model_owner_reported':phone_model,
                              'ios_owner_reported':ios_version,'physical_identity_binding':'NOT_VERIFIED',
                              'effective_sample_rate_hz':None,'clock_accuracy':'NOT_VERIFIED'},
            'frequency_measurement':'NOT_PERFORMED','pressure_measurement':'NOT_PERFORMED',
            'calibration':'NOT_VERIFIED','uncertainty':'NOT_ESTIMATED','independent_stop':'NOT_VERIFIED',
            'g2':'NOT_CERTIFIED','g3':'NOT_AUTHORIZED','physical_admission':'HARD_DENIED'}

def owner_fields(model, version):
    if model is not None and not re.fullmatch(r'iPhone(?:[ A-Za-z0-9+.-]{0,40})', model):
        raise ValueError('MODEL_LABEL')
    if version is not None and not re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,3}){0,2}', version):
        raise ValueError('IOS_VERSION')
    return model, version
