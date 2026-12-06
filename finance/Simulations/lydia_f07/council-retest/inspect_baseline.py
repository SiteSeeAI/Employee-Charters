"""Read the sealed v0.00 retest; do not alter it."""
import hashlib
import json
from pathlib import Path
import sys

def inspect(source):
    raw = source.read_bytes()
    original_hash = "895ae80aaf988accdfe918a7e4644f01761e792d5839a932b43fc709ada0f7b3"
    assert hashlib.sha256(raw).hexdigest() == original_hash
    result = json.loads(raw)
    observed = [(case["case"], event["observed"]) for case in result["cases"]
                for event in case["events"] if event["type"] == "receiver_observed"]
    def select(case_id, prefix, recipient=None):
        return [row for case, row in observed if case == case_id and row["key"].startswith(prefix)
                and (recipient is None or row["recipient"] == recipient)]
    defects = {}
    for case in ["B-no-effect", "C"]:
        founder_packet = select(case, "DECISION-", "Operating-Founder-SMS")[0]["body"]
        returns = select(case, "RETURN-")
        reviewers = [review["reviewer"] for review in founder_packet["reviewers"]]
        route = [[row["sender"], row["recipient"]] for row in returns]
        assert "Maya" not in reviewers and route == [["Maya","Daniel"],["Maya","Owen"],["Maya","David"]]
        defects[case+"-authority"] = {"recommendations":reviewers,"receipted_returns":route}
    receipt = select("B-common","SUB-","LocalProcessor")[0]
    notice = select("B-still-open","DEADLINE-", "Operating-Founder-SMS")[0]["body"]
    assert receipt["at"]["utc"] < notice["due"]["utc"] and notice["status"] == "overdue / timing unknown"
    defects["initiation"] = {"processor_receipt":receipt["at"],"cutoff":notice["due"],"founder_received":notice["status"]}
    refund = select("C","REVALIDATE-","David")[0]["body"]
    assert refund["original_payment"] == "CAP-JC-1820"
    assert all("posting" not in k and "reversal" not in k for k in refund)
    defects["refund"] = {"original_payment":refund["original_payment"],"received_snapshots":refund["evidence"],
                         "reversal_posting_reference":None}
    return {"sealed_input_sha256":original_hash,"council_findings_reproduced":3,"observations":defects}

if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1])),indent=2))
