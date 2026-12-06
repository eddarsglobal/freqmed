#!/usr/bin/env python3
"""Preserve real pre-upgrade export; compare real post-upgrade exports. No device writes."""
import base64,hashlib,json,pathlib,plistlib,subprocess,sys,uuid
from datetime import datetime,timezone

ROOT=pathlib.Path(__file__).resolve().parent
SIGNED="1d94edced3f9b5c0bc259c11ad2900414b29c8f6b0966fc2dea3269e43061494"
UNSIGNED="49dcede6bfdbf0371bbdfbbb87f98ef127474f33dee6d420052957888704b2fa"
MODEL="iPhone14,3"
BUNDLE="com.eddarsglobal.freqmed.companion"
def require(ok,reason):
    if not ok: raise ValueError(reason)
def sha(data):return hashlib.sha256(data).hexdigest()
def read(path):
    require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=2_000_000,"EVIDENCE_FILE")
    return path.read_bytes()
def timestamp(p):
    t=datetime.fromisoformat(p["captured_at"].replace("Z","+00:00"))
    require(t.tzinfo is not None,"TIMESTAMP_ZONE")
    return t
def payload(raw,after):
    e=json.loads(raw)
    require(e.get("schema")=="freqmed.ios.companion.envelope.v1","ENVELOPE")
    b=base64.b64decode(e["payload_base64"],validate=True)
    require(sha(b)==e["sha256"],"EXPORT_DIGEST")
    p=json.loads(b)
    require(p.get("schema")=="freqmed.ios.companion.payload.v1" and p.get("hardware_model")==MODEL,"PAYLOAD_MODEL")
    require(p.get("physical_admission")=="HARD_DENIED" and p.get("physical_identity_binding")=="NOT_VERIFIED","PHYSICAL_POLICY")
    for k in ("instance_id","snapshot_id"):
        require(str(uuid.UUID(p[k]))==p[k],"UUID")
    timestamp(p)
    m=p["metadata"]
    require(m.get("schema")=="freqmed.ios.passive-metadata.v1" and m.get("physical_admission")=="HARD_DENIED","METADATA")
    require(all(m.get(k) is False for k in ("activation_requested","microphone_access_requested","effective_rate_verified")),"PASSIVE_POLICY")
    require(type(m.get("samples_acquired")) is int and m["samples_acquired"]==0,"SAMPLES")
    if after:
        v=ROOT.parent/"PREMIUM-DESIGN-01-R6.4"/"verify_export.py"
        source=v.read_bytes()
        require(hashlib.sha1(("blob %d"%len(source)).encode()+b"\0"+source).hexdigest()=="887eb23d4f9c5c23337eac9cbab15f0b05a1665b","VERIFIER_PIN")
        a=p["runtime_admission"]
        require(a.get("schema")=="freqmed.runtime.admission.v1" and type(a.get("observed_mask")) is int and a["observed_mask"]==15,"MASK")
        require(all(a.get(k) is True for k in ("missing_profile_refused","null_receipt_counters_zero","acoustic_policy_denied","em_contract_missing")),"NEGATIVE_ADMISSION")
        require(all(a.get(k) is False for k in ("positive_session_executed","physical_measurement")),"RUNTIME_POLICY")
    else:require("runtime_admission" not in p,"BASELINE_NOT_LEGACY_FORMAT")
    return p
def verify_signed(folder):
    receipt=json.loads(read(folder/"SIGNED.json"))
    require(receipt.get("schema")=="freqmed.r65.r2.signed.v1" and receipt.get("signed_binary_sha256")==SIGNED and receipt.get("source_binary_sha256")==UNSIGNED and receipt.get("physical_admission")=="HARD_DENIED","SIGNED_RECEIPT")
    app=folder/"FREQMEDCompanion.app"
    require(app.is_dir() and not app.is_symlink(),"APP")
    files={}
    for p in app.rglob("*"):
        require(not p.is_symlink(),"APP_SYMLINK")
        if p.is_file():files[str(p.relative_to(app))]=sha(read(p))
        else:require(p.is_dir(),"APP_SPECIAL_FILE")
    require(files==receipt["files"] and files["FREQMEDCompanion"]==SIGNED,"SIGNED_HASHES")
    info=plistlib.loads(read(app/"Info.plist"))
    require(info.get("CFBundleIdentifier")==BUNDLE and info.get("CFBundleShortVersionString")=="0.5.3","SIGNED_VERSION")
    subprocess.run(["/usr/bin/codesign","--verify","--strict",str(app)],check=True,timeout=60,capture_output=True)
    return sha(read(folder/"SIGNED.json"))
def baseline(folder,export,out):
    require(sys.platform=="darwin","MAC_REQUIRED")
    signed_receipt=verify_signed(folder)
    raw=read(export);p=payload(raw,False)
    require(timestamp(p)<=datetime.now(timezone.utc),"FUTURE_BASELINE")
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    (out/"BEFORE.json").write_bytes(raw)
    record={"schema":"freqmed.r65.r3.baseline.v1","before_sha256":sha(raw),"signed_receipt_sha256":signed_receipt,"signed_binary_sha256":SIGNED,"hardware_model":MODEL,"physical_admission":"HARD_DENIED","installation":"NONE","runtime_version_attested":False,"preferences_backup":"NOT_INCLUDED_IN_EXPORT"}
    (out/"BASELINE.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")
    print("R65_R3_SIGNED_ARTIFACT=PASS")
    print("R65_R3_BEFORE_EXPORT=PASS")
    print("R65_R3_INSTALLATION=NONE")
    print("R65_R3_BASELINE_DIRECTORY="+str(out))
def compare(baseline_dir,after1,after2,out):
    record=json.loads(read(baseline_dir/"BASELINE.json"))
    require(record.get("schema")=="freqmed.r65.r3.baseline.v1" and record.get("signed_binary_sha256")==SIGNED,"BASELINE_RECORD")
    raws=[read(baseline_dir/"BEFORE.json"),read(after1),read(after2)]
    require(sha(raws[0])==record["before_sha256"],"BASELINE_CHANGED")
    p=[payload(raws[0],False),payload(raws[1],True),payload(raws[2],True)]
    require(len({x["instance_id"] for x in p})==1,"INSTANCE_CHANGED")
    require(len({x["snapshot_id"] for x in p})==3,"REPLAY")
    require(timestamp(p[0])<timestamp(p[1])<timestamp(p[2]),"SNAPSHOT_ORDER")
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    for name,raw in zip(("BEFORE.json","AFTER1.json","AFTER2.json"),raws):(out/name).write_bytes(raw)
    report={"schema":"freqmed.r65.r3.continuity.v1","export_sha256":[sha(r) for r in raws],"reported_instance_continuity":"PASS","reported_negative_admission":"4/4_PASS_BOTH_EXPORTS","preferences_continuity":"NOT_TESTED","device_attestation":"NOT_VERIFIED","installed_binary_attested":False,"positive_session_execution":"NOT_TESTED","physical_admission":"HARD_DENIED"}
    (out/"CONTINUITY.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print("R65_R3_REPORTED_INSTANCE_CONTINUITY=PASS")
    print("R65_R3_REPORTED_NEGATIVE_ADMISSION=4/4_PASS_BOTH_EXPORTS")
    print("R65_R3_PREFERENCES_CONTINUITY=NOT_TESTED")
    print("R65_R3_DEVICE_ATTESTATION=NOT_VERIFIED")
    print("R65_R3_EVIDENCE_DIRECTORY="+str(out))
if __name__=="__main__":
    try:
        args=[pathlib.Path(x).expanduser().resolve() for x in sys.argv[2:]]
        if len(args)==3 and sys.argv[1]=="baseline":baseline(*args)
        elif len(args)==4 and sys.argv[1]=="compare":compare(*args)
        else:raise ValueError("USAGE_BASELINE_OR_COMPARE")
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("R65_R3_BLOCK="+str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<80 else "R65_R3_BLOCK="+type(e).__name__)
        sys.exit(75)
