#!/usr/bin/env python3
"""Sign a private copy only. No installation or physical operation."""
import hashlib,json,pathlib,plistlib,re,shutil,subprocess,sys,tempfile
from datetime import datetime,timezone

ROOT=pathlib.Path(__file__).resolve().parent
P=ROOT.parent/"PREMIUM-DESIGN-01-R6.5"/"preflight.py"
raw=P.read_bytes()
if hashlib.sha1(("blob %d"%len(raw)).encode()+b"\0"+raw).hexdigest()!="7142270bf7b2bedcd30bc846c3b7cc96d7f4db71":
    raise SystemExit("PREFLIGHT_PIN_MISMATCH")
n={"__name__":"r65_preflight","__file__":str(P)}
exec(compile(raw,str(P),"exec"),n)
invoke=n["invoke"];require=n["require"];sha=n["sha"];bundle=n["BUNDLE"]
PIN="49dcede6bfdbf0371bbdfbbb87f98ef127474f33dee6d420052957888704b2fa"

def sign(build,lineage,work):
    require(shutil.disk_usage(pathlib.Path.home()).free>=200_000_000_000,"DISK_RESERVE")
    a=n["load_historical"]()
    previous=a["read_json"](lineage)
    require(previous.get("schema")=="freqmed.r65.r1.lineage.v1" and previous.get("binary_sha256")==PIN and previous.get("installed_version")=="0.5.0","LINEAGE")
    require(previous.get("os_reported_identity") in ("OS_REPORTED_MATCH","OS_IDENTITY_NOT_EXPOSED"),"IDENTITY_CONFLICT")
    old=[x for x in previous["local_signed_candidates"] if x.get("version")=="0.5.0" and x.get("identity_match") is True]
    require(bool(old),"HISTORICAL_IDENTITY_MISSING")
    files=n["verify_build"](build)
    require(files["FREQMEDCompanion"]==PIN,"BINARY_PIN")
    work.mkdir(mode=0o700,parents=False,exist_ok=False)
    devices=a["candidates"](n["device_command"](work,"list","devices"))
    require(len(devices)==1,"EXACTLY_ONE_IPHONE_REQUIRED")
    d=devices[0]
    require(d["model"]==previous["device_model"] and d["developer_mode"]=="enabled","DEVICE_CHANGED")
    apps=n["device_command"](work,"device","info","apps","--device",d["identifier"])["result"]["apps"]
    rows=[x for x in apps if x.get("bundleIdentifier")==bundle]
    require(len(rows)==1 and rows[0].get("version")=="0.5.0","INSTALLED_VERSION_CHANGED")
    ids=set(re.findall(r'(?m)^\s*\d+\)\s+([A-F0-9]{40})\s+"(?:Apple Development|iPhone Developer):',invoke(["/usr/bin/security","find-identity","-v","-p","codesigning"]).decode()))
    matches={}
    for root in [pathlib.Path.home()/"Library/MobileDevice/Provisioning Profiles",pathlib.Path.home()/"Library/Developer/Xcode/UserData/Provisioning Profiles"]:
        for p in sorted(root.glob("*.mobileprovision")):
            try:
                require(p.stat().st_size<=5_000_000,"PROFILE_SIZE")
                data=p.read_bytes()
                with tempfile.TemporaryDirectory(dir=work) as t:
                    f=pathlib.Path(t)/"profile";f.write_bytes(data)
                    profile=plistlib.loads(invoke(["/usr/bin/security","cms","-D","-i",str(f)],20))
                for cert,ent in a["profile_match"](profile,d,ids,datetime.now(timezone.utc)):
                    matches[(sha(data),cert)]=(data,ent)
            except (ValueError,OSError,KeyError,TypeError,AttributeError,subprocess.SubprocessError):continue
    require(len(matches)==1,"COMPATIBLE_PAIR_CHANGED")
    (profile_hash,cert),(data,ent)=next(iter(matches.items()))
    for field,key in [("applicationIdentifier","application-identifier"),("teamIdentifier","com.apple.developer.team-identifier")]:
        if rows[0].get(field) is not None:require(rows[0][field]==ent[key],"OS_IDENTITY_CONFLICT")
    # Revalidate historical signed 0.5.0 against current identity, not stale report alone.
    paths=invoke(["/usr/bin/mdfind","kMDItemCFBundleIdentifier == '"+bundle+"'"],30).decode().splitlines()
    historical=False
    for path in sorted(set(paths))[:64]:
        if sha(path.encode()) not in {x["path_sha256"] for x in old}:continue
        p=pathlib.Path(path)
        try:
            require(p.is_dir() and not p.is_symlink(),"HISTORICAL_PATH")
            info=plistlib.loads((p/"Info.plist").read_bytes())
            require(info.get("CFBundleIdentifier")==bundle and info.get("CFBundleShortVersionString")=="0.5.0","HISTORICAL_VERSION")
            invoke(["/usr/bin/codesign","--verify","--strict",str(p)],30)
            e=plistlib.loads(invoke(["/usr/bin/codesign","-d","--entitlements",":-",str(p)],30))
            historical=all(e.get(k)==ent[k] for k in ("application-identifier","com.apple.developer.team-identifier"))
            if historical:break
        except (ValueError,OSError,subprocess.SubprocessError):continue
    require(historical,"HISTORICAL_IDENTITY_NOT_REVALIDATED")
    app=work/"FREQMEDCompanion.app"
    shutil.copytree(build/"FREQMEDCompanion.app",app)
    require({str(p.relative_to(app)):sha(p.read_bytes()) for p in app.rglob("*") if p.is_file()}==files,"COPY_MISMATCH")
    (app/"embedded.mobileprovision").write_bytes(data)
    with tempfile.TemporaryDirectory(dir=work) as t:
        epath=pathlib.Path(t)/"entitlements.plist";epath.write_bytes(plistlib.dumps(ent))
        invoke(["/usr/bin/codesign","--force","--sign",cert,"--entitlements",str(epath),"--timestamp=none",str(app)],120)
    invoke(["/usr/bin/codesign","--verify","--strict",str(app)],60)
    observed=plistlib.loads(invoke(["/usr/bin/codesign","-d","--entitlements",":-",str(app)],30))
    require(observed==ent,"SIGNED_ENTITLEMENTS")
    signed={}
    for p in app.rglob("*"):
        require(not p.is_symlink(),"SIGNED_SYMLINK")
        if p.is_file():signed[str(p.relative_to(app))]=sha(p.read_bytes())
    for k,v in files.items():
        if k!="FREQMEDCompanion":require(signed.get(k)==v,"RESOURCE_CHANGED")
    require(set(signed)-set(files)=={"embedded.mobileprovision","_CodeSignature/CodeResources"},"EXTRA_SIGNED_FILES")
    require(signed["embedded.mobileprovision"]==profile_hash,"PROFILE_CHANGED")
    require(n["verify_build"](build)==files,"ORIGINAL_CHANGED")
    report={"schema":"freqmed.r65.r2.signed.v1","source_binary_sha256":PIN,"signed_binary_sha256":signed["FREQMEDCompanion"],"files":signed,"historical_identity":"REVALIDATED","installed_binary_attested":False,"container_continuity":"NOT_TESTED","installation":"NONE","physical_admission":"HARD_DENIED"}
    with (work/"SIGNED.json").open("x") as f:json.dump(report,f,indent=2,sort_keys=True)
    print("R65_R2_SIGNED_COPY=PASS")
    print("R65_R2_ORIGINAL_BUILD=PASS")
    print("R65_R2_SIGNED_BINARY_SHA256="+report["signed_binary_sha256"])
    print("R65_R2_INSTALLATION=NONE")
    print("R65_R2_EVIDENCE_DIRECTORY="+str(work))

if __name__=="__main__":
    try:
        require(sys.platform=="darwin" and len(sys.argv)==4,"USAGE_MAC_BUILD_LINEAGE_NEW_WORK")
        sign(*(pathlib.Path(x).resolve() for x in sys.argv[1:]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("R65_R2_BLOCK="+(str(e) if type(e) is ValueError and re.fullmatch(r"[A-Z0-9_]+",str(e)) else type(e).__name__))
        sys.exit(75)
