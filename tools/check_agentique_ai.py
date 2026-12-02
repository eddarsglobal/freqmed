#!/usr/bin/env python3
"""Read-only local adoption integrity check; not a host activation or safety certification."""
import hashlib, json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
a=json.loads((root/'.agentique-ai/ADOPTION.json').read_text())
def blob(p):
    data=p.read_bytes()
    return hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()
expected={".agentique-ai/AI_SPEC.md":"15e1fdb9b3c77091930c7899f29ca0668489c632",".agentique-ai/AI_CODING.md":"4e63d9b0a4720424872a89f19dd1cd3034e9018f",".agentique-ai/AI_REASONING.md":"7932d66e253483521eb541e91401dcdf03d5f41c",".agentique-ai/AI_OPTIMIZATION.md":"f54f9db7279fb7a2c8bd060bfbd002f7c0ba9bcb",".agentique-ai/AI_RESEARCH.md":"dace03c6a3305d942ba0244f277cadcd852d0cb7"}
assert a["master_commit"]=="167b667073d825695f889a9fb51a3de57e30ac21" and a["specs"]==expected and a["master_read_only"] is True
if a.get("distribution") != "1.1.0" or a.get("applied_updates") != ["UPDATE-0001"] or a.get("pending_updates") != [] or a.get("update_journal_blob") != "d309a999ce6c85024882cce1a10d2849f28543db" or blob(root/".agentique-ai/UPDATE.md") != "d309a999ce6c85024882cce1a10d2849f28543db": raise SystemExit("UPDATE_JOURNAL_MISMATCH")
for p,h in expected.items():
    if blob(root/p)!=h: raise SystemExit("SPEC_MISMATCH="+p)
if blob(root/"RoadMap.md")!="469c6f59d24e92874413ded46bef57de7d884bf0": raise SystemExit("ROADMAP_MISMATCH")
for p in a["template_mapping"]:
    if not (root/p).is_file(): raise SystemExit("DOCUMENT_MISSING="+p)
if sum(p.name.lower()=="roadmap.md" for p in root.iterdir())!=1: raise SystemExit("ROADMAP_DUPLICATE")
print("UPDATE-0001_INTEGRITY=PASS\nMASTER_PIN=PASS\nLOCAL_SPEC_BYTES=5/5 PASS\nGOVERNANCE_DOCUMENTS=12/12 PASS\nROADMAP_IDENTITY=PASS\nHOST_ACTIVATION=NOT_TESTED\nPRODUCTION=NOT_AUTHORIZED")
