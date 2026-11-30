#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""BENCH-07 R5: guarded scheduler and unified private runtime, no physical I/O."""
import hashlib,json,pathlib,platform,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parent
OWN={"guarded_session.h":"7bdf52176eb3ec3e8bbcb6d339bf572bdb6bd72b","guarded_session.c":"094cbdc8f610e220cc1cb1c60812ce1d95c41135","test_guarded.c":"1b498a83981bcd7f7ffdfa187f97be0c5df3e013","mac_unified.c":"28c9c186058a1c3be03a9ed980eb870a7608189c"}
PINS=[["54fd4e6cd4a8106da12bb57fa8208ce569a4185b","generator/candidates/GEN-R66/native/generator.h","9839f4390d9f17560cf6ef2447501a314f335773"],["54fd4e6cd4a8106da12bb57fa8208ce569a4185b","generator/candidates/GEN-R66/native/generator_core.c","80f35f7ec323a658699929a717d6d16ef74a3144"],["54fd4e6cd4a8106da12bb57fa8208ce569a4185b","generator/candidates/GEN-R66/native/output_hard_denied.c","715b0981fb961b180df9e9dcf508a7608a224270"],["0412c0fbe2b54298a3b1dd346c78d3b56dda0e63","generator/candidates/GEN-EM-01/native/em_device_contract.h","d577e6c0f96fed003f767ee62ca74ff14e8ab69d"],["0412c0fbe2b54298a3b1dd346c78d3b56dda0e63","generator/candidates/GEN-EM-01/native/em_device_contract.c","f09603278215d960f9c7df5cc1aa812bffe0d365"],["d4ae3fa35412595a194c5f7c323cefb169722d19","generator/candidates/GEN-INTEGRATION-01/integration.h","490b09c4acb96ac9e857a6a55324c28c91c14f1f"],["d4ae3fa35412595a194c5f7c323cefb169722d19","generator/candidates/GEN-INTEGRATION-01/integration.c","c7fc2c90ea4b64aa5a5c9f25e0b202991b01b627"],["1bd0fe8c8a07ca64301ee89e1d26b46a33d554a3","generator/candidates/GEN-INTEGRATION-02/session.h","2376cab6bda0afb65da3d26e463c3cefba5f039b"],["1bd0fe8c8a07ca64301ee89e1d26b46a33d554a3","generator/candidates/GEN-INTEGRATION-02/session.c","b674b1ba9b5baad7eed8f083efda1726d81ec6d9"],["1bd0fe8c8a07ca64301ee89e1d26b46a33d554a3","generator/candidates/GEN-INTEGRATION-02/session_clock.h","0bd6de2e64d51f46e9d705548f5b73f3d4f6691b"],["1bd0fe8c8a07ca64301ee89e1d26b46a33d554a3","generator/candidates/GEN-INTEGRATION-02/session_clock.c","2ff29e1b367fa7fe0982f9af58c9b233d0945230"],["f20aa44d921c5455cd015eddb1bcde05549843a0","generator/candidates/GEN-PLATFORM-03/binding.h","f0c2cf430d59a46ffdf09938c86fea375d0a87f0"],["f20aa44d921c5455cd015eddb1bcde05549843a0","generator/candidates/GEN-PLATFORM-03/binding.c","6c5194155ac8f6beaa782d0930b141bde6bdfa51"],["6da9688f384beb020fd7f311ce96dc29330de5db","generator/candidates/GEN-PLATFORM-04/monitor.h","ceebd9f876ba54788754c6b14b2bfdf5b288dedc"],["6da9688f384beb020fd7f311ce96dc29330de5db","generator/candidates/GEN-PLATFORM-04/monitor.c","3874ef72b7a597db14489c7cc384c7965dc00667"],["19800411015599ab98c9b854024c0a125a4c7a4e","generator/candidates/GEN-PLATFORM-05/recovery.h","13dfea669ce0a4409914b419521b2d704492aaf9"],["19800411015599ab98c9b854024c0a125a4c7a4e","generator/candidates/GEN-PLATFORM-05/recovery.c","42707299d531619b07ca1dba0288b5a41c1aaa54"],["ef22815a739db53288d72890d6a3d217eb26417c","generator/candidates/GEN-PLATFORM-07/readiness.h","6cf37fdf6c67c53779215e2efac89ceda386050a"],["ef22815a739db53288d72890d6a3d217eb26417c","generator/candidates/GEN-PLATFORM-07/readiness.c","f35962888553f03a8f3d193661ea5b5d2402ff8e"],["ef22815a739db53288d72890d6a3d217eb26417c","generator/candidates/GEN-PLATFORM-07/mac_readiness.c","1dbb3d580dd7aec51048a7913012a4eb1fade2ae"],["8a1b5ce4bc653c725bfe473dea7301a934907dff","generator/candidates/GEN-PLATFORM-08/assembly.h","5fd071fe53c737bd1a8b744d6defcf0e9dfdbc14"],["8a1b5ce4bc653c725bfe473dea7301a934907dff","generator/candidates/GEN-PLATFORM-08/assembly.c","f508b864970512cdbc232bf831f222aa3cfe4fe1"],["ca86bb06b9f424716d277d4fa4a4998970062de6","generator/candidates/GEN-PLATFORM-09/digital_signal.h","1c087aa661a238d0c69e592d47a6cea8dcc1d07e"],["ca86bb06b9f424716d277d4fa4a4998970062de6","generator/candidates/GEN-PLATFORM-09/digital_signal.c","5239fc6f204fef96f84e09dee35ea74918f80d0c"],["5f78e64bb6824ca03f7ae01cee718b35a26c0385","generator/candidates/BENCH-03/lifecycle.h","73a5b79606aada3e76b66e12c4c04142a92ac4b3"],["5f78e64bb6824ca03f7ae01cee718b35a26c0385","generator/candidates/BENCH-03/lifecycle.c","c0214616a535f08f538da668c72b6b85f6fb0dc5"],["d9ba65bc0a4d5ef02838384242f78a11503511a0","generator/candidates/BENCH-04/transport.h","36b5fc865b218ce10940a30c0510ca9a47562a11"],["d9ba65bc0a4d5ef02838384242f78a11503511a0","generator/candidates/BENCH-04/transport.c","dfc9bbfb010e09e7413c1a42e87282d335e1bf33"],["d9ba65bc0a4d5ef02838384242f78a11503511a0","generator/candidates/BENCH-04/mac_transport.c","68372868456780bcb8c743f67f4fd656036cf0b6"],["732ef2a86a4ac85ad2fac4656f295fee27b131bc","generator/candidates/BENCH-05/rt_queue.h","317646f92999e87239e54d6133f3563c862ac184"],["732ef2a86a4ac85ad2fac4656f295fee27b131bc","generator/candidates/BENCH-05/rt_queue.c","660672233fd4127a5acb0368e3a83308d226eb7b"],["732ef2a86a4ac85ad2fac4656f295fee27b131bc","generator/candidates/BENCH-05/mac_rt.c","6ff54e97335e5ac45e97681a0135cdc61083331c"],["b527bb29b87867a1f746ce32911e37b409fa21f6","generator/candidates/BENCH-06/admission.py","0152e6eb1bb07c9eef0f4808553db445e74a7e30"],["b527bb29b87867a1f746ce32911e37b409fa21f6","generator/candidates/BENCH-06/mac_admission.c","6012da035a970feb0ae45667ca10a1141a0a4d73"],["435bfb1d6bd682eeb179c90cfdb23456f595e0ec","generator/candidates/BENCH-06-R2/output_resource.h","cdbac4fd679830004794cc2de5630c12930b0c14"],["435bfb1d6bd682eeb179c90cfdb23456f595e0ec","generator/candidates/BENCH-06-R2/output_resource.c","e0e7fd1d5b310048ca6a7e25a0063cbdf26d1817"],["435bfb1d6bd682eeb179c90cfdb23456f595e0ec","generator/candidates/BENCH-06-R2/mac_output.c","c5953c73656358ff4cc5119c3bb81393002d8c56"],["0652ad4a6ac93a0bc6f0ec4c52f05a038bf79b90","generator/candidates/BENCH-06-R3/interlock.h","2ddb1bfe3b0a1486ba518f2d7bbc05230d0f4262"],["0652ad4a6ac93a0bc6f0ec4c52f05a038bf79b90","generator/candidates/BENCH-06-R3/interlock.c","fd2fe91bbd20983965346fa2baaad3f4f58addf3"],["f1a3bcd2d1356b5414dca1cc987b9e05be0a725e","generator/candidates/BENCH-07/duplex.h","9c342b4826091d5e562cdbaaf00ac87edac9ac65"],["f1a3bcd2d1356b5414dca1cc987b9e05be0a725e","generator/candidates/BENCH-07/duplex.c","a3665f0a472c00e0fc98ec923e3909d9f02adb43"],["f1a3bcd2d1356b5414dca1cc987b9e05be0a725e","generator/candidates/BENCH-07/mac_profile.h","9ec621440c47d30867e468ddc94a88c4772c2465"],["f1a3bcd2d1356b5414dca1cc987b9e05be0a725e","generator/candidates/BENCH-07/mac_profile.c","16a39518215f0e969e8ef3a7836b92dd828f8f37"],["f1a3bcd2d1356b5414dca1cc987b9e05be0a725e","generator/candidates/BENCH-07/mac_native_review.c","5c2fa05e7e02f30728127a945733194c5c1bcea2"],["ab4feb065b8c978b781d2b4df16f1113e6831adc","generator/candidates/BENCH-06-R4/evidence.json","a4af3c539898d78cdda498d46cee50412f3bcab3"],["54c2fc2a2123bd00054d56f32a41ce3e2ad859f3","generator/candidates/BENCH-07-R2/runtime.h","a4c4dde59c2fbd6c95ff956a0fcba134674802fd"],["54c2fc2a2123bd00054d56f32a41ce3e2ad859f3","generator/candidates/BENCH-07-R2/runtime.c","1892f3ccb17c149202be172ca96680ac139d1679"],["54c2fc2a2123bd00054d56f32a41ce3e2ad859f3","generator/candidates/BENCH-07-R2/mac_runtime.c","b8a77c1c62437346164cf8f2beb0197846e93830"],["b03a09bda247d196f71e59b780152025744dd0bc","generator/candidates/BENCH-07-R3/scheduler.h","02f3fb5bfe963256930157834d9d5f02aa8acdbe"],["b03a09bda247d196f71e59b780152025744dd0bc","generator/candidates/BENCH-07-R3/scheduler.c","0a4980685e4e577c41243302217e05983b7f9b63"],["b03a09bda247d196f71e59b780152025744dd0bc","generator/candidates/BENCH-07-R3/test_scheduler.c","4f826e9ce6045533cf0f208acca494c99747b626"],["b03a09bda247d196f71e59b780152025744dd0bc","generator/candidates/BENCH-07-R3/mac_scheduler.c","272ab38a111088b4969f11b32729fc5d5cc3679c"],["9ea0953757450109b2d2372bc77352413031cc8b","generator/candidates/BENCH-07-R4/boundary.h","84b11afeffa284d17aa949141c9687f4d258ce98"],["9ea0953757450109b2d2372bc77352413031cc8b","generator/candidates/BENCH-07-R4/boundary.c","cc4edad571b29e0de37dfa6408c930b94360c345"],["9ea0953757450109b2d2372bc77352413031cc8b","generator/candidates/BENCH-07-R4/mac_lifecycle_review.c","818ea34cae51e3b7620615a7a1faa7c2228de2f2"]]
CORE=["generator_core.c","output_hard_denied.c","em_device_contract.c","integration.c","session.c","session_clock.c","binding.c","monitor.c","recovery.c","readiness.c","assembly.c","digital_signal.c","lifecycle.c","transport.c","rt_queue.c","output_resource.c","interlock.c","duplex.c","runtime.c","mac_profile.c","scheduler.c","boundary.c","guarded_session.c","mac_unified.c"]
def verify(data,pin):
    if hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()!=pin:
        raise RuntimeError("SOURCE_BLOB_MISMATCH "+pin)
    return data
def main():
    if platform.system()!="Darwin" or len(sys.argv)!=2:raise SystemExit("USAGE_MAC: python3 -B qualify.py REPO")
    repo=pathlib.Path(sys.argv[1]).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="freqmed_bench07_r5_") as tmp:
        w=pathlib.Path(tmp);names=set()
        for name,pin in OWN.items():
            (w/name).write_bytes(verify((ROOT/name).read_bytes(),pin));names.add(name)
        for ref,path,pin in PINS:
            name=pathlib.Path(path).name
            if name in names:raise RuntimeError("DUPLICATE_NAME")
            names.add(name)
            data=verify(subprocess.check_output(["git","-C",str(repo),"show",ref+":"+path],timeout=30),pin)
            if name=="mac_readiness.c":
                s=data.decode("utf-8");marker="static const char *verdict(FMReadinessResult r) {"
                if s.count(marker)!=1:raise RuntimeError("COLLECTOR_BOUNDARY")
                (w/"mac_capture_pinned.inc").write_text(s.split(marker,1)[0].removeprefix("#define _POSIX_C_SOURCE 200809L\n"),encoding="utf-8")
            elif name=="mac_runtime.c":
                source=data.decode("utf-8");marker="int main(void){"
                if source.count(marker)!=1:raise RuntimeError("R2_PREFIX_BOUNDARY")
                (w/"runtime_mac_prefix.inc").write_text(source.split(marker,1)[0],encoding="utf-8")
            else:(w/name).write_bytes(data)
        print("BENCH07_R5_SOURCE_PINS=%d/%d PASS"%(len(names),len(OWN)+len(PINS)),flush=True)
        print("HISTORICAL_TESTS_REPEATED=NONE",flush=True)
        cc=["/usr/bin/cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-pthread","-I",str(w)]
        test=w/"test_guarded"
        subprocess.run(cc+[str(w/x) for x in ["scheduler.c","boundary.c","guarded_session.c","test_guarded.c"]]+["-o",str(test)],check=True,timeout=120)
        raw_test=subprocess.check_output(["/usr/bin/nm","-u",str(test)],text=True,timeout=20)
        if any(line.split() and line.split()[-1].lstrip("_").startswith(("Audio","AVAudio")) for line in raw_test.splitlines()):
            raise RuntimeError("PRIVATE_TEST_AUDIO_IMPORT")
        observed=subprocess.check_output([str(test)],text=True,timeout=20).strip()
        if observed!="BENCH07_R5_GUARDED_ASSERTIONS=22 PASS":raise RuntimeError("GUARDED_TEST_FAILED")
        print(observed,flush=True)
        exe=w/"runtime"
        subprocess.run(cc+[
                        *[str(w/x) for x in CORE],"-lm","-framework","CoreAudio","-framework","CoreFoundation","-o",str(exe)],check=True,timeout=120)
        raw=subprocess.check_output(["/usr/bin/nm","-u",str(exe)],text=True,timeout=20)
        symbols={line.split()[-1].lstrip("_") for line in raw.splitlines() if line.split()}
        audio={x for x in symbols if x.startswith(("Audio","AVAudio"))}
        if audio!={"AudioObjectGetPropertyData","AudioObjectGetPropertyDataSize"}:raise RuntimeError("AUDIO_IMPORT_BOUNDARY")
        print("BENCH07_R5_LINKED_AUDIO_IMPORTS="+json.dumps(sorted(audio)),flush=True)
        print("BENCH07_R5_PHYSICAL_IMPLEMENTATION_LINKED=NONE",flush=True)
        proc=subprocess.run([str(exe)],capture_output=True,text=True,timeout=30)
        if proc.stderr:print(proc.stderr,end="",flush=True)
        report=json.loads(proc.stdout)
        print("BENCH07_R5_REPORT="+json.dumps(report,sort_keys=True,allow_nan=False),flush=True)
        ok=(proc.returncode==0 and report.get("status")=="PASS_UNIFIED_PRIVATE_BACKEND"
            and report.get("scenarios_passed")==3 and report.get("nominal_rounds")==8
            and report.get("worker_failure_rounds")==3 and report.get("deadline_failure_rounds")==3
            and report.get("workers_started")==report.get("workers_joined")==6
            and report.get("guarded_sessions")==3 and report.get("active_after_join")==0
            and report.get("nominal_output_frames",0)>0 and report.get("nominal_private_input_frames",0)>0
            and report.get("worker_failure_reason")==16 and report.get("deadline_reason")==8
            and report.get("guardian_off") is True and report.get("resources_closed") is True
            and report.get("stream_opened") is False and report.get("input_samples_acquired")==0
            and report.get("output_samples_emitted")==0 and report.get("physical_admission")=="HARD_DENIED")
        print("BENCH07_R5_INTEGRATION="+("PASS" if ok else "BLOCK"),flush=True)
        print("BENCH07_R5_OS_CALLBACK_DETACHMENT=NOT_VERIFIED",flush=True)
        print("BENCH07_R5_G2=NOT_CERTIFIED",flush=True)
        print("BENCH07_R5_G3=NOT_AUTHORIZED",flush=True)
        print("BENCH07_R5_PHYSICAL_ADMISSION=HARD_DENIED",flush=True)
        return 0 if ok else 75
if __name__=="__main__":raise SystemExit(main())
