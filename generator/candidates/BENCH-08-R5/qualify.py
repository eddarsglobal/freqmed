#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""R5: exact R4 bundle, local development signing and explicit device deployment."""
import argparse
import importlib.util
import json
import pathlib
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
import admission as a

ROOT=pathlib.Path(__file__).resolve().parent
PARENT="9db7bbe6fdb6eee8775fca4cc81c67838d271421"
PINS={"admission.py":"1258b9a61147633e1d3f0a673ef40508b96c7b75",
      "test_admission.py":"c91ce9722523872ff0201a420c05088e4b68775e"}
def verify_blob(data,pin):
    import hashlib
    if hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()!=pin:
        raise ValueError("SOURCE_BLOB_MISMATCH")
    return data

def write(path,obj):
    with path.open("x",encoding="utf-8") as f:
        json.dump(obj,f,sort_keys=True,indent=2,allow_nan=False);f.write("\n")

def invoke(args,timeout=60):
    return subprocess.run(args,capture_output=True,check=True,timeout=timeout).stdout

def device_command(work,*args):
    with tempfile.TemporaryDirectory(prefix="freqmed_devicectl_",dir=work) as tmp:
        path=pathlib.Path(tmp)/"result.json"
        invoke(["/usr/bin/xcrun","devicectl",*args,"--json-output",str(path)],120)
        raw=a.read_json(path)
        if raw.get("info",{}).get("outcome")!="success":raise ValueError("DEVICECTL_OUTCOME")
        return raw

def devices(work):
    return a.candidates(device_command(work,"list","devices"))

def installed(work,device):
    raw=device_command(work,"device","info","apps","--device",device["identifier"])
    apps=raw["result"]["apps"]
    if not isinstance(apps,list) or any(not isinstance(x,dict) or not isinstance(x.get("bundleIdentifier"),str) for x in apps):
        raise ValueError("INSTALLED_APPS_SCHEMA")
    return any(x["bundleIdentifier"]==a.BUNDLE for x in apps)

def profiles(device):
    identity_text=invoke(["/usr/bin/security","find-identity","-v","-p","codesigning"]).decode()
    identities=set(re.findall(r"(?m)^\s*\d+\)\s+([A-F0-9]{40})\s+\"(?:Apple Development|iPhone Developer):",identity_text))
    roots=[pathlib.Path.home()/"Library/MobileDevice/Provisioning Profiles",
           pathlib.Path.home()/"Library/Developer/Xcode/UserData/Provisioning Profiles"]
    matches={};readable=0;skipped=0
    now=datetime.now(timezone.utc)
    for root in roots:
        if not root.is_dir():continue
        for path in sorted(root.glob("*.mobileprovision")):
            try:
                if path.stat().st_size>5_000_000:raise ValueError("PROFILE_SIZE")
                data=path.read_bytes()
                # Decode a fixed local copy, never trust the mutable original path later.
                with tempfile.TemporaryDirectory(prefix="freqmed_profile_") as tmp:
                    copy=pathlib.Path(tmp)/"local.mobileprovision";copy.write_bytes(data)
                    p=plistlib.loads(invoke(["/usr/bin/security","cms","-D","-i",str(copy)],20))
                found=a.profile_match(p,device,identities,now)
                readable+=1
                for cert,ent in found:
                    matches[(a.sha(data),cert)]=(data,cert,ent,p["ExpirationDate"])
            except (OSError,ValueError,TypeError,KeyError,AttributeError,subprocess.SubprocessError):
                skipped+=1
    print("BENCH08_R5_DEVELOPMENT_IDENTITIES="+str(len(identities)),flush=True)
    print("BENCH08_R5_PROFILES_READ="+str(readable),flush=True)
    print("BENCH08_R5_PROFILES_UNREADABLE="+str(skipped),flush=True)
    print("BENCH08_R5_COMPATIBLE_PAIRS="+str(len(matches)),flush=True)
    return list(matches.values())

def deploy(args):
    app=a.verify_build(args.build)
    print("BENCH08_R5_R4_BUNDLE=13/13 PASS",flush=True)
    work=args.work
    rows=devices(work)
    print("BENCH08_R5_WIRED_PAIRED_IPHONES="+str(len(rows)),flush=True)
    if len(rows)!=1:raise ValueError("REQUIRES_EXACTLY_ONE_WIRED_PAIRED_IPHONE")
    d=rows[0]
    print("BENCH08_R5_DEVICE="+json.dumps({k:d[k] for k in ("model","ios","developer_mode")},sort_keys=True),flush=True)
    matches=profiles(d)
    if d["developer_mode"]!="enabled":raise ValueError("DEVELOPER_MODE_NOT_CONFIRMED")
    if len(matches)!=1:raise ValueError("REQUIRES_EXACTLY_ONE_COMPATIBLE_PROFILE_IDENTITY_PAIR")
    if installed(work,d):raise ValueError("EXISTING_APP_PRESERVED")
    data,cert,ent,expiry=matches[0]
    preflight={"schema":"freqmed.bench08.r5.preflight.v1","status":"PASS_LOCAL_PRECHECK",
               "device_model":d["model"],"ios":d["ios"],"device_udid_sha256":a.sha(d["udid"].encode()),
               "profile_sha256":a.sha(data),"unsigned_binary_sha256":a.BINARY,
               "physical_admission":"HARD_DENIED"}
    write(work/"PREFLIGHT.json",preflight)
    print("BENCH08_R5_PREFLIGHT=PASS_LOCAL_PRECHECK",flush=True)
    if not args.deploy:
        print("BENCH08_R5_INSTALLATION=NOT_REQUESTED",flush=True);return 0
    with open("/dev/tty","w") as prompt, open("/dev/tty","r") as answer:
        prompt.write("Installer FREQMED sur l'unique iPhone USB "+d["model"]+" ? Saisir INSTALL FREQMED : ");prompt.flush()
        if answer.readline().strip()!="INSTALL FREQMED":raise ValueError("INSTALL_NOT_APPROVED")
    if devices(work)!=[d] or installed(work,d):raise ValueError("DEVICE_OR_APP_CHANGED")
    if expiry.tzinfo is None:expiry=expiry.replace(tzinfo=timezone.utc)
    if expiry<=datetime.now(timezone.utc):raise ValueError("PROFILE_EXPIRED")
    a.verify_build(args.build)
    dst=work/"FREQMEDCompanion.app"
    if dst.exists():raise ValueError("COPY_ALREADY_EXISTS")
    shutil.copytree(app,dst)
    for name,pin in a.FILES.items():
        if a.sha((dst/name).read_bytes())!=pin:raise ValueError("COPY_MISMATCH")
    (dst/"embedded.mobileprovision").write_bytes(data)
    ep=work/"development.entitlements.plist";ep.write_bytes(plistlib.dumps(ent))
    invoke(["/usr/bin/codesign","--force","--sign",cert,"--entitlements",str(ep),"--timestamp=none",str(dst)],120)
    invoke(["/usr/bin/codesign","--verify","--strict",str(dst)],60)
    for name,pin in a.FILES.items():
        if name!="FREQMEDCompanion" and a.sha((dst/name).read_bytes())!=pin:raise ValueError("SIGNED_RESOURCE_CHANGED")
    a.verify_build(args.build)
    signed_sha=a.sha((dst/"FREQMEDCompanion").read_bytes())
    write(work/"SIGNING.json",dict(preflight,schema="freqmed.bench08.r5.signing.v1",signed_binary_sha256=signed_sha,
                                    status="PASS_LOCAL_CODESIGN",installed=False))
    print("BENCH08_R5_SIGNING=PASS_LOCAL_CODESIGN",flush=True)
    if devices(work)!=[d] or installed(work,d):raise ValueError("DEVICE_OR_APP_CHANGED")
    device_command(work,"device","install","app","--device",d["identifier"],str(dst))
    if not installed(work,d):raise ValueError("INSTALL_NOT_CONFIRMED")
    write(work/"INSTALLATION.json",dict(preflight,schema="freqmed.bench08.r5.installation.v1",
          signed_binary_sha256=signed_sha,status="PASS_INSTALL_REPORTED_BY_OS",native_runtime="NOT_TESTED",
          physical_identity_binding="NOT_VERIFIED",independent_metrology="NOT_VERIFIED"))
    print("BENCH08_R5_INSTALLATION=PASS_INSTALL_REPORTED_BY_OS",flush=True)
    print("BENCH08_R5_RUNTIME=PENDING_TWO_NATIVE_EXPORTS",flush=True)
    return 0

def exports(args,verifier):
    receipt=a.read_json(args.work/"INSTALLATION.json")
    if receipt.get("schema")!="freqmed.bench08.r5.installation.v1" or receipt.get("status")!="PASS_INSTALL_REPORTED_BY_OS" or receipt.get("unsigned_binary_sha256")!=a.BINARY or receipt.get("physical_admission")!="HARD_DENIED":
        raise ValueError("INSTALLATION_RECEIPT_REQUIRED")
    raw=[]
    for path in args.exports:
        if path.stat().st_size>262144:raise ValueError("EXPORT_SIZE")
        raw.append(path.read_bytes())
    r=a.compare_exports(*raw,verifier.verify,receipt["device_model"])
    r.update(schema="freqmed.bench08.r5.exports.v1",installation_receipt_sha256=a.sha((args.work/"INSTALLATION.json").read_bytes()))
    write(args.work/"RUNTIME_EVIDENCE.json",r)
    print("BENCH08_R5_EXPORTS="+json.dumps(r,sort_keys=True),flush=True)
    print("BENCH08_R5_RUNTIME=PASS_REPORTED_INSTANCE_CONTINUITY",flush=True)
    return 0

def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=pathlib.Path);p.add_argument("build",type=pathlib.Path);p.add_argument("work",type=pathlib.Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--deploy",action="store_true");mode.add_argument("--exports",nargs=2,type=pathlib.Path)
    args=p.parse_args()
    if sys.platform!="darwin":raise ValueError("MAC_REQUIRED")
    for n,pin in PINS.items():verify_blob((ROOT/n).read_bytes(),pin)
    data=verify_blob(invoke(["git","-C",str(args.repo),"show",PARENT+":generator/candidates/BENCH-08-R4/evidence.py"]),"a7ea3ce8b08adfb60f092935a3d4ecc00b2a7ee3")
    print("BENCH08_R5_SOURCE_PINS=3/3 PASS",flush=True)
    if args.exports:
        with tempfile.TemporaryDirectory(prefix="freqmed_r5_verifier_") as tmp:
            f=pathlib.Path(tmp)/"evidence.py";f.write_bytes(data)
            spec=importlib.util.spec_from_file_location("r4_evidence",f)
            verifier=importlib.util.module_from_spec(spec);spec.loader.exec_module(verifier)
            return exports(args,verifier)
    subprocess.run([sys.executable,"-B",str(ROOT/"test_admission.py")],check=True,timeout=30)
    print("BENCH08_R5_CONTRACT_TESTS=9/9 PASS",flush=True)
    return deploy(args)

if __name__=="__main__":
    try:raise SystemExit(main())
    except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as exc:
        # Do not publish raw device names, UDIDs, certificates, profiles or tool output.
        reason=str(exc) if type(exc) is ValueError and re.fullmatch(r"[A-Z0-9_]+",str(exc)) else type(exc).__name__
        print("BENCH08_R5_BLOCK="+reason,flush=True)
        if isinstance(exc,subprocess.CalledProcessError):
            print("BENCH08_R5_NATIVE_TOOL_EXIT="+str(exc.returncode),flush=True)
        raise SystemExit(75) from None
