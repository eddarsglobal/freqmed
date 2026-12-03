#!/usr/bin/env python3
"""R6.1 portable read-only contract bridge; no device access."""
import hashlib
import pathlib
import subprocess
import tempfile
import shutil
ROOT=pathlib.Path(__file__).resolve().parent
PINS=[
 ("9c282c2633811126fcde739141cb6b8ee184c606","generator/candidates/BENCH-06-R3/interlock.h","2ddb1bfe3b0a1486ba518f2d7bbc05230d0f4262"),
 ("9c282c2633811126fcde739141cb6b8ee184c606","generator/candidates/BENCH-06-R3/interlock.c","fd2fe91bbd20983965346fa2baaad3f4f58addf3"),
 ("0412c0fbe2b54298a3b1dd346c78d3b56dda0e63","generator/candidates/GEN-EM-01/native/em_device_contract.h","d577e6c0f96fed003f767ee62ca74ff14e8ab69d"),
 ("0412c0fbe2b54298a3b1dd346c78d3b56dda0e63","generator/candidates/GEN-EM-01/native/em_device_contract.c","f09603278215d960f9c7df5cc1aa812bffe0d365")]
def main():
    cc=shutil.which("cc")
    if not cc: raise SystemExit("BLOCK_EXISTING_C_COMPILER_REQUIRED")
    with tempfile.TemporaryDirectory(prefix="freqmed_r61_") as tmp:
        w=pathlib.Path(tmp)
        for ref,path,pin in PINS:
            data=subprocess.check_output(["git","-C",str(ROOT),"show",ref+":"+path],timeout=30)
            if hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()!=pin:
                raise SystemExit("SOURCE_MISMATCH="+path)
            (w/pathlib.Path(path).name).write_bytes(data)
        print("R61_SOURCE_PINS=4/4_PASS",flush=True)
        exe=w/"binding-test"
        subprocess.run([cc,"-std=c11","-Wall","-Wextra","-Werror","-pedantic","-I",str(w),str(ROOT/"binding.c"),str(ROOT/"test_binding.c"),str(w/"interlock.c"),str(w/"em_device_contract.c"),"-lm","-o",str(exe)],check=True,timeout=60)
        subprocess.run([str(exe)],check=True,timeout=10)
        print("HISTORICAL_TESTS_REPEATED=NONE")
        print("IOS_UI_BINDING=NOT_TESTED")
if __name__=="__main__":main()
