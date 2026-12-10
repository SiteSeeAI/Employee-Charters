"""Exercise three boundaries of the unchanged Finance v0.01 reference model.

Run from review/simulations/probes with the baseline script in its parent.
Alternatively supply the baseline script as the first argument. All evidence
is synthetic. The probes do not invoke a bank, processor or messaging service.
"""
from datetime import datetime, timezone
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

path = (Path(sys.argv[1]) if len(sys.argv) > 1
        else Path(__file__).resolve().parent.parent / "finance_v001_tests.py")
spec = spec_from_file_location("finance_model", path)
m = module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)

i = m.Instruction("Example/advance", 1, "Provider", "A", 120000)
d = m.Docket("Urgent-case", "David", i)
d.advise("David", "hold", "new payee requires validation")
now = datetime(2026, 12, 5, 15, 2, tzinfo=timezone.utc)

with TemporaryDirectory() as td, m.tx(Path(td) / "model") as c:
    c.executescript(m.SCHEMA)
    try:
        m.submit_request(c, d, "Maya", now)
    except ValueError as e:
        print("P1 partial review:", e, "| notices:",
              c.execute("SELECT count(*) FROM notices").fetchone()[0])

    m.report_tick(c, now.date(), now, {"activity": 0, "reconciled": True})
    print("P2 report tick @09:02:",
          c.execute("SELECT late,receipt FROM morning_dispatch").fetchone(),
          "| report channel attempts", c.execute("SELECT count(*) FROM sends").fetchone()[0])

    d = m.ready(i)
    link = m.submit_request(c, d, "Maya", now)
    print("P3 first, contrary reply:", m.reply(c, m.FOUNDER, link, "SMS", "s", "approve"),
          ";", m.reply(c, m.FOUNDER, link, "email", "e", "decline"))
    print("P3 subsequent dispatch using earlier ready instruction:",
          m.dispatch(c, "Lydia", d, i, "p1"))
