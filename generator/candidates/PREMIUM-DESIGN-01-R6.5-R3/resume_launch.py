#!/usr/bin/env python3
"""Resume only the admitted native launch; never install, sign or terminate."""
import hashlib,json,pathlib,subprocess,sys,time
from urllib.parse import urlparse,unquote
from datetime import datetime,timezone
ROOT=pathlib.Path(__file__).resolve().parent
def require(ok,reason):
    if not ok:raise ValueError(reason)
def load(name,pin):
    p=ROOT/name; raw=p.read_bytes()
    require(hashlib.sha1(("blob %d"%len(raw)).encode()+b"\0"+raw).hexdigest()==pin,"SOURCE_PIN")
    n={"__name__":"pinned_"+p.stem,"__file__":str(p)}
    exec(compile(raw,str(p),"exec"),n)
    return n
def read(p):
    require(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=100000,"RECEIPT_FILE")
    return json.loads(p.read_bytes())
def main(prior,out):
    require(sys.platform=="darwin","MAC_REQUIRED")
    usb=load("usb_continuity.py","df533cf5a6c2ca3f59c7afd6fc7b886581ed587e")
    n=usb["n"];dc=n["device_command"];sha=n["sha"];bundle=n["BUNDLE"]
    journal=prior/"JOURNAL.jsonl"
    require(journal.is_file() and journal.stat().st_size<=100000,"JOURNAL")
    stages=[json.loads(l)["stage"] for l in journal.read_text().splitlines()]
    require(stages==["INSTALL_INTENT","INSTALL_OS_SUCCESS","INSTALLED_VERSION_0.5.3","INSTANCE_AND_PREFERENCES_CONTINUITY_PASS","LAUNCH_INTENT"],"PRIOR_STAGES")
    before=read(prior/"BEFORE"/"USB_STATE.json");after=read(prior/"AFTER"/"USB_STATE.json")
    require(before.get("schema")==after.get("schema")==usb["SCHEMA"] and before.get("phase")=="before" and after.get("phase")=="after" and before.get("installed_version_os_reported")=="0.5.0" and after.get("installed_version_os_reported")=="0.5.3","PRIOR_STATE")
    keys=("device_sha256","hardware_model","instance_sha256","language","appearance","language_explicit","appearance_explicit")
    require(all(before.get(k)==after.get(k) for k in keys),"PRIOR_CONTINUITY")
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    a=n["load_historical"]()
    def observe():
        ds=a["candidates"](dc(out,"list","devices"))
        require(len(ds)==1,"EXACTLY_ONE_WIRED_IPHONE")
        d=ds[0]
        require(d["model"]==usb["MODEL"] and d["developer_mode"]=="enabled" and sha(d["udid"].encode())==after["device_sha256"],"DEVICE_CHANGED")
        rows=[r for r in dc(out,"device","info","apps","--device",d["identifier"])["result"]["apps"] if r.get("bundleIdentifier")==bundle]
        require(len(rows)==1 and rows[0].get("version")=="0.5.3","INSTALLED_VERSION_MISMATCH")
        return d,rows[0]
    def path(v):
        if not isinstance(v,str):return ""
        return "/"+unquote(urlparse(v).path).lstrip("/")
    d,row=observe()
    app_path=path(row.get("url")).rstrip("/")
    require(app_path.endswith("/FREQMEDCompanion.app"),"INSTALLED_APP_URL_NOT_VERIFIED")
    expected=app_path+"/FREQMEDCompanion"
    def processes():
        rows=dc(out,"device","info","processes","--device",d["identifier"])["result"]["runningProcesses"]
        require(isinstance(rows,list),"PROCESS_SCHEMA")
        return [r for r in rows if path(r.get("executable"))==expected and type(r.get("processIdentifier")) is int and r["processIdentifier"]>0]
    initial=processes()
    require(len(initial)<=1,"AMBIGUOUS_PROCESS")
    launch_exit=None
    if not initial:
        (out/"LAUNCH_INTENT.json").write_text(json.dumps({"at":datetime.now(timezone.utc).isoformat(),"version":"0.5.3","device_sha256":after["device_sha256"]})+"\n")
        cmd=["/usr/bin/xcrun","devicectl","device","process","launch","--device",d["identifier"],bundle,"--json-output",str(out/"LAUNCH.json")]
        with (out/"LAUNCH.stdout.log").open("xb") as stdout,(out/"LAUNCH.stderr.log").open("xb") as stderr:
            try:launch_exit=subprocess.run(cmd,stdout=stdout,stderr=stderr,timeout=120).returncode
            except subprocess.TimeoutExpired:launch_exit=124
        print("COREDEVICE_LAUNCH_EXIT="+str(launch_exit),flush=True)
        for name in ("LAUNCH.stderr.log","LAUNCH.stdout.log"):
            value=(out/name).read_bytes()[-6000:].decode(errors="replace").replace(d["identifier"],"<device>").replace(d["udid"],"<device>")
            if value.strip():print(name+": "+value,flush=True)
    else:print("FREQMED_ALREADY_RUNNING=YES",flush=True)
    time.sleep(2)
    found=processes()
    require(len(found)==1,"PROCESS_NOT_OBSERVED_NO_RETRY")
    pid=found[0]["processIdentifier"]
    time.sleep(2)
    d2,row2=observe()
    require(d2["udid"]==d["udid"] and path(row2.get("url")).rstrip("/")==app_path,"TARGET_CHANGED")
    require(any(r["processIdentifier"]==pid for r in processes()),"PROCESS_NOT_STABLE")
    report={"schema":"freqmed.r65.r3.fix3.launch.v1","installed_version_os_reported":"0.5.3","prior_state_continuity":"PASS_REUSED","native_process_observed":True,"pid":pid,"launch_exit":launch_exit,"installed_binary_attested":False,"runtime_negative_admission":"NOT_TESTED","installation":"NONE","physical_admission":"HARD_DENIED"}
    (out/"RUNTIME.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print("R65_R3_FIX3_NATIVE_PROCESS=PASS")
    print("R65_R3_FIX3_PERSISTENT_STATE=PASS_REUSED")
    print("R65_R3_FIX3_RUNTIME_NEGATIVE_ADMISSION=NOT_TESTED")
if __name__=="__main__":
    try:
        require(len(sys.argv)==3,"USAGE_PRIOR_NEW_OUTPUT")
        main(*(pathlib.Path(x).expanduser().resolve() for x in sys.argv[1:]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("R65_R3_FIX3_BLOCK="+(str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<80 else type(e).__name__))
        sys.exit(75)
