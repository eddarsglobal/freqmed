#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read-only bench identity and missing-evidence classification. Never grants admission."""
import hashlib
import re

ROUTES = {"BUILT_IN", "USB", "VIRTUAL", "AGGREGATE", "BLUETOOTH", "OTHER", "UNKNOWN"}
def identity(s):
    if s == "-":
        return None
    if not re.fullmatch(r"(?:[0-9a-f]{2}){1,1023}", s):
        raise ValueError("IDENTITY_ENCODING")
    return hashlib.sha256(bytes.fromhex(s)).hexdigest()

def parse_inventory(lines):
    rows = {}
    for line in lines:
        p = line.split("\t")
        if len(p) != 12 or p[0] != "M" or p[2] not in ROUTES:
            raise ValueError("INVENTORY_ROW")
        ident = int(p[1])
        ic, oc, alive, running, clock, di, do = map(int, p[3:10])
        if not (0 < ident <= 4294967295 and ident not in rows and
                -1 <= ic <= 256 and -1 <= oc <= 256 and alive in (-1, 0, 1) and
                running in (-1, 0, 1) and -1 <= clock <= 4294967295 and di in (0, 1) and do in (0, 1)):
            raise ValueError("INVENTORY_VALUE")
        rows[ident] = dict(os_id=ident, route=p[2], input_channels=None if ic < 0 else ic,
                           output_channels=None if oc < 0 else oc, alive=None if alive < 0 else bool(alive),
                           running_somewhere=None if running < 0 else bool(running),
                           clock_domain=None if clock < 0 else clock,
                           default_input=bool(di), default_output=bool(do),
                           identity_sha256=identity(p[10]), model_uid_sha256=identity(p[11]))
    if not 1 <= len(rows) <= 256 or any(sum(r[k] for r in rows.values()) != 1
                                          for k in ("default_input", "default_output")):
        raise ValueError("INVENTORY_INCOMPLETE")
    return [rows[k] for k in sorted(rows)]

def bind(pair, rows):
    index = {r["os_id"]: r for r in rows}
    for side, direction in (("I", "input"), ("O", "output")):
        e = pair[side]
        r = index.get(e["os_id"])
        if not r or not r["default_" + direction] or r[direction + "_channels"] != e["channels"]:
            raise ValueError("PAIR_INVENTORY_BINDING")
        if any(r[k] != e[k] for k in ("route", "identity_sha256", "clock_domain", "alive", "running_somewhere")):
            raise ValueError("PAIR_INVENTORY_MISMATCH")
    if pair["I"]["identity_sha256"] == pair["O"]["identity_sha256"]:
        raise ValueError("SHARED_ENDPOINT_IDENTITY")

def classify(pair, rows, stable):
    bind(pair, rows)
    out = pair["O"]
    candidates = []
    for r in rows:
        if (stable and r["route"] == "USB" and r["alive"] is True and
                r["running_somewhere"] is False and r["input_channels"] and
                r["identity_sha256"] and r["identity_sha256"] != out["identity_sha256"] and
                r["os_id"] != out["os_id"]):
            candidates.append({"identity_sha256": r["identity_sha256"],
                               "model_uid_sha256": r["model_uid_sha256"],
                               "input_channels": r["input_channels"],
                               "status": "UNQUALIFIED_USB_INPUT_CANDIDATE"})
    return {"usb_input_candidates": candidates, "independent_metrology": "NOT_VERIFIED",
            "physical_limits": "NOT_MEASURED", "calibration": "NOT_VERIFIED",
            "independent_stop": "NOT_VERIFIED", "os_callback_detachment": "NOT_VERIFIED",
            "g2": "NOT_CERTIFIED", "g3": "NOT_AUTHORIZED", "physical_admission": "HARD_DENIED"}

def self_test():
    # Parser contract vectors only; no fabricated instrument observations exported.
    raw = ["M\t1\tBUILT_IN\t0\t2\t1\t0\t7\t0\t1\t6161\t6d31",
           "M\t2\tBUILT_IN\t1\t0\t1\t0\t7\t1\t0\t6262\t6d32"]
    rows = parse_inventory(raw)
    pair = {}
    for side, i, direction in (("I", 1, "input"), ("O", 0, "output")):
        pair[side] = dict(rows[i], channels=rows[i][direction + "_channels"])
    def rejects(fn):
        try:
            fn()
        except ValueError:
            return True
        return False
    extra = raw + ["M\t3\tUSB\t1\t0\t1\t0\t8\t0\t0\t6363\t-"]
    added = parse_inventory(extra)
    report = classify(pair, added, True)
    checks = [
        rows[0]["identity_sha256"] == hashlib.sha256(b"aa").hexdigest(),
        rows[0]["model_uid_sha256"] == hashlib.sha256(b"m1").hexdigest(),
        not classify(pair, rows, True)["usb_input_candidates"],
        len(report["usb_input_candidates"]) == 1,
        report["usb_input_candidates"][0]["model_uid_sha256"] is None,
        report["independent_metrology"] == "NOT_VERIFIED",
        report["physical_admission"] == "HARD_DENIED",
        report["g2"] == "NOT_CERTIFIED" and report["g3"] == "NOT_AUTHORIZED",
        not classify(pair, added, False)["usb_input_candidates"],
        not classify(pair, parse_inventory(extra[:-1] + [extra[-1].replace("\t1\t0\t8", "\t1\t1\t8")]), True)["usb_input_candidates"],
        rejects(lambda: parse_inventory(raw + raw)),
        rejects(lambda: parse_inventory(raw[:1])),
        rejects(lambda: parse_inventory([raw[0].replace("6161", "zz"), raw[1]])),
        rejects(lambda: parse_inventory([raw[0].replace("\t0\t2\t", "\t0\t257\t"), raw[1]])),
        rejects(lambda: bind(pair, parse_inventory([raw[0].replace("6161", "6464"), raw[1]]))),
        rejects(lambda: bind(pair, parse_inventory([raw[0].replace("\t1\t0\t7", "\t1\t1\t7"), raw[1]]))),
    ]
    if not all(checks):
        raise RuntimeError("BENCH08_CONTRACT_FAILED " + str([i+1 for i,x in enumerate(checks) if not x]))
    print("BENCH08_CONTRACT_ASSERTIONS=%d PASS" % len(checks), flush=True)

if __name__ == "__main__":
    self_test()
