#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""BENCH-07: private transport, native metadata, physical source syntax only."""
import hashlib,json,pathlib,platform,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parent
OWN={"duplex.h":"9c342b4826091d5e562cdbaaf00ac87edac9ac65","duplex.c":"a3665f0a472c00e0fc98ec923e3909d9f02adb43","test_duplex.c":"71410130056ec31cba9a1ca6c27304e42faaf68b","mac_native_review.c":"5c2fa05e7e02f30728127a945733194c5c1bcea2","mac_profile.h":"9ec621440c47d30867e468ddc94a88c4772c2465","mac_profile.c":"16a39518215f0e969e8ef3a7836b92dd828f8f37","mac_profile_main.c":"0897f78cc3c5d8e372bc66a72e60c9eefd5ad025"}
PINS=[["5f78e64bb6824ca03f7ae01cee718b35a26c0385","BENCH-03/lifecycle.h","73a5b79606aada3e76b66e12c4c04142a92ac4b3"],["5f78e64bb6824ca03f7ae01cee718b35a26c0385","BENCH-03/lifecycle.c","c0214616a535f08f538da668c72b6b85f6fb0dc5"],["d9ba65bc0a4d5ef02838384242f78a11503511a0","BENCH-04/transport.h","36b5fc865b218ce10940a30c0510ca9a47562a11"],["d9ba65bc0a4d5ef02838384242f78a11503511a0","BENCH-04/transport.c","dfc9bbfb010e09e7413c1a42e87282d335e1bf33"],["732ef2a86a4ac85ad2fac4656f295fee27b131bc","BENCH-05/rt_queue.h","317646f92999e87239e54d6133f3563c862ac184"],["732ef2a86a4ac85ad2fac4656f295fee27b131bc","BENCH-05/rt_queue.c","660672233fd4127a5acb0368e3a83308d226eb7b"],["435bfb1d6bd682eeb179c90cfdb23456f595e0ec","BENCH-06-R2/output_resource.h","cdbac4fd679830004794cc2de5630c12930b0c14"],["435bfb1d6bd682eeb179c90cfdb23456f595e0ec","BENCH-06-R2/output_resource.c","e0e7fd1d5b310048ca6a7e25a0063cbdf26d1817"],["ab4feb065b8c978b781d2b4df16f1113e6831adc","BENCH-06-R4/evidence.json","a4af3c539898d78cdda498d46cee50412f3bcab3"]]
CORE=["lifecycle.c","transport.c","rt_queue.c","output_resource.c","duplex.c"]
def verify(data,pin):
    if hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()!=pin:
        raise RuntimeError("SOURCE_BLOB_MISMATCH "+pin)
    return data
def audit(exe):
    # Check the imported native Audio* symbols of the actual linked executable.
    raw=subprocess.check_output(["/usr/bin/nm","-u",str(exe)],text=True,timeout=20)
    symbols={line.split()[-1].lstrip("_") for line in raw.splitlines() if line.split()}
    audio={name for name in symbols if name.startswith(("Audio","AVAudio"))}
    if not audio<={"AudioObjectGetPropertyData","AudioObjectGetPropertyDataSize"}:
        raise RuntimeError("UNEXPECTED_AUDIO_IMPORT "+repr(sorted(audio)))
    return sorted(audio)
def main():
    if platform.system()!="Darwin" or len(sys.argv)!=2:raise SystemExit("USAGE_MAC: python3 -B qualify.py REPO")
    repo=pathlib.Path(sys.argv[1]).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="freqmed_bench07_") as tmp:
        w=pathlib.Path(tmp);names=set()
        for name,pin in OWN.items():
            (w/name).write_bytes(verify((ROOT/name).read_bytes(),pin));names.add(name)
        for ref,path,pin in PINS:
            name=pathlib.Path(path).name
            if name in names:raise RuntimeError("DUPLICATE_NAME")
            names.add(name)
            raw=subprocess.check_output(["git","-C",str(repo),"show",ref+":generator/candidates/"+path],timeout=30)
            (w/name).write_bytes(verify(raw,pin))
        print("BENCH07_SOURCE_PINS=%d/%d PASS"%(len(names),len(OWN)+len(PINS)),flush=True)
        cc=["/usr/bin/cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-I",str(w)]
        # Native physical implementation is syntax checked, NEVER linked, loaded or executed.
        subprocess.run(cc+["-fsyntax-only",str(w/"mac_native_review.c")],check=True,timeout=120)
        print("BENCH07_PHYSICAL_SOURCE_SYNTAX=PASS",flush=True)
        def build(name,sources,extra=()):
            exe=w/name
            subprocess.run(cc+[str(w/x) for x in sources]+["-lm",*extra,"-o",str(exe)],check=True,timeout=120)
            return exe
        test=build("test",CORE+["test_duplex.c"])
        profile=build("profile",CORE+["mac_profile.c","mac_profile_main.c"],("-framework","CoreAudio","-framework","CoreFoundation"))
        imports={"test":audit(test),"profile":audit(profile)}
        if imports["test"] or set(imports["profile"])!={"AudioObjectGetPropertyData","AudioObjectGetPropertyDataSize"}:
            raise RuntimeError("AUDIO_IMPORT_BOUNDARY")
        print("BENCH07_LINKED_AUDIO_IMPORTS="+json.dumps(imports,sort_keys=True),flush=True)
        print("BENCH07_PHYSICAL_IMPLEMENTATION_LINKED=NONE",flush=True)
        result=subprocess.check_output([str(test)],text=True,timeout=20).strip()
        if result!="BENCH07_DUPLEX_ASSERTIONS=35 PASS":raise RuntimeError("DUPLEX_TEST_FAILED")
        print(result,flush=True)
        proc=subprocess.run([str(profile)],capture_output=True,text=True,timeout=20)
        report=json.loads(proc.stdout)
        print("BENCH07_NATIVE_REPORT="+json.dumps(report,sort_keys=True,allow_nan=False),flush=True)
        ok=(proc.returncode==0 and report.get("status")=="PASS_NATIVE_DUPLEX_PROFILE"
            and report.get("layout_stable") is True and report.get("private_resources_stopped") is True
            and report.get("physical_admission")=="HARD_DENIED" and report.get("stream_opened") is False
            and report.get("input_samples_acquired")==0 and report.get("output_samples_emitted")==0)
        print("BENCH07_NATIVE_DUPLEX_PROFILE="+("PASS" if ok else "BLOCK"),flush=True)
        print("BENCH07_PHYSICAL_ADMISSION=HARD_DENIED",flush=True)
        return 0 if ok else 75
if __name__=="__main__":raise SystemExit(main())
