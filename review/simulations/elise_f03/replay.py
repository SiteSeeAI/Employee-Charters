"""Replay the first model and the corrected model, including the three failures."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import shutil
import unittest
import json
import hashlib

HERE = Path(__file__).resolve().parent


def score(modules):
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in modules)
    result = unittest.TestResult()
    suite.run(result)
    return {"run": result.testsRun, "passed": result.testsRun-len(result.failures)-len(result.errors),
            "failures": [{"case":case.id().split(".")[-1], "evidence":trace.rstrip().split("AssertionError: ")[-1]}
                         for case,trace in result.failures],
            "errors": [case.id() for case,trace in result.errors]}


def run_from(path, modules):
    command = [sys.executable, "-B", "replay.py", "--score", *modules]
    return json.loads(subprocess.check_output(command, cwd=path, text=True))


def replay():
    expected_hash = (HERE/"criteria.sha256").read_text().split()[0]
    actual_hash = hashlib.sha256((HERE/"test_billing.py").read_bytes()).hexdigest()
    if expected_hash != actual_hash:
        raise ValueError("original scoring criteria changed")
    with TemporaryDirectory() as temp:
        scratch = Path(temp)
        for name in ("model.py","test_billing.py","test_followup.py","replay.py"):
            shutil.copyfile(HERE/name, scratch/name)
        subprocess.run(["patch","--quiet","-R","model.py","-i",str(HERE/"corrections.patch")],
                       cwd=scratch,check=True)
        original = run_from(scratch, ["test_billing"])
        challenge = run_from(scratch, ["test_followup"])
    final = run_from(HERE, ["test_billing", "test_followup"])
    print(json.dumps({"initial_planned":original,"initial_challenge":challenge,
                      "corrected_retest":final},indent=2))
    observed = [(r["run"],r["passed"],len(r["errors"])) for r in (original,challenge,final)]
    return 0 if observed == [(12,12,0),(3,0,0),(15,15,0)] else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--score"]:
        print(json.dumps(score(sys.argv[2:])))
    else:
        sys.exit(replay())
