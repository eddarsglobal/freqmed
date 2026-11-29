#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""BENCH-07 R4: new atomic boundary tests, source-only native lifecycle syntax."""
import hashlib,pathlib,platform,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parent
OWN={"boundary.h":"84b11afeffa284d17aa949141c9687f4d258ce98","boundary.c":"cc4edad571b29e0de37dfa6408c930b94360c345","test_boundary.c":"27e80464d381007325e66f6a979e87e8b3e148dc","mac_lifecycle_review.c":"818ea34cae51e3b7620615a7a1faa7c2228de2f2"}
PINS=[["f1a3bcd2d1356b5414dca1cc987b9e05be0a725e","BENCH-07/mac_profile.h","9ec621440c47d30867e468ddc94a88c4772c2465"],["f1a3bcd2d1356b5414dca1cc987b9e05be0a725e","BENCH-07/duplex.h","9c342b4826091d5e562cdbaaf00ac87edac9ac65"],["435bfb1d6bd682eeb179c90cfdb23456f595e0ec","BENCH-06-R2/output_resource.h","cdbac4fd679830004794cc2de5630c12930b0c14"],["f1a3bcd2d1356b5414dca1cc987b9e05be0a725e","BENCH-07/mac_native_review.c","5c2fa05e7e02f30728127a945733194c5c1bcea2"],["b03a09bda247d196f71e59b780152025744dd0bc","BENCH-07-R3/scheduler.c","0a4980685e4e577c41243302217e05983b7f9b63"],["54c2fc2a2123bd00054d56f32a41ce3e2ad859f3","BENCH-07-R2/runtime.c","1892f3ccb17c149202be172ca96680ac139d1679"],["f1a3bcd2d1356b5414dca1cc987b9e05be0a725e","BENCH-07/duplex.c","a3665f0a472c00e0fc98ec923e3909d9f02adb43"]]
def verify(data,pin):
    if hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()!=pin:
        raise RuntimeError("SOURCE_BLOB_MISMATCH "+pin)
    return data
def main():
    if platform.system()!="Darwin" or len(sys.argv)!=2:raise SystemExit("USAGE_MAC: python3 -B qualify.py REPO")
    repo=pathlib.Path(sys.argv[1]).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="freqmed_bench07_r4_") as tmp:
        w=pathlib.Path(tmp);names=set()
        for name,pin in OWN.items():
            (w/name).write_bytes(verify((ROOT/name).read_bytes(),pin));names.add(name)
        for ref,path,pin in PINS:
            name=pathlib.Path(path).name
            if name in names:raise RuntimeError("DUPLICATE_NAME")
            names.add(name)
            (w/name).write_bytes(verify(subprocess.check_output(["git","-C",str(repo),"show",ref+":generator/candidates/"+path],timeout=30),pin))
        print("BENCH07_R4_SOURCE_PINS=%d/%d PASS"%(len(names),len(OWN)+len(PINS)),flush=True)
        print("HISTORICAL_TESTS_REPEATED=NONE",flush=True)
        cc=["/usr/bin/cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-pthread","-I",str(w)]
        # Source review only. No native object, link or execution.
        subprocess.run(cc+["-fsyntax-only",str(w/"mac_lifecycle_review.c")],check=True,timeout=120)
        print("BENCH07_R4_NATIVE_LIFECYCLE_SYNTAX=PASS",flush=True)
        exe=w/"test_boundary"
        subprocess.run(cc+[str(w/"boundary.c"),str(w/"test_boundary.c"),"-o",str(exe)],check=True,timeout=120)
        raw=subprocess.check_output(["/usr/bin/nm","-u",str(exe)],text=True,timeout=20)
        symbols={line.split()[-1].lstrip("_") for line in raw.splitlines() if line.split()}
        if any(x.startswith(("Audio","AVAudio")) for x in symbols):raise RuntimeError("UNEXPECTED_AUDIO_IMPORT")
        print("BENCH07_R4_LINKED_AUDIO_IMPORTS=NONE",flush=True)
        print("BENCH07_R4_PHYSICAL_IMPLEMENTATION_LINKED=NONE",flush=True)
        observed=subprocess.check_output([str(exe)],text=True,timeout=20).strip()
        if observed!="BENCH07_R4_BOUNDARY_ASSERTIONS=31 PASS":raise RuntimeError("BOUNDARY_TEST_FAILED")
        print(observed,flush=True)
        print("BENCH07_R4_PRIVATE_QUIESCENCE=PASS",flush=True)
        print("BENCH07_R4_OS_CALLBACK_DETACHMENT=NOT_VERIFIED",flush=True)
        print("BENCH07_R4_PHYSICAL_ADMISSION=HARD_DENIED",flush=True)
        return 0
if __name__=="__main__":raise SystemExit(main())
