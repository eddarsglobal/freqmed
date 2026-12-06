#!/usr/bin/env python3
"""Owner-admitted 0.5.4 USB qualification, with journaled non-reinstalling recovery."""
import fcntl,hashlib,json,os,pathlib,plistlib,re,shutil,subprocess,sys,tempfile,time,uuid
from datetime import datetime,timezone
ROOT=pathlib.Path(__file__).resolve().parent
def require(ok,reason):
    if not ok:raise ValueError(reason)
def load(p,pin):
    raw=p.read_bytes()
    require(hashlib.sha1(("blob %d"%len(raw)).encode()+b"\0"+raw).hexdigest()==pin,"SOURCE_PIN")
    ns={"__name__":"pinned_"+p.stem,"__file__":str(p)}
    exec(compile(raw,str(p),"exec"),ns)
    return ns
def write(p,obj):
    with p.open("x") as f:
        json.dump(obj,f,indent=2,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
def hashes(app):
    require(app.is_dir() and not app.is_symlink(),"APP_PATH")
    files={}
    for p in app.rglob("*"):
        require(not p.is_symlink(),"SYMLINK")
        if p.is_file():files[str(p.relative_to(app))]=hashlib.sha256(p.read_bytes()).hexdigest()
        else:require(p.is_dir(),"SPECIAL_FILE")
    return files
def main(build,old_signed,prior,out):
    require(sys.platform=="darwin","MAC_REQUIRED")
    require(shutil.disk_usage(out.parent).free>=200_000_000_000,"DISK_RESERVE")
    r3=ROOT.parent/"PREMIUM-DESIGN-01-R6.5-R3"
    usb=load(r3/"usb_continuity.py","df533cf5a6c2ca3f59c7afd6fc7b886581ed587e")
    con=load(r3/"continuity.py","7d13298ecb12cc659e6334cc7386ab5bf3c69d45")
    verifier=load(ROOT/"verify_usb.py","6037d0b644fd192c2cb884b90a660de827ab9c80")
    n=usb["n"];invoke=n["invoke"];dc=n["device_command"];sha=n["sha"];bundle=n["BUNDLE"]
    def read(p):return json.loads(con["read"](p))
    old=read(prior)
    require(old.get("schema")==usb["SCHEMA"] and old.get("phase")=="after" and old.get("installed_version_os_reported")=="0.5.3" and old.get("physical_admission")=="HARD_DENIED","PRIOR")
    con["verify_signed"](old_signed)
    old_app=old_signed/"FREQMEDCompanion.app"
    ent=plistlib.loads(invoke(["/usr/bin/codesign","-d","--entitlements",":-",str(old_app)],30))
    require(ent.get("get-task-allow") is True,"OLD_ENTITLEMENTS")
    app=build/"FREQMEDCompanion.app";r=read(build/"BUILD_EVIDENCE.json")
    expected={"schema":"freqmed.premium-design-01-r65-r4.build.v1","status":"PASS_UNSIGNED_ARM64_IPHONEOS","source_blob":"cb83485b2b59891f245dbf99705002d5e133b464","bundle_id":bundle,"signed":False,"deployed":False,"physical_admission":"HARD_DENIED","g2":"NOT_CERTIFIED","g3":"NOT_AUTHORIZED"}
    require(all(r.get(k)==v for k,v in expected.items()),"BUILD_METADATA")
    files=hashes(app);require(files==r["files"],"BUILD_HASHES")
    info=plistlib.loads((app/"Info.plist").read_bytes());old_info=plistlib.loads((old_app/"Info.plist").read_bytes())
    require(info.get("CFBundleShortVersionString")=="0.5.4" and dict(info,CFBundleShortVersionString="0.5.3")==old_info,"INFO_PLIST_CHANGED")
    old_files=hashes(old_app)
    require(set(old_files)-set(files)=={"embedded.mobileprovision","_CodeSignature/CodeResources"} and set(files)<=set(old_files),"RESOURCE_SET")
    require(all(old_files[k]==v for k,v in files.items() if k not in ("Info.plist","FREQMEDCompanion")),"RESOURCE_CHANGED")
    exe=app/"FREQMEDCompanion"
    require(invoke(["/usr/bin/lipo","-archs",str(exe)]).strip()==b"arm64","ARCH")
    commands=invoke(["/usr/bin/otool","-l",str(exe)]).decode()
    require(re.search(r"(?m)^\s*platform\s+(?:IOS|iOS|2)\s*$",commands) and "LC_CODE_SIGNATURE" not in commands,"UNSIGNED_IOS_REQUIRED")
    out.mkdir(mode=0o700,parents=False,exist_ok=True)
    require(not out.is_symlink(),"OUTPUT_SYMLINK")
    with (out/"LOCK").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run_locked(out,old,prior,app,files,old_app,ent,n,usb,verifier,read,hashes,sha,dc,invoke,bundle)
def run_locked(out,old,prior,app,files,old_app,ent,n,usb,verifier,read,hashes,sha,dc,invoke,bundle):
    a=n["load_historical"]();journal=out/"JOURNAL.jsonl"
    def event(stage,**kw):
        with journal.open("a") as f:
            f.write(json.dumps(dict(stage=stage,at=datetime.now(timezone.utc).isoformat(),**kw),sort_keys=True)+"\n")
            f.flush();os.fsync(f.fileno())
        print("R65_R4_R1_STAGE="+stage,flush=True)
    def observe():
        ds=a["candidates"](dc(out,"list","devices"));require(len(ds)==1,"EXACTLY_ONE_WIRED_IPHONE")
        d=ds[0];require(d["model"]==usb["MODEL"] and d["developer_mode"]=="enabled" and sha(d["udid"].encode())==old["device_sha256"],"DEVICE_CHANGED")
        rows=[x for x in dc(out,"device","info","apps","--device",d["identifier"])["result"]["apps"] if x.get("bundleIdentifier")==bundle]
        require(len(rows)==1 and rows[0].get("version") in ("0.5.3","0.5.4"),"INSTALLED_VERSION")
        row=rows[0]
        for field,key in (("applicationIdentifier","application-identifier"),("teamIdentifier","com.apple.developer.team-identifier")):
            if row.get(field) is not None:require(row[field]==ent[key],"OS_IDENTITY_CONFLICT")
        return d,row
    def state(version):
        d,row=observe();require(row["version"]==version,"STATE_VERSION")
        with tempfile.TemporaryDirectory(dir=out) as t:
            target=pathlib.Path(t)/"prefs.plist"
            dc(out,"device","copy","from","--device",d["identifier"],"--domain-type","appDataContainer","--domain-identifier",bundle,"--source","Library/Preferences/"+bundle+".plist","--destination",str(target))
            require(target.is_file() and not target.is_symlink() and 0<target.stat().st_size<=2_000_000,"PREFERENCES_FILE")
            p=plistlib.loads(target.read_bytes())
        d2,row2=observe();require(d2["udid"]==d["udid"] and row2["version"]==version,"STATE_TARGET_CHANGED")
        return {"device_sha256":sha(d["udid"].encode()),"hardware_model":d["model"],"instance_sha256":sha(str(uuid.UUID(p[usb["KEYS"][0]])).encode()),"language":p.get(usb["KEYS"][1],"en"),"appearance":p.get(usb["KEYS"][2],"system"),"language_explicit":usb["KEYS"][1] in p,"appearance_explicit":usb["KEYS"][2] in p}
    keys=("device_sha256","hardware_model","instance_sha256","language","appearance","language_explicit","appearance_explicit")
    def same(x,y):return all(x.get(k)==y.get(k) for k in keys)
    events=[json.loads(l) for l in journal.read_text().splitlines()] if journal.exists() else []
    intents=[e for e in events if e["stage"]=="INSTALL_INTENT"];require(len(intents)<=1,"INSTALL_INTENT_COUNT")
    d,row=observe()
    signed=out/"FREQMEDCompanion.app";receipt=out/"SIGNED.json"
    if not receipt.exists():
        require(not signed.exists() and not intents and row["version"]=="0.5.3","PARTIAL_SIGN_OR_INSTALL")
        fresh=state("0.5.3");require(same(old,fresh),"PRIOR_STATE_CHANGED")
        profile_path=old_app/"embedded.mobileprovision";data=profile_path.read_bytes()
        profile=plistlib.loads(invoke(["/usr/bin/security","cms","-D","-i",str(profile_path)],20))
        ids=set(re.findall(r'(?m)^\s*\d+\)\s+([A-F0-9]{40})\s+"(?:Apple Development|iPhone Developer):',invoke(["/usr/bin/security","find-identity","-v","-p","codesigning"]).decode()))
        matches=[(cert,e) for cert,e in a["profile_match"](profile,d,ids,datetime.now(timezone.utc)) if e==ent]
        require(len(matches)==1,"COMPATIBLE_SIGNING_IDENTITY")
        cert,_=matches[0]
        shutil.copytree(app,signed);require(hashes(signed)==files,"COPY_HASHES")
        (signed/"embedded.mobileprovision").write_bytes(data)
        with tempfile.TemporaryDirectory(dir=out) as t:
            p=pathlib.Path(t)/"entitlements.plist";p.write_bytes(plistlib.dumps(ent))
            invoke(["/usr/bin/codesign","--force","--sign",cert,"--entitlements",str(p),"--timestamp=none",str(signed)],120)
        sf=hashes(signed)
        require(set(sf)-set(files)=={"embedded.mobileprovision","_CodeSignature/CodeResources"} and set(files)<=set(sf),"SIGNED_SET")
        require(all(sf[k]==v for k,v in files.items() if k!="FREQMEDCompanion") and sf["embedded.mobileprovision"]==sha(data),"SIGNED_RESOURCES")
        invoke(["/usr/bin/codesign","--verify","--strict",str(signed)],60)
        require(plistlib.loads(invoke(["/usr/bin/codesign","-d","--entitlements",":-",str(signed)],30))==ent,"SIGNED_ENTITLEMENTS")
        require(hashes(app)==files,"ORIGINAL_CHANGED")
        write(receipt,{"schema":"freqmed.r65.r4.r1.signed.v1","unsigned_files":files,"files":sf,"prior_sha256":sha(prior.read_bytes()),"before":fresh})
        event("SIGNED_COPY_PASS",binary_sha256=sf["FREQMEDCompanion"])
    s=read(receipt)
    require(s.get("schema")=="freqmed.r65.r4.r1.signed.v1" and s["unsigned_files"]==files and s["prior_sha256"]==sha(prior.read_bytes()) and same(s["before"],old),"SIGNED_RECEIPT")
    require(hashes(signed)==s["files"] and hashes(app)==files,"SIGNED_ORIGINAL_HASHES")
    invoke(["/usr/bin/codesign","--verify","--strict",str(signed)],60)
    require(plistlib.loads(invoke(["/usr/bin/codesign","-d","--entitlements",":-",str(signed)],30))==ent,"SIGNED_ENTITLEMENTS")
    d,row=observe()
    if not intents:
        require(row["version"]=="0.5.3" and same(state("0.5.3"),s["before"]),"BEFORE_INSTALL_STATE")
        profile=plistlib.loads(invoke(["/usr/bin/security","cms","-D","-i",str(signed/"embedded.mobileprovision")],20))
        expiry=profile["ExpirationDate"];expiry=expiry if expiry.tzinfo else expiry.replace(tzinfo=timezone.utc)
        require(expiry>datetime.now(timezone.utc) and d["udid"] in profile.get("ProvisionedDevices",[]),"PROFILE_EXPIRED_OR_DEVICE_MISSING")
        d,row=observe();require(row["version"]=="0.5.3","BEFORE_INSTALL_VERSION")
        event("INSTALL_INTENT",binary_sha256=s["files"]["FREQMEDCompanion"])
        try:
            dc(out,"device","install","app","--device",d["identifier"],str(signed))
        except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError):
            event("INSTALL_OUTCOME_UNCERTAIN_NO_RETRY");raise ValueError("RECONCILE_WITH_SAME_COMMAND")
        event("INSTALL_OS_SUCCESS")
    else:
        require(intents[0].get("binary_sha256")==s["files"]["FREQMEDCompanion"],"INTENT_ARTIFACT")
        require(row["version"]=="0.5.4","INSTALL_UNCERTAIN_NO_RETRY")
        print("R65_R4_R1_INSTALLATION=REUSED",flush=True)
    d,row=observe();require(row["version"]=="0.5.4","TARGET_VERSION")
    after=state("0.5.4");require(same(s["before"],after),"PERSISTENT_STATE_CHANGED")
    if not (out/"AFTER.json").exists():write(out/"AFTER.json",after)
    else:require(same(read(out/"AFTER.json"),after),"AFTER_STATE_CHANGED")
    event("PERSISTENT_STATE_PASS")
    app_path=verifier["path"](row.get("url")).rstrip("/")
    require(app_path.endswith("/FREQMEDCompanion.app"),"APP_URL")
    def running():
        procs=dc(out,"device","info","processes","--device",d["identifier"])["result"]["runningProcesses"]
        return [r for r in procs if verifier["path"](r.get("executable"))==app_path+"/FREQMEDCompanion" and type(r.get("processIdentifier")) is int and r["processIdentifier"]>0]
    found=running();require(len(found)<=1,"AMBIGUOUS_PROCESS")
    if not found:
        event("LAUNCH_INTENT")
        with tempfile.TemporaryDirectory(dir=out) as t:
            cmd=["/usr/bin/xcrun","devicectl","device","process","launch","--device",d["identifier"],bundle,"--json-output",str(pathlib.Path(t)/"launch.json")]
            p=subprocess.run(cmd,capture_output=True,timeout=120)
            with (out/"LAUNCH.log").open("ab") as f:f.write(p.stdout+p.stderr+b"\n")
            if p.returncode:
                print((p.stderr+p.stdout)[-5000:].decode(errors="replace").replace(d["identifier"],"<device>").replace(d["udid"],"<device>"))
                require(bool(running()),"LAUNCH_BLOCKED_NO_REINSTALL")
        time.sleep(2)
    require(len(running())==1,"PROCESS_NOT_OBSERVED")
    qual=out/("QUALIFY_"+datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f"))
    verifier["main"](prior,qual)
    result=read(qual/"QUALIFICATION.json")
    require(result.get("reported_negative_admission")=="4/4_PASS" and result.get("observed_mask")==15,"QUALIFICATION")
    require(same(after,state("0.5.4")),"POST_QUALIFICATION_STATE")
    event("NATIVE_NEGATIVE_ADMISSION_4_OF_4_PASS")
    print("R65_R4_R1_SIGNED_ARTIFACT=PASS")
    print("R65_R4_R1_INSTALLED_VERSION=0.5.4")
    print("R65_R4_R1_PERSISTENT_STATE=PASS")
    print("R65_R4_R1_NATIVE_QUALIFICATION=4/4_PASS")
    print("R65_R4_R1_EVIDENCE_DIRECTORY="+str(out))
if __name__=="__main__":
    try:
        require(len(sys.argv)==5,"USAGE_BUILD_OLD_SIGNED_PRIOR_FIXED_OUTPUT")
        main(*(pathlib.Path(x).expanduser().resolve() for x in sys.argv[1:]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("R65_R4_R1_BLOCK="+(str(e) if type(e) is ValueError and re.fullmatch(r"[A-Z0-9_]+",str(e)) else type(e).__name__))
        sys.exit(75)
