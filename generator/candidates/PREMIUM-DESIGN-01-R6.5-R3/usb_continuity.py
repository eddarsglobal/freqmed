#!/usr/bin/env python3
"""Read only the FREQMED development application's preferences over USB."""
import hashlib,json,pathlib,plistlib,shutil,subprocess,sys,tempfile,uuid
from datetime import datetime,timezone

ROOT=pathlib.Path(__file__).resolve().parent
P=ROOT.parent/"PREMIUM-DESIGN-01-R6.5"/"preflight.py"
raw=P.read_bytes()
if hashlib.sha1(("blob %d"%len(raw)).encode()+b"\0"+raw).hexdigest()!="7142270bf7b2bedcd30bc846c3b7cc96d7f4db71":
    raise SystemExit("PREFLIGHT_PIN_MISMATCH")
n={"__name__":"r65_preflight","__file__":str(P)}
exec(compile(raw,str(P),"exec"),n)
require=n["require"];sha=n["sha"];device_command=n["device_command"]
BUNDLE=n["BUNDLE"];MODEL="iPhone14,3"
KEYS=("freqmed.companion.instance.v1","freqmed.language.v1","freqmed.appearance.v1")
SCHEMA="freqmed.r65.r3.usb-continuity.v1"

def capture(phase,out,prior=None):
    require(sys.platform=="darwin","MAC_REQUIRED")
    require(shutil.disk_usage(out.parent).free>=200_000_000_000,"DISK_RESERVE")
    expected={"before":"0.5.0","after":"0.5.3"}[phase]
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    a=n["load_historical"]()
    def observe():
        ds=a["candidates"](device_command(out,"list","devices"))
        require(len(ds)==1,"EXACTLY_ONE_WIRED_IPHONE")
        d=ds[0]
        require(d["model"]==MODEL and d["developer_mode"]=="enabled","DEVICE_MISMATCH")
        apps=device_command(out,"device","info","apps","--device",d["identifier"])["result"]["apps"]
        matches=[x for x in apps if x.get("bundleIdentifier")==BUNDLE]
        require(len(matches)==1 and matches[0].get("version")==expected,"INSTALLED_VERSION_MISMATCH")
        return d
    d=observe()
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        target=pathlib.Path(tmp)/"preferences.plist"
        device_command(out,"device","copy","from","--device",d["identifier"],
          "--domain-type","appDataContainer","--domain-identifier",BUNDLE,
          "--source","Library/Preferences/"+BUNDLE+".plist","--destination",str(target))
        require(target.is_file() and not target.is_symlink() and 0<target.stat().st_size<=2_000_000,"PREFERENCES_FILE_NOT_RECEIVED")
        raw=target.read_bytes()
        p=plistlib.loads(raw)
    require(observe()["udid"]==d["udid"],"DEVICE_CHANGED_DURING_READ")
    instance=p.get(KEYS[0])
    require(isinstance(instance,str),"PERSISTENT_INSTANCE_MISSING")
    instance=str(uuid.UUID(instance))
    language=p.get(KEYS[1],"en")
    appearance=p.get(KEYS[2],"system")
    require(language in ("en","fr","de","ar","pt","es","hr","it","zh-Hans","ko"),"LANGUAGE_VALUE")
    require(appearance in ("system","light","dark"),"APPEARANCE_VALUE")
    report={"schema":SCHEMA,"phase":phase,"installed_version_os_reported":expected,
       "device_sha256":sha(d["udid"].encode()),"hardware_model":MODEL,
       "instance_sha256":sha(instance.encode()),"language":language,"appearance":appearance,
       "language_explicit":KEYS[1] in p,"appearance_explicit":KEYS[2] in p,
       "source_plist_sha256":sha(raw),"captured_at":datetime.now(timezone.utc).isoformat(),
       "installed_binary_attested":False,"runtime_negative_admission":"NOT_TESTED",
       "installation":"NONE","physical_admission":"HARD_DENIED"}
    (out/"USB_STATE.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print("R65_R3_USB_PREFERENCES=PASS")
    print("R65_R3_INSTALLED_VERSION="+expected)
    print("R65_R3_LANGUAGE="+language)
    print("R65_R3_APPEARANCE="+appearance)
    print("R65_R3_EVIDENCE_DIRECTORY="+str(out))
    if phase=="after":
        require(prior is not None and prior.is_file() and prior.stat().st_size<=100000,"BASELINE_REQUIRED")
        old=json.loads(prior.read_bytes())
        require(old.get("schema")==SCHEMA and old.get("phase")=="before" and old.get("installed_version_os_reported")=="0.5.0","BASELINE_SCHEMA")
        require(datetime.fromisoformat(old["captured_at"])<datetime.fromisoformat(report["captured_at"]),"BASELINE_ORDER")
        require(all(old.get(k)==report[k] for k in ("device_sha256","hardware_model","instance_sha256","language","appearance")),"STATE_CONTINUITY_MISMATCH")
        print("R65_R3_USB_INSTANCE_AND_PREFERENCES_CONTINUITY=PASS")
    print("R65_R3_RUNTIME_NEGATIVE_ADMISSION=NOT_TESTED")
    print("R65_R3_INSTALLATION=NONE")

if __name__=="__main__":
    try:
        require(len(sys.argv) in (3,4),"USAGE_BEFORE_OR_AFTER")
        phase=sys.argv[1]
        require((phase=="before" and len(sys.argv)==3) or (phase=="after" and len(sys.argv)==4),"USAGE_BEFORE_OR_AFTER")
        capture(phase,pathlib.Path(sys.argv[2]).expanduser().resolve(),pathlib.Path(sys.argv[3]).expanduser().resolve() if phase=="after" else None)
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("R65_R3_USB_BLOCK="+(str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<80 else type(e).__name__))
        sys.exit(75)
