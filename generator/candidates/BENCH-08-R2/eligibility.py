# SPDX-License-Identifier: Apache-2.0
"""Target identity resolution and evidence classification, never admission."""
import hashlib
import json
import re

TARGET = "6367c96a54df1b9f9cfe4969db9a2d6bf9341051c5982587d80856535ebc4881"
BASELINE = "dc17722b6daff6840ed8b3f7d5b9eebf6ad8645a555c5bcd10b97b27ea17c4d4"
ROUTES = {"BUILT_IN", "USB", "VIRTUAL", "AGGREGATE", "BLUETOOTH", "OTHER", "UNKNOWN"}

def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

def decode(s):
    if s == "-":
        return None
    if not re.fullmatch(r"(?:[0-9a-f]{2}){1,1023}", s):
        raise ValueError("TEXT_ENCODING")
    return bytes.fromhex(s)

def digest(s):
    v = decode(s)
    return hashlib.sha256(v).hexdigest() if v else None

def resolve(raw, target):
    rows = {}
    for line in raw.splitlines():
        p = line.split("\t")
        if len(p) != 3 or p[0] != "L":
            raise ValueError("LIST_ROW")
        ident = int(p[1])
        if not 0 < ident <= 4294967295 or ident in rows:
            raise ValueError("LIST_ID")
        rows[ident] = digest(p[2])
    if not 1 <= len(rows) <= 256:
        raise ValueError("LIST_COUNT")
    matches = [i for i, v in rows.items() if v == target]
    if len(matches) > 1:
        raise ValueError("DUPLICATE_TARGET_UID")
    return (matches[0] if matches else None, sum(v is None for v in rows.values()))

def detail(raw, ident, target):
    p = raw.strip("\n").split("\t")
    if len(p) != 13 or p[0] != "D" or int(p[1]) != ident or p[2] not in ROUTES:
        raise ValueError("DETAIL_ROW")
    transport, ic, oc, alive, running, clock = map(int, p[3:9])
    if not (-1 <= transport <= 4294967295 and -1 <= ic <= 256 and -1 <= oc <= 256 and
            alive in (-1, 0, 1) and running in (-1, 0, 1) and -1 <= clock <= 4294967295):
        raise ValueError("DETAIL_VALUE")
    if digest(p[9]) != target:
        raise ValueError("TARGET_IDENTITY_CHANGED")
    def display(s):
        v = decode(s)
        return v.decode("utf-8", errors="strict") if v else None
    fourcc = transport.to_bytes(4, "big") if transport >= 0 else b""
    return dict(os_id=ident, route=p[2], transport_code=transport,
                transport_fourcc=fourcc.decode("ascii") if fourcc and all(32 <= x <= 126 for x in fourcc) else None,
                input_channels=ic, output_channels=oc, alive=alive, running=running, clock_domain=clock,
                identity_sha256=target, model_uid_sha256=digest(p[10]),
                reported_name=display(p[11]), reported_manufacturer=display(p[12]))

def classify(first, second, unknown_count=0):
    if first != second:
        state = "BLOCK_CHANGED"
    elif first is None:
        state = "TARGET_UNRESOLVED" if unknown_count else "TARGET_NOT_PRESENT"
    elif not first["reported_name"] or not first["reported_manufacturer"]:
        state = "IDENTITY_PARTIAL"
    else:
        state = "IDENTITY_REPORTED_ONLY"
    return dict(target_status=state, physical_identity="NOT_VERIFIED", independence="NOT_VERIFIED",
                calibration="NOT_VERIFIED", uncertainty="NOT_ESTIMATED", independent_stop="NOT_VERIFIED",
                g2="NOT_CERTIFIED", g3="NOT_AUTHORIZED", physical_admission="HARD_DENIED")

def self_test():
    # Software contract vectors, never exported as observed hardware.
    a = hashlib.sha256(b"aa").hexdigest()
    row = "D\t9\tOTHER\t1634169456\t1\t0\t1\t0\t0\t6161\t6d\t4e\t4d"
    d = detail(row, 9, a)
    def reject(fn):
        try:
            fn()
        except ValueError:
            return True
        return False
    checks = [resolve("L\t9\t6161\nL\t2\t-", a) == (9, 1),
              resolve("L\t2\t6262", a) == (None, 0),
              reject(lambda: resolve("L\t9\t6161\nL\t9\t6262", a)),
              reject(lambda: resolve("L\t9\t6161\nL\t8\t6161", a)),
              reject(lambda: resolve("L\t9\tzz", a)),
              reject(lambda: resolve("", a)),
              d["reported_name"] == "N" and d["reported_manufacturer"] == "M",
              d["identity_sha256"] == a and d["transport_fourcc"] == "agrp",
              reject(lambda: detail(row, 8, a)),
              reject(lambda: detail(row.replace("6161", "6262"), 9, a)),
              reject(lambda: detail(row.replace("\t1\t0\t1\t", "\t257\t0\t1\t"), 9, a)),
              classify(d, d)["target_status"] == "IDENTITY_REPORTED_ONLY",
              classify(d, dict(d, running=1))["target_status"] == "BLOCK_CHANGED",
              classify(None, None, 1)["target_status"] == "TARGET_UNRESOLVED",
              classify(None, None)["target_status"] == "TARGET_NOT_PRESENT",
              classify(dict(d, reported_name=None), dict(d, reported_name=None))["target_status"] == "IDENTITY_PARTIAL",
              classify(d, d)["independence"] == "NOT_VERIFIED",
              all(classify(x, x)["physical_admission"] == "HARD_DENIED" for x in (d, None))]
    if not all(checks):
        raise RuntimeError("CONTRACT_FAILED " + str([i+1 for i, x in enumerate(checks) if not x]))
    print("BENCH08_R2_ASSERTIONS=%d PASS" % len(checks), flush=True)

if __name__ == "__main__":
    self_test()
