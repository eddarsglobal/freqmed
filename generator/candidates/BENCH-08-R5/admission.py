# SPDX-License-Identifier: Apache-2.0
"""Local development deployment predicates; never grants physical admission."""
import hashlib
import json
import pathlib
import re
from datetime import datetime, timezone

BUNDLE = 'com.eddarsglobal.freqmed.companion'
BINARY = '18a6c3cf92f2a247df21eed9c39c27d49c75079df6b76de3b7177f84ba07cb76'
FILES = {
 'FREQMEDCompanion': BINARY,
 'Info.plist':'4e0a6fd6444a70aa366458d45843ecce289e0f95913532365cddc650603dcfcf',
 'PrivacyInfo.xcprivacy':'3e4a93cbe86acef7dd7e063a28c849992f556e7f52cadc5f37c1e8b0e1b54686',
 'ar.lproj/Localizable.strings':'c1baf0f6b27b3a910e6e5588fc145dc6f9a308a5cc4367d02410c4e8db482d02',
 'de.lproj/Localizable.strings':'cb58955b759df188da4bfe911dcbd2a3c5d8622cc455037204694e0e324f2c26',
 'en.lproj/Localizable.strings':'ace9e84262ce59c7217f2193dcd2c06f60c398f0adb003897a33879190dc9542',
 'es.lproj/Localizable.strings':'a2124451229e42c21fb36b9f2bb9c950bf86673cb049b68529cc7c24e730c03b',
 'fr.lproj/Localizable.strings':'ed0f479498ff9c7b9dadbfa43fa9ed7c029f3452138991e4eaff4304fe2f9e68',
 'hr.lproj/Localizable.strings':'175d15d6c43ce2a9945ded194849c81d2d4176b7acb248bb6f1ba526241b18d4',
 'it.lproj/Localizable.strings':'475269d2e44df301b68e2b2aa4e8d40c121147d98aa1d7647ec6cea42c7be537',
 'ko.lproj/Localizable.strings':'e5bcc5de2e37b07a4c90e40eb06961e8d71a5180487636b069fd522a6237ff92',
 'pt.lproj/Localizable.strings':'907a199e26da426be53dc35df213eb1858f6e23dfe3c3702f043afdae5ecf171',
 'zh-Hans.lproj/Localizable.strings':'15d79dd5b0413e0f0957f4644428b2aea73d4e5fa575947120b51f9b12c7281d'}

def sha(data): return hashlib.sha256(data).hexdigest()

def read_json(path):
    if path.stat().st_size>2_000_000: raise ValueError('JSON_SIZE')
    return json.loads(path.read_bytes())

def verify_build(build):
    r=read_json(build/'BUILD_EVIDENCE.json')
    expected=dict(schema='freqmed.bench08.r4.build.v1',status='PASS_UNSIGNED_ARM64_IPHONEOS',
        binary_sha256=BINARY,source_parent='cb1d87eac8bbfc99cbb4c0ffc2e47a6a970a187d',
        parent_blob='90e2d17ac1ef7e802d936a8ff8085f5e6e307c87',
        r3_report_sha256='7d8ec71edbb831a5ddb525e42ea8291952a55d3a45d8cee56372188075af95a5',
        physical_admission='HARD_DENIED',g2='NOT_CERTIFIED',g3='NOT_AUTHORIZED')
    if any(r.get(k)!=v for k,v in expected.items()) or r.get('signed') is not False or r.get('deployed') is not False or r.get('files')!=FILES:
        raise ValueError('R4_RECEIPT_MISMATCH')
    app=build/'FREQMEDCompanion.app'
    if app.is_symlink() or not app.is_dir(): raise ValueError('APP_PATH')
    found={}
    for p in app.rglob('*'):
        if p.is_symlink(): raise ValueError('SYMLINK')
        if p.is_file():
            if p.stat().st_size>5_000_000: raise ValueError('FILE_SIZE')
            found[str(p.relative_to(app))]=sha(p.read_bytes())
        elif not p.is_dir(): raise ValueError('SPECIAL_FILE')
    if found!=FILES: raise ValueError('R4_BUNDLE_MISMATCH')
    return app

def candidates(raw):
    if raw.get('info',{}).get('outcome')!='success': raise ValueError('DEVICE_LIST_OUTCOME')
    rows=raw['result']['devices']
    if not isinstance(rows,list): raise ValueError('DEVICE_SCHEMA')
    result=[]
    for r in rows:
        h=r.get('hardwareProperties',{});c=r.get('connectionProperties',{});d=r.get('deviceProperties',{})
        model=h.get('productType',''); udid=h.get('udid',''); ident=r.get('identifier','')
        if not isinstance(model,str) or not re.fullmatch(r'iPhone\d+,\d+',model): continue
        if h.get('reality') not in (None,'physical') or h.get('platform') not in ('iOS','iPhoneOS'): continue
        if c.get('transportType')!='wired' or c.get('pairingState')!='paired': continue
        if not isinstance(udid,str) or not re.fullmatch(r'[A-Fa-f0-9-]{24,64}',udid): continue
        if not isinstance(ident,str) or not re.fullmatch(r'[A-Fa-f0-9-]{36}',ident): continue
        result.append(dict(identifier=ident,udid=udid,model=model,ios=d.get('osVersionNumber'),developer_mode=d.get('developerModeStatus')))
    if len({r['udid'] for r in result})!=len(result): raise ValueError('DUPLICATE_DEVICE')
    return result

def profile_match(p, device, identities, now):
    e=p.get('Entitlements',{}); teams=p.get('TeamIdentifier',[]); prefixes=p.get('ApplicationIdentifierPrefix',[])
    expiry=p.get('ExpirationDate')
    if not isinstance(expiry,datetime): return []
    if expiry.tzinfo is None: expiry=expiry.replace(tzinfo=timezone.utc)
    if expiry<=now or 'iOS' not in p.get('Platform',[]) or device['udid'] not in p.get('ProvisionedDevices',[]): return []
    if e.get('get-task-allow') is not True or len(teams)!=1 or len(prefixes)!=1: return []
    team=teams[0];prefix=prefixes[0]
    if not re.fullmatch(r'[A-Z0-9]{10}',team) or not re.fullmatch(r'[A-Z0-9]{10}',prefix): return []
    if e.get('com.apple.developer.team-identifier')!=team: return []
    appid=prefix+'.'+BUNDLE; allowed=e.get('application-identifier','')
    if allowed!=appid and not (allowed.endswith('.*') and '*' not in allowed[:-1] and appid.startswith(allowed[:-1])): return []
    ent={'application-identifier':appid,'com.apple.developer.team-identifier':team,'get-task-allow':True}
    certs={hashlib.sha1(x).hexdigest().upper() for x in p.get('DeveloperCertificates',[]) if isinstance(x,bytes)}
    return [(v,ent) for v in sorted(certs & identities)]

def compare_exports(a,b,verify,model):
    import base64
    for raw in (a,b): verify(raw)
    def payload(raw): return json.loads(base64.b64decode(json.loads(raw)['payload_base64'],validate=True))
    x,y=payload(a),payload(b)
    if x['hardware_model']!=model or y['hardware_model']!=model: raise ValueError('MODEL_MISMATCH')
    if x['instance_id']!=y['instance_id'] or x['snapshot_id']==y['snapshot_id']: raise ValueError('INSTANCE_OR_REPLAY')
    def time(z): return datetime.fromisoformat(z['captured_at'].replace('Z','+00:00'))
    if time(y)<=time(x): raise ValueError('SNAPSHOT_ORDER')
    return dict(status='PASS_REPORTED_INSTANCE_CONTINUITY',hardware_model=model,first_sha256=sha(a),second_sha256=sha(b),physical_identity_binding='NOT_VERIFIED',physical_admission='HARD_DENIED',independent_metrology='NOT_VERIFIED')
