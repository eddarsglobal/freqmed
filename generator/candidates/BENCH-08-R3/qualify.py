#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Offline reuse of BENCH-08 and R2 reports; optional existing iOS SDK typecheck."""
import argparse
import hashlib
import json
import pathlib
import subprocess
import sys
import capability

ROOT = pathlib.Path(__file__).resolve().parent
OWN = {"capability.py":"70e373bbff33ed615337acf9237b623f08fce6fd",
       "test_capability.py":"dc5156a7dba9095e1547b063bb92ec530999ddf0",
       "AppleCapability.swift":"90e2d17ac1ef7e802d936a8ff8085f5e6e307c87"}
def read_report(path):
    if path.stat().st_size > 2_000_000:
        raise ValueError("REPORT_TOO_LARGE")
    return json.loads(path.read_text(encoding="utf-8"))

def sdk_check():
    # Use an already installed full Xcode only. No xcode-select change, downloads,
    # installer, device interaction, signing or executable creation.
    p = subprocess.run(["/usr/bin/xcode-select","-p"],capture_output=True,text=True,timeout=10)
    if p.returncode:
        return "NOT_RUN_NO_SELECTED_XCODE"
    dev = pathlib.Path(p.stdout.strip())
    sdk = dev / "Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS.sdk"
    swift = dev / "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"
    if not sdk.is_dir() or not swift.is_file():
        return "NOT_RUN_NO_EXISTING_IOS_SDK"
    import tempfile
    with tempfile.TemporaryDirectory(prefix="freqmed_ios_typecheck_") as tmp:
        subprocess.run([str(swift),"-typecheck","-target","arm64-apple-ios15.0",
                        "-sdk",str(sdk),"-module-cache-path",tmp,
                        str(ROOT/"AppleCapability.swift")],check=True,timeout=120)
    return "PASS_SOURCE_ONLY"

def main():
    p = argparse.ArgumentParser()
    p.add_argument("baseline",type=pathlib.Path)
    p.add_argument("r2",type=pathlib.Path)
    p.add_argument("output",type=pathlib.Path)
    p.add_argument("--iphone-model")
    p.add_argument("--ios-version")
    p.add_argument("--check-existing-ios-sdk",action="store_true")
    args = p.parse_args()
    for name,pin in OWN.items():
        data=(ROOT/name).read_bytes()
        if hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()!=pin:
            raise RuntimeError("SOURCE_BLOB_MISMATCH "+name)
    print("BENCH08_R3_SOURCE_PINS=3/3 PASS",flush=True)
    model,version=capability.owner_fields(args.iphone_model,args.ios_version)
    report=capability.assess(read_report(args.baseline),read_report(args.r2),model,version)
    print("BENCH08_R3_EVIDENCE_BINDING=PASS",flush=True)
    subprocess.run([sys.executable,"-B",str(ROOT/"test_capability.py")],check=True,timeout=30)
    print("BENCH08_R3_CONTRACT_TESTS=8/8 PASS",flush=True)
    report["ios_sdk_typecheck"]=sdk_check() if args.check_existing_ios_sdk and sys.platform=="darwin" else "NOT_RUN"
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False);f.write("\n")
    print("BENCH08_R3_REPORT="+json.dumps(report,sort_keys=True,allow_nan=False),flush=True)
    print("BENCH08_R3_IOS_SDK="+report["ios_sdk_typecheck"],flush=True)
    print("BENCH08_R3_AUTONOMOUS_IOS=SOURCE_CANDIDATE_ONLY",flush=True)
    print("BENCH08_R3_INDEPENDENT_METROLOGY=NOT_VERIFIED",flush=True)
    print("BENCH08_R3_G2=NOT_CERTIFIED\nBENCH08_R3_G3=NOT_AUTHORIZED\nBENCH08_R3_PHYSICAL_ADMISSION=HARD_DENIED",flush=True)
    print("HISTORICAL_TESTS_REPEATED=NONE",flush=True)
    return 0
if __name__=="__main__":
    raise SystemExit(main())
