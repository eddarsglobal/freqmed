#!/usr/bin/env python3
"""R7 verify the exact flattened source graph and build only its new library/ABI boundary."""
import hashlib,json,pathlib,platform,shutil,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parent
REPO=ROOT.parents[1]
def require(ok,reason):
    if not ok:raise ValueError(reason)
def run(args,timeout=120):
    return subprocess.check_output(args,stderr=subprocess.STDOUT,timeout=timeout)
def blob(b):
    return hashlib.sha1(("blob %d"%len(b)).encode()+b"\0"+b).hexdigest()
def main(out):
    require(shutil.disk_usage(out.parent).free>=200_000_000_000,"DISK_RESERVE")
    m=json.loads((ROOT/"SOURCE_MANIFEST.json").read_bytes())
    require(m["schema"]=="freqmed.runtime.convergence.r7.v1" and m["physical_admission"]=="HARD_DENIED","MANIFEST")
    rows=m["sources"]
    require(len(rows)==41 and len({r["destination"] for r in rows})==41,"SOURCE_COUNT")
    expected=set()
    for r in rows:
        rel=pathlib.PurePosixPath(r["destination"])
        require(len(rel.parts)==2 and rel.parts[0] in ("core","policy","bridge") and rel.suffix in (".h",".c") and ".." not in rel.parts,"DESTINATION")
        p=ROOT/rel
        require(p.is_file() and not p.is_symlink() and blob(p.read_bytes())==r["sha"],"CONSOLIDATED_BLOB")
        data=run(["git","-C",str(REPO),"show",r["ref"]+":"+r["source"]])
        require(blob(data)==r["sha"] and p.read_bytes()==data,"HISTORICAL_BLOB")
        expected.add(str(rel))
    actual={p.relative_to(ROOT).as_posix() for name in ("core","policy","bridge") for p in (ROOT/name).rglob("*") if p.is_file() or p.is_symlink()}
    require(actual==expected,"SOURCE_CLOSURE")
    sources=sorted(x for x in expected if x.endswith(".c"))
    require(len(sources)==21,"UNIT_COUNT")
    cmake=(ROOT/"CMakeLists.txt").read_text()
    require(all(cmake.count("    "+s+"\n")==1 for s in sources),"CMAKE_SOURCE_LIST")
    print("R7_EXACT_SOURCE_GRAPH=41/41_PASS",flush=True)
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    # Use the already installed native compiler/archiver; no package installation.
    if sys.platform=="darwin":
        cc=run(["/usr/bin/xcrun","--find","clang"]).decode().strip()
        ar=run(["/usr/bin/xcrun","--find","ar"]).decode().strip()
    elif sys.platform.startswith("linux"):
        cc=shutil.which("cc");ar=shutil.which("ar")
        require(cc and ar,"EXISTING_TOOLCHAIN_REQUIRED")
    else:raise ValueError("USE_EXISTING_CMAKE_C11_TOOLCHAIN")
    flags=["-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2","-I",str(ROOT/"core"),"-I",str(ROOT/"bridge")]
    objects=[]
    for i,src in enumerate(sources):
        obj=out/("unit%02d.o"%i)
        subprocess.run([cc,*flags,"-c",str(ROOT/src),"-o",str(obj)],check=True,timeout=90)
        objects.append(str(obj))
    archive=out/"libfreqmed_runtime.a"
    subprocess.run([ar,"rcs",str(archive),*objects],check=True,timeout=90)
    members=run([ar,"t",str(archive)]).decode().splitlines()
    require(members==[pathlib.Path(x).name for x in objects],"ARCHIVE_MEMBERS")
    executable=out/"freqmed_link_probe"
    subprocess.run([cc,*flags,str(ROOT/"tests/link_probe.c"),str(archive),"-lm","-o",str(executable)],check=True,timeout=90)
    subprocess.run([str(executable)],check=True,timeout=10)
    report={"schema":"freqmed.r7.native-convergence.v1","source_graph":"41/41_PASS","translation_units":21,"archive_members":len(members),"new_abi_link_probe":"PASS","host":platform.system(),"architecture":platform.machine(),"archive_sha256":hashlib.sha256(archive.read_bytes()).hexdigest(),"historical_tests_repeated":False,"physical_admission":"HARD_DENIED","physical_measurement":False,"cross_platform_execution":"NOT_TESTED","installation":"NONE"}
    (out/"CONVERGENCE.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print("R7_NATIVE_UNITS=21/21_PASS")
    print("R7_STATIC_LIBRARY=PASS")
    print("R7_NEW_ABI_LINK_PROBE=PASS")
    print("R7_EVIDENCE_DIRECTORY="+str(out))
if __name__=="__main__":
    try:
        require(len(sys.argv)==2,"USAGE_NEW_OUTPUT")
        main(pathlib.Path(sys.argv[1]).expanduser().resolve())
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("R7_BLOCK="+(str(e) if type(e) is ValueError else type(e).__name__))
        sys.exit(75)
