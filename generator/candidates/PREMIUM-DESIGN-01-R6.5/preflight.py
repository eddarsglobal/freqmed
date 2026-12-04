#!/usr/bin/env python3
"""Read-only deployment admission; no signing, installation or device mutation."""
import hashlib
import json
import pathlib
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

ROOT=pathlib.Path(__file__).resolve().parent
REPO=ROOT.parents[2]
HIST="9b28980effeba16a157e9c21b47c076ad1459f43"
BUNDLE="com.eddarsglobal.freqmed.companion"
def invoke(args,timeout=60):
    return subprocess.run(args,capture_output=True,check=True,timeout=timeout).stdout
def sha(data): return hashlib.sha256(data).hexdigest()
def require(ok,reason):
    if not ok: raise ValueError(reason)
def load_historical():
    p="generator/candidates/BENCH-08-R5/admission.py"
    raw=invoke(["git","-C",str(REPO),"show",HIST+":"+p])
    require(hashlib.sha1(("blob %d"%len(raw)).encode()+b"\0"+raw).hexdigest()=="1258b9a61147633e1d3f0a673ef40508b96c7b75","HISTORICAL_IDENTITY")
    ns={"__name__":"historical_admission"}
    exec(compile(raw,p,"exec"),ns)
    return ns
def verify_build(build):
    receipt=build/"BUILD_EVIDENCE.json"
    require(receipt.is_file() and not receipt.is_symlink() and receipt.stat().st_size<262144,"BUILD_RECEIPT")
    r=json.loads(receipt.read_bytes())
    expected={"schema":"freqmed.premium-design-01-r64.build.v1","status":"PASS_UNSIGNED_ARM64_IPHONEOS",
              "source_blob":"b366ff82ea1a21c1b0766b49d5fb404856ca395c","bundle_id":BUNDLE,
              "signed":False,"deployed":False,"physical_admission":"HARD_DENIED","g2":"NOT_CERTIFIED","g3":"NOT_AUTHORIZED"}
    require(all(r.get(k)==v for k,v in expected.items()),"BUILD_METADATA")
    app=build/"FREQMEDCompanion.app"
    require(app.is_dir() and not app.is_symlink(),"APP_PATH")
    files={}
    for p in app.rglob("*"):
        require(not p.is_symlink(),"SYMLINK")
        if p.is_file(): files[str(p.relative_to(app))]=sha(p.read_bytes())
        else: require(p.is_dir(),"SPECIAL_FILE")
    require(files==r["files"],"BUILD_FILE_HASHES")
    info=plistlib.loads((app/"Info.plist").read_bytes())
    require(info["CFBundleIdentifier"]==BUNDLE and info["CFBundleShortVersionString"]=="0.5.3","APP_VERSION")
    exe=app/"FREQMEDCompanion"
    require(invoke(["/usr/bin/lipo","-archs",str(exe)]).strip()==b"arm64","ARCH")
    load=invoke(["/usr/bin/otool","-l",str(exe)]).decode()
    require(re.search(r"(?m)^\s*platform\s+(?:IOS|iOS|2)\s*$",load) and "LC_CODE_SIGNATURE" not in load,"PLATFORM_SIGNATURE")
    require(not (app/"embedded.mobileprovision").exists() and not (app/"_CodeSignature").exists(),"UNSIGNED_REQUIRED")
    return files
def device_command(work,*args):
    with tempfile.TemporaryDirectory(dir=work) as t:
        path=pathlib.Path(t)/"result.json"
        invoke(["/usr/bin/xcrun","devicectl",*args,"--json-output",str(path)],120)
        raw=json.loads(path.read_bytes())
        require(raw.get("info",{}).get("outcome")=="success","DEVICECTL_OUTCOME")
        return raw
def main():
    require(sys.platform=="darwin" and len(sys.argv)==3,"USAGE_MAC_BUILD_NEW_WORK")
    build,work=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:])
    require(shutil.disk_usage(pathlib.Path.home()).free>=200_000_000_000,"DISK_RESERVE")
    files=verify_build(build)
    a=load_historical()
    work.mkdir(mode=0o700,parents=False,exist_ok=False)
    print("R65_BUILD_HASHES=PASS",flush=True)
    devices=a["candidates"](device_command(work,"list","devices"))
    print("R65_WIRED_PAIRED_IPHONES="+str(len(devices)),flush=True)
    require(len(devices)==1,"EXACTLY_ONE_IPHONE_REQUIRED")
    d=devices[0]
    apps=device_command(work,"device","info","apps","--device",d["identifier"])["result"]["apps"]
    require(isinstance(apps,list) and all(isinstance(x,dict) and isinstance(x.get("bundleIdentifier"),str) for x in apps),"APPS_SCHEMA")
    existing=[x for x in apps if x["bundleIdentifier"]==BUNDLE]
    require(len(existing)<=1,"DUPLICATE_APP")
    identity_text=invoke(["/usr/bin/security","find-identity","-v","-p","codesigning"]).decode()
    identities=set(re.findall(r'(?m)^\s*\d+\)\s+([A-F0-9]{40})\s+"(?:Apple Development|iPhone Developer):',identity_text))
    matches=set()
    roots=[pathlib.Path.home()/"Library/MobileDevice/Provisioning Profiles",pathlib.Path.home()/"Library/Developer/Xcode/UserData/Provisioning Profiles"]
    unreadable=0
    for root in roots:
        for path in sorted(root.glob("*.mobileprovision")):
            try:
                require(path.stat().st_size<=5_000_000,"PROFILE_SIZE")
                data=path.read_bytes()
                with tempfile.TemporaryDirectory(dir=work) as t:
                    f=pathlib.Path(t)/"profile";f.write_bytes(data)
                    p=plistlib.loads(invoke(["/usr/bin/security","cms","-D","-i",str(f)],20))
                for cert,ent in a["profile_match"](p,d,identities,datetime.now(timezone.utc)):
                    matches.add((sha(data),cert))
            except (ValueError,OSError,TypeError,KeyError,AttributeError,subprocess.SubprocessError):
                unreadable+=1
    # OS app listing alone does not establish signing/container continuity.
    report={"schema":"freqmed.r65.preflight.v1","build_binary_sha256":files["FREQMEDCompanion"],
            "device_model":d["model"],"ios":d["ios"],"developer_mode":d["developer_mode"],
            "installed_app_present":bool(existing),"compatible_pairs":len(matches),
            "unreadable_profiles":unreadable,"signing_continuity":"NOT_VERIFIED",
            "installation":"NONE","physical_admission":"HARD_DENIED"}
    with (work/"PREFLIGHT.json").open("x") as f:json.dump(report,f,indent=2,sort_keys=True)
    print("R65_PREFLIGHT="+json.dumps(report,sort_keys=True),flush=True)
    print("R65_DEPLOYMENT=BLOCKED_SIGNING_CONTINUITY" if existing else "R65_DEPLOYMENT=NOT_REQUESTED",flush=True)
    print("R65_EVIDENCE_DIRECTORY="+str(work),flush=True)
if __name__=="__main__":
    try:main()
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("R65_BLOCK="+(str(e) if type(e) is ValueError and re.fullmatch(r"[A-Z0-9_]+",str(e)) else type(e).__name__))
        sys.exit(75)
