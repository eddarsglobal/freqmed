#!/usr/bin/env python3
"""Verify R6.4 exported negative-admission evidence; not device attestation."""
import base64, hashlib, json, pathlib, sys
def main():
    if len(sys.argv)!=2: raise SystemExit("USAGE: verify_export.py REPORT.json")
    e=json.loads(pathlib.Path(sys.argv[1]).read_bytes())
    if e.get("schema")!="freqmed.ios.companion.envelope.v1":raise ValueError("ENVELOPE")
    raw=base64.b64decode(e["payload_base64"],validate=True)
    if hashlib.sha256(raw).hexdigest()!=e["sha256"]:raise ValueError("DIGEST")
    p=json.loads(raw)
    if p.get("schema")!="freqmed.ios.companion.payload.v1" or p.get("physical_admission")!="HARD_DENIED":raise ValueError("PAYLOAD")
    a=p["runtime_admission"]
    if a.get("schema")!="freqmed.runtime.admission.v1" or type(a.get("observed_mask")) is not int or a["observed_mask"]!=15:raise ValueError("MASK")
    for k in ("missing_profile_refused","null_receipt_counters_zero","acoustic_policy_denied","em_contract_missing"):
        if a.get(k) is not True:raise ValueError(k)
    for k in ("positive_session_executed","physical_measurement"):
        if a.get(k) is not False:raise ValueError(k)
    print("R64_EXPORT_INTEGRITY=PASS")
    print("R64_REPORTED_NEGATIVE_ADMISSION=4/4_PASS")
    print("DEVICE_ATTESTATION=NOT_VERIFIED")
    print("POSITIVE_SESSION_EXECUTION=NOT_TESTED")
if __name__=="__main__":main()
