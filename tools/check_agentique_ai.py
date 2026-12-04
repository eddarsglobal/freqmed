#!/usr/bin/env python3
"""Read-only local adoption integrity check; not a host activation or safety certification."""
import hashlib, json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
a=json.loads((root/'.agentique-ai/ADOPTION.json').read_text())
def blob(p):
    data=p.read_bytes()
    return hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()
expected={".agentique-ai/AI_SPEC.md":"af712ca888719846548875f81f48c99be180abe5",".agentique-ai/AI_CODING.md":"b0bba6078a2e7f077dc731d45c394409222326c0",".agentique-ai/AI_REASONING.md":"66d57c2fbfb9f6e58fa5427633f311ce333acee8",".agentique-ai/AI_OPTIMIZATION.md":"e3f9b31f475bace504e9ab7a0382b86fbadc39ad",".agentique-ai/AI_RESEARCH.md":"dace03c6a3305d942ba0244f277cadcd852d0cb7"}
assert a["master_commit"]=="448fd1ded1616ada4ce6e6fbc1682b5bd9b30e8e" and a["specs"]==expected and a["master_read_only"] is True
if a.get("distribution") != "1.2.0" or a.get("applied_updates") != ["UPDATE-0001","UPDATE-0002"] or a.get("pending_updates") != [] or a.get("update_journal_blob") != "55570bf8194731e9683699cb4e909862c729b3b7" or blob(root/".agentique-ai/UPDATE.md") != "55570bf8194731e9683699cb4e909862c729b3b7": raise SystemExit("UPDATE_JOURNAL_MISMATCH")
migrated={"AGENTS.md":"f041a6e679d60dcaf966b2da279d23b23feb1761","CONTEXT.md":"3d9ec3528368260a198eb0a85354e0a508a880e3","CAPABILITIES.md":"0cf1cadfdc53d275fc01ad577df436221d60aab7","ENVIRONMENT.md":"b7e70845f6d5f15f1350e8b1753a5d303177e5d8","BUREAU.md":"fdb0d2c7f505a8bdbc2ba470a64899aadc8e0c62","STATE.md":"08c99fab72f7caf48fa4b0f107c1c90412769293","TESTING.md":"42af355359b4063d99f51eccc41080f6a5343e01"}
if a.get("update_0002_migrated_docs")!=migrated: raise SystemExit("MIGRATION_RECORD_MISMATCH")
for p,h in migrated.items():
    if blob(root/p)!=h: raise SystemExit("MIGRATED_DOCUMENT_MISMATCH="+p)
for p,h in expected.items():
    if blob(root/p)!=h: raise SystemExit("SPEC_MISMATCH="+p)
if blob(root/"RoadMap.md")!="469c6f59d24e92874413ded46bef57de7d884bf0": raise SystemExit("ROADMAP_MISMATCH")
for p in a["template_mapping"]:
    if not (root/p).is_file(): raise SystemExit("DOCUMENT_MISSING="+p)
if sum(p.name.lower()=="roadmap.md" for p in root.iterdir())!=1: raise SystemExit("ROADMAP_DUPLICATE")
print("UPDATE-0002_INTEGRITY=PASS\nMASTER_PIN=PASS\nLOCAL_SPEC_BYTES=5/5 PASS\nGOVERNANCE_DOCUMENTS=12/12 PASS\nROADMAP_IDENTITY=PASS\nHOST_ACTIVATION=NOT_TESTED\nPRODUCTION=NOT_AUTHORIZED")
