#!/usr/bin/env python3
"""Build a new unsigned evidence-only candidate using exact R64 build logic."""
import hashlib,pathlib,shutil,sys
ROOT=pathlib.Path(__file__).resolve().parent
def verify(data,pin):
    if hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()!=pin:raise ValueError("SOURCE_IDENTITY")
    return data
def one(s,a,b):
    if s.count(a)!=1:raise ValueError("BUILDER_ANCHOR")
    return s.replace(a,b)
if __name__=="__main__":
    if sys.platform!="darwin" or len(sys.argv)!=2:raise SystemExit("USAGE_MAC: build.py NEW_OUTPUT_DIRECTORY")
    if shutil.disk_usage(pathlib.Path(sys.argv[1]).resolve().parent).free<200_000_000_000:raise SystemExit("DISK_RESERVE")
    original=ROOT.parent/"PREMIUM-DESIGN-01-R6.4"
    source=verify((original/"qualify.py").read_bytes(),"14b862607f2aa10a53692d5f78a34afa8084d6a8").decode()
    source=one(source,'NEW="b366ff82ea1a21c1b0766b49d5fb404856ca395c"','NEW="cb83485b2b59891f245dbf99705002d5e133b464"')
    source=one(source,'(ROOT/"r63_bridge.h")','(ROOT.parent/"PREMIUM-DESIGN-01-R6.4"/"r63_bridge.h")')
    source=one(source,'(ROOT/"r63_bridge.c")','(ROOT.parent/"PREMIUM-DESIGN-01-R6.4"/"r63_bridge.c")')
    source=one(source,'info["CFBundleShortVersionString"]="0.5.3"','info["CFBundleShortVersionString"]="0.5.4"')
    source=one(source,'freqmed.premium-design-01-r64.build.v1','freqmed.premium-design-01-r65-r4.build.v1')
    source=one(source,'"profile_admission":"NEGATIVE_ADMISSION_EXPORT_PENDING_DEVICE"','"profile_admission":"AUTOMATIC_USB_EVIDENCE_PENDING_DEVICE"')
    exec(compile(source,str(original/"qualify.py"),"exec"),{"__name__":"__main__","__file__":str(__file__)})
