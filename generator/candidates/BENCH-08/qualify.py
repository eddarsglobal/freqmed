#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""One new read-only native capture, no historical suite execution or physical I/O."""
import hashlib,importlib.util,json,pathlib,platform,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parent
OWN={"mac_bench_identity.c":"6003d182fa62181bf6875ccb7cbc5976cfc829a3","bench_identity.py":"5320b549dd0ec7af3b56da522a8d06e372c57fdb"}
PINS=[["c5da76be8f33cd9e927772e6cc492745d180bebd","BENCH-01/mac_bench.c","1f488aafa231e33b6866285cc6dbd84e2651adb9"],["0412c0fbe2b54298a3b1dd346c78d3b56dda0e63","GEN-EM-01/native/em_hardware_discovery.h","478c2c7bb624325946da39751fefc342fdf07188"],["cf797bff3a71e0d790fc7a0a01856200a8becf93","BENCH-02/mac_preflight.c","3c9835a4d9a0bba241405924ece79c451c7a9a83"],["cf797bff3a71e0d790fc7a0a01856200a8becf93","BENCH-02/preflight.py","6102507fcc232d7e3689466ad55c5a82627611fc"],["b527bb29b87867a1f746ce32911e37b409fa21f6","BENCH-06/mac_admission.c","6012da035a970feb0ae45667ca10a1141a0a4d73"],["b527bb29b87867a1f746ce32911e37b409fa21f6","BENCH-06/admission.py","0152e6eb1bb07c9eef0f4808553db445e74a7e30"],["ab4feb065b8c978b781d2b4df16f1113e6831adc","BENCH-06-R4/evidence.json","a4af3c539898d78cdda498d46cee50412f3bcab3"],["3840a8c1b051f32915ab5663743f290849870dfe","BENCH-07-R5/BUREAU_REVIEW.md","471672f9d2f6b99108a3af0311e8716be7e0325b"]]
def verify(data,pin):
    if hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()!=pin:
        raise RuntimeError("SOURCE_BLOB_MISMATCH "+pin)
    return data
def prefix(data):
    s=data.decode("utf-8");marker="int main(void){"
    if s.count(marker)!=1:raise RuntimeError("COLLECTOR_BOUNDARY")
    return s.split(marker,1)[0]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def capture(exe,identity,admission,preflight):
    raw=subprocess.check_output([str(exe)],text=True,timeout=20)
    if len(raw)>1_500_000:raise ValueError("CAPTURE_TOO_LARGE")
    lines=raw.splitlines()
    native=admission.parse("\n".join(x for x in lines if not x.startswith("M\t")),preflight)
    inventory=identity.parse_inventory(x for x in lines if x.startswith("M\t"))
    identity.bind(native["pair"],inventory)
    return {"descriptors":native,"inventory":inventory}
def main():
    if platform.system()!="Darwin" or len(sys.argv)!=3:raise SystemExit("USAGE_MAC: python3 -B qualify.py REPO OUTPUT_JSON")
    repo=pathlib.Path(sys.argv[1]).resolve(strict=True)
    target=pathlib.Path(sys.argv[2])
    with tempfile.TemporaryDirectory(prefix="freqmed_bench08_") as tmp:
        w=pathlib.Path(tmp)
        for name,pin in OWN.items():(w/name).write_bytes(verify((ROOT/name).read_bytes(),pin))
        prefixes={"mac_bench.c":"bench01_prefix.inc","mac_preflight.c":"bench02_prefix.inc","mac_admission.c":"bench06_prefix.inc"}
        for ref,path,pin in PINS:
            name=pathlib.Path(path).name
            data=verify(subprocess.check_output(["git","-C",str(repo),"show",ref+":generator/candidates/"+path],timeout=30),pin)
            if name in prefixes:(w/prefixes[name]).write_text(prefix(data),encoding="utf-8")
            else:(w/name).write_bytes(data)
        print("BENCH08_SOURCE_PINS=%d/%d PASS"%(len(OWN)+len(PINS),len(OWN)+len(PINS)),flush=True)
        print("HISTORICAL_TESTS_REPEATED=NONE",flush=True)
        identity=load("bench_identity",w/"bench_identity.py")
        preflight=load("preflight",w/"preflight.py")
        admission=load("admission",w/"admission.py")
        identity.self_test()
        exe=w/"bench_identity"
        subprocess.run(["/usr/bin/cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-I",str(w),
                        str(w/"mac_bench_identity.c"),"-framework","CoreAudio","-framework","CoreFoundation","-o",str(exe)],check=True,timeout=120)
        raw=subprocess.check_output(["/usr/bin/nm","-u",str(exe)],text=True,timeout=20)
        symbols={line.split()[-1].lstrip("_") for line in raw.splitlines() if line.split()}
        audio={x for x in symbols if x.startswith(("Audio","AVAudio"))}
        if audio!={"AudioObjectGetPropertyData","AudioObjectGetPropertyDataSize"}:raise RuntimeError("AUDIO_IMPORT_BOUNDARY")
        print("BENCH08_LINKED_AUDIO_IMPORTS="+json.dumps(sorted(audio)),flush=True)
        first=capture(exe,identity,admission,preflight)
        second=capture(exe,identity,admission,preflight)
        stable=first==second
        pair=second["descriptors"]["pair"]
        verdict=identity.classify(pair,second["inventory"],stable)
        descriptor=admission.assess(first["descriptors"],second["descriptors"],preflight)
        model=subprocess.check_output(["/usr/sbin/sysctl","-n","hw.model"],text=True,timeout=10).strip()
        if not model or len(model)>128:raise ValueError("HOST_MODEL_INVALID")
        report={"schema":"freqmed.bench08.readonly.v1","host_model":model,"machine":platform.machine(),
                "metadata_stable":stable,"capture_sha256":preflight.fingerprint(second),
                "default_descriptor_sha256":descriptor["configuration_sha256"],
                "historical_bench06_descriptor_match":descriptor["configuration_sha256"]=="02dd8da04ea9cb809e273b177895e5b81031d576396e1e30d25f5be831e5be5a",
                "pair_binding":descriptor["pair_binding"],"output_layout_candidate":descriptor["output_float32_layout_candidate"],
                "snapshot":second,"qualification":verdict,"physical_output":"NOT_PERFORMED",
                "physical_measurement":"NOT_PERFORMED","stream_opened":False,"authorization":"NONE",
                "certification":"NOT_ISSUED","evidence_required":{
                    "nonbiological_bench_identity":None,"transducer_specification":None,
                    "physical_limits_approved":None,"independent_stop_evidence":None,
                    "instrument_identity_and_calibration":None,"uncertainty_budget":None,
                    "risk_review_and_authorization":None}}
        with target.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,sort_keys=True,allow_nan=False);f.write("\n")
        print("BENCH08_REPORT="+json.dumps(report,sort_keys=True,allow_nan=False),flush=True)
        print("BENCH08_INVENTORY="+("PASS" if stable else "BLOCK_CHANGED"),flush=True)
        print("BENCH08_USB_INPUT_CANDIDATES="+str(len(verdict["usb_input_candidates"])),flush=True)
        print("BENCH08_G2=NOT_CERTIFIED\nBENCH08_G3=NOT_AUTHORIZED\nBENCH08_PHYSICAL_ADMISSION=HARD_DENIED",flush=True)
        return 0 if stable else 75
if __name__=="__main__":raise SystemExit(main())
