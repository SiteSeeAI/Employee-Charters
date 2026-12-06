"""Exercise the archived validator without modifying it; preserve first observations."""
import hashlib
import json
import sys
from pathlib import Path
import baseline_validator as old

HERE = Path(__file__).parent
EXPECTED = "e6007864f774745c3d228d8997bfc7f739046ed8"
src = Path(old.__file__).read_bytes()
assert hashlib.sha1(f"blob {len(src)}\0".encode()+src).hexdigest() == EXPECTED

# The original receipt function is local to receipt_probe. Call the unmodified
# closure with the Council's input order before its fixed demonstration starts.
receipt = {}
def inspect_first(frame, event, arg):
    if frame.f_code is old.receipt_probe.__code__ and event == "line" and "confirm" in frame.f_locals and not receipt:
        confirm = frame.f_locals["confirm"]
        receipt["wrong_first_then_correct"] = [confirm("fresh", job, 1200) for job in ("B/advance","B/advance","A/advance")]
        receipt["wrong_amount_twice"] = [confirm("bad", "A/advance", 1100) for _ in range(2)]
        receipt["authorized_combination"] = [confirm("combined", job, 1200) for job in ("A/advance","B/advance")]
    return inspect_first
sys.settrace(inspect_first)
try: old.receipt_probe()
finally: sys.settrace(None)
refund = [old.refund(1500,300,400,0,total,unknown) for total,unknown in [(0,True),(500,True),(500,False),(500,False)]]
decision = [old.provider(old.ADVANCE,True,True,old.ADVANCE,False,False) for _ in range(6)]
orders=[("A","group"),("B",None),("C","independent")]
schedule = [old.schedule_receipts("group",orders,s,clear) for s,clear in [("unknown",False),("settled",False),("no effect",True)]]
post = [old.advance_evidence(1200,x,closed,receipt)[0] for x,closed,receipt in [(1100,False,False),(1100,False,False),(1200,True,True)]]
records={
 "receipt_allocation":["FAIL",receipt,"First wrong job was confirmed; replay accepted it; correct job then held. Second authorized allocation rejected."],
 "partial_refund":["UNVERIFIED",refund,"Balance snapshots give the correct ceilings. No attempt reservation, original-event record, released amount or posting history exists."],
 "execution":["UNVERIFIED",decision,"Identical preflight advice for every disposition. The validator cannot represent the decision, assignment or submission count."],
 "order_coverage":["FAIL",schedule,"Second dependent order omitted. Older no-effect input advised checking readiness after the newer settlement hold."],
 "cumulative_advance":["FAIL",post,"The posted component returned 1100,1100,1200 rather than increments 1100,0,100. No live ledger involved."]}
assert list(records)==list(json.loads((HERE/"scenarios.json").read_text()))
print(json.dumps({"git_blob":EXPECTED,"spec_sha256":hashlib.sha256((HERE/"scenarios.json").read_bytes()).hexdigest(),"results":records},indent=2))
