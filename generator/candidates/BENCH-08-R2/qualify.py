#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Targeted native identity read and evidence gap report; no activation."""
import hashlib,importlib.util,json,pathlib,platform,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parent
OWN={"mac_target.c":"689fd9ff29fb4f8af4efec563572d68a1a97179a","eligibility.py":"61d54148897d89c0f1594fa1d8b08974ca17bcd6"}
PINS=[["c5da76be8f33cd9e927772e6cc492745d180bebd","BENCH-01/mac_bench.c","1f488aafa231e33b6866285cc6dbd84e2651adb9"],["0412c0fbe2b54298a3b1dd346c78d3b56dda0e63","GEN-EM-01/native/em_hardware_discovery.h","478c2c7bb624325946da39751fefc342fdf07188"],["849021ba52c2c4c7c46a8b318fe95a526ad55a1d","BENCH-08/bench_identity.py","5320b549dd0ec7af3b56da522a8d06e372c57fdb"]]
def verify(data,pin):
    if hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()!=pin:
        raise RuntimeError("SOURCE_BLOB_MISMATCH "+pin)
    return data
def load(path):
    spec=importlib.util.spec_from_file_location("eligibility",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def run(exe,*args):
    raw=subprocess.check_output([str(exe),*args],text=True,timeout=20)
    if len(raw)>600000:raise ValueError("CAPTURE_TOO_LARGE")
    return raw
def capture(exe,e):
    ident,unknown=e.resolve(run(exe),e.TARGET)
    d=e.detail(run(exe,str(ident)),ident,e.TARGET) if ident is not None else None
    again,unknown2=e.resolve(run(exe),e.TARGET)
    if again!=ident or unknown2!=unknown:raise ValueError("TARGET_CHANGED_DURING_CAPTURE")
    return d,unknown
def main():
    if platform.system()!="Darwin" or len(sys.argv)!=4:
        raise SystemExit("USAGE_MAC: python3 -B qualify.py REPO BENCH08_JSON OUTPUT_JSON")
    repo=pathlib.Path(sys.argv[1]).resolve(strict=True)
    source=pathlib.Path(sys.argv[2]).resolve(strict=True)
    output=pathlib.Path(sys.argv[3])
    if source.stat().st_size>2_000_000:raise ValueError("BASELINE_TOO_LARGE")
    with tempfile.TemporaryDirectory(prefix="freqmed_bench08_r2_") as tmp:
        w=pathlib.Path(tmp)
        for n,pin in OWN.items():(w/n).write_bytes(verify((ROOT/n).read_bytes(),pin))
        for ref,path,pin in PINS:
            name=pathlib.Path(path).name
            data=verify(subprocess.check_output(["git","-C",str(repo),"show",ref+":generator/candidates/"+path],timeout=30),pin)
            if name=="mac_bench.c":
                s=data.decode("utf-8");marker="int main(void){"
                if s.count(marker)!=1:raise RuntimeError("PREFIX_BOUNDARY")
                (w/"bench01_prefix.inc").write_text(s.split(marker,1)[0],encoding="utf-8")
            else:(w/name).write_bytes(data)
        print("BENCH08_R2_SOURCE_PINS=%d/%d PASS"%(len(OWN)+len(PINS),len(OWN)+len(PINS)),flush=True)
        print("HISTORICAL_TESTS_REPEATED=NONE",flush=True)
        e=load(w/"eligibility.py")
        old=json.loads(source.read_text(encoding="utf-8"))
        if old.get("schema")!="freqmed.bench08.readonly.v1" or old.get("capture_sha256")!=e.BASELINE or e.fingerprint(old["snapshot"])!=e.BASELINE or old.get("metadata_stable") is not True:
            raise ValueError("BASELINE_MISMATCH")
        targets=[r for r in old["snapshot"]["inventory"] if r["identity_sha256"]==e.TARGET]
        if len(targets)!=1 or targets[0]["route"]!="OTHER":raise ValueError("BASELINE_TARGET_MISMATCH")
        model=subprocess.check_output(["/usr/sbin/sysctl","-n","hw.model"],text=True,timeout=10).strip()
        if model!=old.get("host_model") or platform.machine()!=old.get("machine"):raise ValueError("HOST_MISMATCH")
        print("BENCH08_R2_BASELINE_BINDING=PASS",flush=True)
        e.self_test()
        exe=w/"target"
        subprocess.run(["/usr/bin/cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-I",str(w),str(w/"mac_target.c"),"-framework","CoreAudio","-framework","CoreFoundation","-o",str(exe)],check=True,timeout=120)
        raw=subprocess.check_output(["/usr/bin/nm","-u",str(exe)],text=True,timeout=20)
        symbols={line.split()[-1].lstrip("_") for line in raw.splitlines() if line.split()}
        audio={x for x in symbols if x.startswith(("Audio","AVAudio"))}
        if audio!={"AudioObjectGetPropertyData","AudioObjectGetPropertyDataSize"}:raise RuntimeError("AUDIO_IMPORT_BOUNDARY")
        print("BENCH08_R2_LINKED_AUDIO_IMPORTS="+json.dumps(sorted(audio)),flush=True)
        first,u1=capture(exe,e);second,u2=capture(exe,e)
        verdict=e.classify(first,second,max(u1,u2))
        stable=first==second and u1==u2
        model_match=second is not None and second["model_uid_sha256"] is not None and second["model_uid_sha256"]==targets[0]["model_uid_sha256"]
        if not stable:verdict["target_status"]="BLOCK_CHANGED"
        elif second is not None and not model_match:verdict["target_status"]="MODEL_IDENTITY_NOT_CONFIRMED"
        report={"schema":"freqmed.bench08.r2.v1","baseline_capture_sha256":e.BASELINE,
                "host_model":model,"metadata_stable":stable,"model_uid_match":model_match,
                "target":second,"unresolved_uid_count":u2,"qualification":verdict,
                "required_external_evidence":{"instrument_make_model":None,"instrument_physical_identity":None,
                "independent_signal_chain":None,"calibration_certificate":None,"measurement_uncertainty":None,
                "transducer_limits":None,"independent_stop":None,"nonbiological_bench_risk_review":None},
                "physical_output":"NOT_PERFORMED","physical_measurement":"NOT_PERFORMED","stream_opened":False,
                "authorization":"NONE","certification":"NOT_ISSUED"}
        with output.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,sort_keys=True,allow_nan=False);f.write("\n")
        # No raw UIDs or potentially personalized display names in the terminal.
        public={k:second[k] for k in ("os_id","route","transport_fourcc","input_channels","output_channels","alive","running","clock_domain")} if second else None
        print("BENCH08_R2_TARGET="+json.dumps(public,sort_keys=True),flush=True)
        print("BENCH08_R2_TARGET_STATUS="+verdict["target_status"],flush=True)
        print("BENCH08_R2_MODEL_UID_MATCH="+str(model_match).upper(),flush=True)
        print("BENCH08_R2_INDEPENDENT_METROLOGY=NOT_VERIFIED",flush=True)
        print("BENCH08_R2_G2=NOT_CERTIFIED\nBENCH08_R2_G3=NOT_AUTHORIZED\nBENCH08_R2_PHYSICAL_ADMISSION=HARD_DENIED",flush=True)
        return 0 if stable else 75
if __name__=="__main__":raise SystemExit(main())
