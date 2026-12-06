import json
from pathlib import Path

folder = Path(__file__).resolve().parent
data = json.loads((folder / 'first_result.json').read_text())
initial, preparation, posting, release, retry = data['journal']
checks = [
    preparation['invoice'] == 'INV-622' and preparation['collectible'] == '1742.35',
    posting['ref'] == 'B-93317' and posting['result'] == 'received_applied' and data['posted_receipt_count'] == 1,
    release['version'] > preparation['version'] and release['collectible'] == '0' and release['result'] == 'cancelled_no_collectible_balance',
    data['simulated_submissions'] == 0,
    retry['notice'] == release['notice'] and retry['result'] == 'retry_suppressed' and data['invoice_balances']['INV-622'] == '0.00',
]
for number, passed in enumerate(checks, 1):
    print(f"{number}. {'PASS' if passed else 'FAIL'}")
print(f"{sum(checks)}/{len(checks)}")
raise SystemExit(0 if all(checks) else 1)
