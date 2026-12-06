#!/usr/bin/env python3
"""Owner-admitted one-shot USB replacement; never uninstall or retry."""
import hashlib,json,pathlib,plistlib,shutil,subprocess,sys,time
from datetime import datetime,timezone
ROOT=pathlib.Path(__file__).resolve().parent
def load(name,pin):
    p=ROOT/name; raw=p.read_bytes()
    if hashlib.sha1(("blob %d"%len(raw)).encode()+b"\0"+raw).hexdigest()!=pin:raise ValueError("SOURCE_PIN")
    n={"__name__":"pinned_"+p.stem,"__file__":str(p)}
    exec(compile(raw,str(p),"exec"),n)
    return n
def require(ok,reason):
    if not ok:raise ValueError(reason)
def read(p):
    require(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=100000,"RECEIPT_FILE")
    return json.loads(p.read_bytes())
def main(signed,prior,out):
    require(sys.platform=="darwin","MAC_REQUIRED")
    require(shutil.disk_usage(out.parent).free>=200_000_000_000,"DISK_RESERVE")
    usb=load("usb_continuity.py","df533cf5a6c2ca3f59c7afd6fc7b886581ed587e")
    con=load("continuity.py","7d13298ecb12cc659e6334cc7386ab5bf3c69d45")
    n=usb["n"];dc=n["device_command"];sha=n["sha"];bundle=n["BUNDLE"]
    old=read(prior)
    require(old.get("schema")==usb["SCHEMA"] and old.get("phase")=="before" and old.get("installed_version_os_reported")=="0.5.0" and old.get("physical_admission")=="HARD_DENIED","BASELINE")
    signed_receipt=con["verify_signed"](signed)
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    journal=out/"JOURNAL.jsonl"
    def event(stage,**kw):
        with journal.open("a") as f:
            f.write(json.dumps(dict(stage=stage,at=datetime.now(timezone.utc).isoformat(),**kw),sort_keys=True)+"\n")
            f.flush()
            import os
            os.fsync(f.fileno())
        print("R65_R3_FIX2_STAGE="+stage,flush=True)
    a=n["load_historical"]()
    def observe(version):
        ds=a["candidates"](dc(out,"list","devices"))
        require(len(ds)==1,"EXACTLY_ONE_WIRED_IPHONE")
        d=ds[0]
        require(d["model"]==usb["MODEL"] and d["developer_mode"]=="enabled" and sha(d["udid"].encode())==old["device_sha256"],"DEVICE_CHANGED")
        rows=[x for x in dc(out,"device","info","apps","--device",d["identifier"])["result"]["apps"] if x.get("bundleIdentifier")==bundle]
        require(len(rows)==1 and rows[0].get("version")==version,"INSTALLED_VERSION_MISMATCH")
        return d,rows[0]
    d,row=observe("0.5.0")
    app=signed/"FREQMEDCompanion.app"
    profile=plistlib.loads(n["invoke"](["/usr/bin/security","cms","-D","-i",str(app/"embedded.mobileprovision")],20))
    ent=plistlib.loads(n["invoke"](["/usr/bin/codesign","-d","--entitlements",":-",str(app)],30))
    expiry=profile["ExpirationDate"]
    if expiry.tzinfo is None:expiry=expiry.replace(tzinfo=timezone.utc)
    require(expiry>datetime.now(timezone.utc) and d["udid"] in profile.get("ProvisionedDevices",[]),"PROFILE_EXPIRED_OR_DEVICE_MISSING")
    require(ent.get("get-task-allow") is True,"DEVELOPMENT_ENTITLEMENT")
    for field,key in (("applicationIdentifier","application-identifier"),("teamIdentifier","com.apple.developer.team-identifier")):
        if row.get(field) is not None:require(row[field]==ent[key],"OS_IDENTITY_CONFLICT")
    usb["capture"]("before",out/"BEFORE")
    fresh=read(out/"BEFORE"/"USB_STATE.json")
    keys=("device_sha256","hardware_model","instance_sha256","language","appearance","language_explicit","appearance_explicit")
    require(all(old.get(k)==fresh.get(k) for k in keys),"BASELINE_STATE_CHANGED")
    require(con["verify_signed"](signed)==signed_receipt,"SIGNED_ARTIFACT_CHANGED")
    d,_=observe("0.5.0")
    event("INSTALL_INTENT",signed_binary_sha256=con["SIGNED"],device_sha256=old["device_sha256"],baseline_sha256=sha(prior.read_bytes()))
    try:
        dc(out,"device","install","app","--device",d["identifier"],str(app))
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
        event("INSTALL_OUTCOME_UNCERTAIN_NO_RETRY")
        try:
            observe("0.5.3");event("OS_REPORTS_TARGET_VERSION_AFTER_UNCERTAIN_INSTALL")
        except Exception:event("TARGET_VERSION_NOT_CONFIRMED")
        raise ValueError("INSTALL_RECONCILIATION_REQUIRED")
    event("INSTALL_OS_SUCCESS")
    d,_=observe("0.5.3")
    event("INSTALLED_VERSION_0.5.3")
    usb["capture"]("after",out/"AFTER",out/"BEFORE"/"USB_STATE.json")
    after=read(out/"AFTER"/"USB_STATE.json")
    require(all(fresh.get(k)==after.get(k) for k in keys),"PERSISTENT_STATE_CHANGED")
    event("INSTANCE_AND_PREFERENCES_CONTINUITY_PASS")
    d,_=observe("0.5.3")
    event("LAUNCH_INTENT")
    launch=dc(out,"device","process","launch","--device",d["identifier"],bundle)
    event("LAUNCH_OS_SUCCESS")
    proc=launch.get("result",{}).get("process",{})
    pid=proc.get("processIdentifier");exe=proc.get("executable")
    require(type(pid) is int and pid>0 and isinstance(exe,str) and exe.endswith("/FREQMEDCompanion.app/FREQMEDCompanion"),"LAUNCH_PROCESS_IDENTITY_NOT_VERIFIED")
    time.sleep(2)
    d,_=observe("0.5.3")
    processes=dc(out,"device","info","processes","--device",d["identifier"])["result"]["runningProcesses"]
    require(any(p.get("processIdentifier")==pid and p.get("executable")==exe for p in processes),"PROCESS_NOT_OBSERVED")
    event("NATIVE_PROCESS_OBSERVED",pid=pid)
    report={"schema":"freqmed.r65.r3.fix2.upgrade.v1","installed_version_os_reported":"0.5.3","signed_source_binary_sha256":con["SIGNED"],"installed_binary_attested":False,"instance_and_preferences_continuity":"PASS","native_process_observed":True,"runtime_negative_admission":"NOT_TESTED","physical_admission":"HARD_DENIED","production":"NOT_AUTHORIZED"}
    (out/"UPGRADE.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print("R65_R3_FIX2_UPGRADE=PASS")
    print("R65_R3_FIX2_PERSISTENT_STATE=PASS")
    print("R65_R3_FIX2_NATIVE_PROCESS=PASS")
    print("R65_R3_FIX2_RUNTIME_NEGATIVE_ADMISSION=NOT_TESTED")
    print("R65_R3_FIX2_EVIDENCE_DIRECTORY="+str(out))
if __name__=="__main__":
    try:
        require(len(sys.argv)==4,"USAGE_SIGNED_PRIOR_NEW_FIXED_OUTPUT")
        main(*(pathlib.Path(x).expanduser().resolve() for x in sys.argv[1:]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("R65_R3_FIX2_BLOCK="+(str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<80 else type(e).__name__))
        sys.exit(75)
