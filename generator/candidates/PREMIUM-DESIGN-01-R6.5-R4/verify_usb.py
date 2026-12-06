#!/usr/bin/env python3
"""Read the actual application-owned runtime receipt via paired USB; no device writes."""
import hashlib,json,pathlib,subprocess,sys,shutil,tempfile
from datetime import datetime,timezone
from urllib.parse import urlparse,unquote
ROOT=pathlib.Path(__file__).resolve().parent
def require(ok,reason):
    if not ok:raise ValueError(reason)
def load(name,pin):
    p=ROOT.parent/"PREMIUM-DESIGN-01-R6.5-R3"/name
    raw=p.read_bytes()
    require(hashlib.sha1(("blob %d"%len(raw)).encode()+b"\0"+raw).hexdigest()==pin,"SOURCE_PIN")
    n={"__name__":"pinned_"+p.stem,"__file__":str(p)}
    exec(compile(raw,str(p),"exec"),n)
    return n
def path(v):
    return "/"+unquote(urlparse(v).path).lstrip("/") if isinstance(v,str) else ""
def main(prior,out):
    require(sys.platform=="darwin","MAC_REQUIRED")
    require(shutil.disk_usage(out.parent).free>=200_000_000_000,"DISK_RESERVE")
    usb=load("usb_continuity.py","df533cf5a6c2ca3f59c7afd6fc7b886581ed587e")
    con=load("continuity.py","7d13298ecb12cc659e6334cc7386ab5bf3c69d45")
    n=usb["n"];dc=n["device_command"];sha=n["sha"];bundle=n["BUNDLE"]
    old=json.loads(con["read"](prior))
    require(old.get("schema")==usb["SCHEMA"] and old.get("phase")=="after" and old.get("installed_version_os_reported")=="0.5.3" and old.get("physical_admission")=="HARD_DENIED","PRIOR")
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    a=n["load_historical"]()
    def observe():
        ds=a["candidates"](dc(out,"list","devices"))
        require(len(ds)==1,"EXACTLY_ONE_WIRED_IPHONE")
        d=ds[0]
        require(d["model"]==usb["MODEL"] and d["developer_mode"]=="enabled" and sha(d["udid"].encode())==old["device_sha256"],"DEVICE_CHANGED")
        rows=[r for r in dc(out,"device","info","apps","--device",d["identifier"])["result"]["apps"] if r.get("bundleIdentifier")==bundle]
        require(len(rows)==1 and rows[0].get("version")=="0.5.4","R65_R4_NOT_INSTALLED")
        app=path(rows[0].get("url")).rstrip("/")
        require(app.endswith("/FREQMEDCompanion.app"),"APP_PATH")
        procs=dc(out,"device","info","processes","--device",d["identifier"])["result"]["runningProcesses"]
        found=[r for r in procs if path(r.get("executable"))==app+"/FREQMEDCompanion" and type(r.get("processIdentifier")) is int and r["processIdentifier"]>0]
        require(len(found)==1,"NATIVE_PROCESS_NOT_OBSERVED")
        return d,app,found[0]["processIdentifier"]
    d,app,pid=observe()
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        target=pathlib.Path(tmp)/"runtime.json"
        dc(out,"device","copy","from","--device",d["identifier"],"--domain-type","appDataContainer","--domain-identifier",bundle,"--source","Library/Application Support/FREQMED/runtime-admission.json","--destination",str(target))
        raw=con["read"](target)
    p=con["payload"](raw,True)
    e=p["runtime_evidence"]
    require(e.get("schema")=="freqmed.runtime.usb-evidence.v1" and e.get("app_version")=="0.5.4" and type(e.get("process_id")) is int and e["process_id"]==pid,"RUNTIME_IDENTITY")
    require(sha(p["instance_id"].encode())==old["instance_sha256"],"INSTANCE_CHANGED")
    age=(datetime.now(timezone.utc)-con["timestamp"](p)).total_seconds()
    require(0<=age<=300,"RECEIPT_NOT_FRESH")
    d2,app2,pid2=observe()
    require(d2["udid"]==d["udid"] and app2==app and pid2==pid,"PROCESS_CHANGED")
    (out/"RUNTIME_ADMISSION.json").write_bytes(raw)
    result={"schema":"freqmed.r65.r4.native.v1","version_os_reported":"0.5.4","receipt_sha256":sha(raw),"reported_negative_admission":"4/4_PASS","observed_mask":15,"native_process_observed":True,"instance_continuity":"PASS","preferences_continuity":"NOT_TESTED_THIS_INCREMENT","installed_binary_attested":False,"physical_measurement":False,"physical_admission":"HARD_DENIED","production":"NOT_AUTHORIZED"}
    (out/"QUALIFICATION.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("R65_R4_NATIVE_NEGATIVE_ADMISSION=4/4_PASS")
    print("R65_R4_OBSERVED_MASK=15")
    print("R65_R4_INSTANCE_CONTINUITY=PASS")
    print("R65_R4_DEVICE_ATTESTATION=NOT_VERIFIED")
    print("R65_R4_EVIDENCE_DIRECTORY="+str(out))
if __name__=="__main__":
    try:
        require(len(sys.argv)==3,"USAGE_PRIOR_NEW_OUTPUT")
        main(*(pathlib.Path(x).expanduser().resolve() for x in sys.argv[1:]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("R65_R4_BLOCK="+(str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<80 else type(e).__name__))
        sys.exit(75)
