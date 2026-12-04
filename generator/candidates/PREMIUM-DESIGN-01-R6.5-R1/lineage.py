#!/usr/bin/env python3
"""Read-only signing lineage discovery. No signing or device mutation."""
import hashlib
import json
import pathlib
import plistlib
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

ROOT=pathlib.Path(__file__).resolve().parent
P=ROOT.parent/"PREMIUM-DESIGN-01-R6.5"/"preflight.py"
raw=P.read_bytes()
if hashlib.sha1(("blob %d"%len(raw)).encode()+b"\0"+raw).hexdigest()!="7142270bf7b2bedcd30bc846c3b7cc96d7f4db71":
    raise SystemExit("R65_PREFLIGHT_IDENTITY_MISMATCH")
n={"__name__":"r65_preflight","__file__":str(P)}
exec(compile(raw,str(P),"exec"),n)
invoke=n["invoke"];require=n["require"];sha=n["sha"];bundle=n["BUNDLE"]
def digest(s):return sha(s.encode())
def main():
    require(sys.platform=="darwin" and len(sys.argv)==4,"USAGE_MAC_BUILD_PRIOR_PREFLIGHT_NEW_WORK")
    build,prior,work=[pathlib.Path(x).resolve() for x in sys.argv[1:]]
    receipt=json.loads(prior.read_bytes())
    require(receipt.get("schema")=="freqmed.r65.preflight.v1" and receipt.get("installed_app_present") is True,"PRIOR_PREFLIGHT")
    require(receipt.get("build_binary_sha256")=="49dcede6bfdbf0371bbdfbbb87f98ef127474f33dee6d420052957888704b2fa","PRIOR_BINARY")
    require(n["verify_build"](build)["FREQMEDCompanion"]==receipt["build_binary_sha256"],"BUILD_CHANGED")
    work.mkdir(mode=0o700,parents=False,exist_ok=False)
    a=n["load_historical"]()
    devices=a["candidates"](n["device_command"](work,"list","devices"))
    require(len(devices)==1,"EXACTLY_ONE_IPHONE_REQUIRED")
    d=devices[0]
    require(d["model"]==receipt["device_model"] and d["developer_mode"]=="enabled","DEVICE_CHANGED")
    apps=n["device_command"](work,"device","info","apps","--device",d["identifier"])["result"]["apps"]
    rows=[x for x in apps if x.get("bundleIdentifier")==bundle]
    require(len(rows)==1,"INSTALLED_APP_NOT_CONFIRMED")
    row=rows[0]
    ids=set(re.findall(r'(?m)^\s*\d+\)\s+([A-F0-9]{40})\s+"(?:Apple Development|iPhone Developer):',invoke(["/usr/bin/security","find-identity","-v","-p","codesigning"]).decode()))
    pairs={}
    for root in [pathlib.Path.home()/"Library/MobileDevice/Provisioning Profiles",pathlib.Path.home()/"Library/Developer/Xcode/UserData/Provisioning Profiles"]:
        for p in sorted(root.glob("*.mobileprovision")):
            try:
                require(p.stat().st_size<=5_000_000,"PROFILE_SIZE")
                data=p.read_bytes()
                with tempfile.TemporaryDirectory(dir=work) as t:
                    f=pathlib.Path(t)/"profile";f.write_bytes(data)
                    profile=plistlib.loads(invoke(["/usr/bin/security","cms","-D","-i",str(f)],20))
                for cert,ent in a["profile_match"](profile,d,ids,datetime.now(timezone.utc)):
                    pairs[(sha(data),cert)]=ent
            except (ValueError,OSError,KeyError,TypeError,AttributeError,subprocess.SubprocessError):continue
    require(len(pairs)==1,"COMPATIBLE_PAIR_CHANGED")
    ent=next(iter(pairs.values()))
    expected=ent["application-identifier"];team=ent["com.apple.developer.team-identifier"]
    # Only explicit OS-reported fields count; no inference from bundle ID.
    observed=row.get("applicationIdentifier")
    observed_team=row.get("teamIdentifier")
    direct=isinstance(observed,str) and isinstance(observed_team,str)
    state="OS_REPORTED_MATCH" if direct and observed==expected and observed_team==team else "OS_REPORTED_MISMATCH" if direct else "OS_IDENTITY_NOT_EXPOSED"
    # Search Spotlight metadata for local historical copies; do not recurse the disk.
    candidates=[]
    try:
        paths=invoke(["/usr/bin/mdfind","kMDItemCFBundleIdentifier == '"+bundle+"'"],30).decode().splitlines()
    except (OSError,subprocess.SubprocessError):paths=[]
    for path in sorted(set(paths))[:64]:
        p=pathlib.Path(path)
        if p.suffix!=".app" or not p.is_dir() or p.is_symlink():continue
        try:
            info=plistlib.loads((p/"Info.plist").read_bytes())
            if info.get("CFBundleIdentifier")!=bundle:continue
            invoke(["/usr/bin/codesign","--verify","--strict",str(p)],30)
            e=plistlib.loads(invoke(["/usr/bin/codesign","-d","--entitlements",":-",str(p)],30))
            candidates.append({"path_sha256":digest(str(p)),"version":info.get("CFBundleShortVersionString"),"identity_match":e.get("application-identifier")==expected and e.get("com.apple.developer.team-identifier")==team})
        except (OSError,ValueError,TypeError,subprocess.SubprocessError):continue
    result={"schema":"freqmed.r65.r1.lineage.v1","binary_sha256":receipt["build_binary_sha256"],
            "device_model":d["model"],"installed_version":row.get("version"),
            "os_reported_identity":state,"local_signed_candidates":candidates,
            "compatible_pairs":1,"installed_binary_attested":False,
            "container_continuity":"NOT_TESTED","installation":"NONE","physical_admission":"HARD_DENIED"}
    with (work/"LINEAGE.json").open("x") as f:json.dump(result,f,indent=2,sort_keys=True)
    print("R65_R1_LINEAGE="+json.dumps(result,sort_keys=True))
    print("R65_R1_DEPLOYMENT=NOT_REQUESTED")
    print("R65_R1_EVIDENCE_DIRECTORY="+str(work))
if __name__=="__main__":
    try:main()
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("R65_R1_BLOCK="+(str(e) if type(e) is ValueError and re.fullmatch(r"[A-Z0-9_]+",str(e)) else type(e).__name__))
        sys.exit(75)
