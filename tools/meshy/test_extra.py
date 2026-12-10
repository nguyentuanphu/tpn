"""Offline test of the second approved batch (28 Nov 2026): 4 regional animals, 160 credits, 164 in the account, no reserve.
It runs in a child process because the profile is chosen by SV_MESHY_BATCH=extra when run_batch is imported. No Meshy request is made."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

CHILD = r'''
import json, tempfile, os
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
import run_batch as b
assert b.ANIMAL_BATCH == ('r091', 'r094', 'r095', 'r100') and b.PEOPLE_BATCH == () and b.COMBINED_CAP == 160
now = datetime.now(timezone.utc)
def acc(start=164):
    return dict(verifiedAt=now.isoformat(), apiCreditBalanceConfirmed=True, batchStartingAPIBalance=start,
        approvedAnimalBatch=dict(assets=list(b.ANIMAL_BATCH), cap=160, approvedAt=(now-timedelta(hours=1)).isoformat(), balanceAtApproval=start))
calls = []
def send(*a): calls.append(a); return {'result': 'task-%d' % len(calls)}
plan = b.approved_plan()
assert (plan['assets'], plan['plannedCredits'], plan['networkCalls']) == (4, 160, 0), plan
assert [r['credits'] for r in plan['rows']] == [40]*4
assert plan['floorKept'] == 0 and plan['reserveCredits'] == 0
d = tempfile.mkdtemp(); db = b.journal(Path(d)/'j.sqlite3'); b.claim_approved_journal(db)
def sub(asset, a=None):
    with patch.object(b, 'payload_for', return_value={'x': asset}):
        return b.submit(db, b.spec_for(asset, 'approved'), a or acc(), send)
sub('r091')
db.execute("UPDATE jobs SET cost=130 WHERE asset='r091'"); db.commit()   # stands for 3 finished animals (120) + 10
sub('r094')                                                               # 130 + 30 = 160 <= cap 160 and <= 164 (no 10-credit reserve)
assert b.reserved_cost(db) == 160
# a 5th spend beyond 160, and an account of 150 that would need the reserve, are refused
for asset in ('r095', 'r088', 'r040', 'cow'):
    try: sub(asset); raise SystemExit('should refuse ' + asset)
    except ValueError: pass
bad = acc(); bad['approvedAnimalBatch']['cap'] = 170
d2 = tempfile.mkdtemp(); db2 = b.journal(Path(d2)/'j.sqlite3'); b.claim_approved_journal(db2)
try:
    with patch.object(b, 'payload_for', return_value={'x': 1}): b.submit(db2, b.spec_for('r091', 'approved'), bad, send)
    raise SystemExit('cap 170 accepted')
except ValueError: pass
assert len(calls) == 2, calls
# the balance 164 minus everything planned (160) is 4: allowed; 159 would not allow the 160
try: b.check_floor(160, (159, 0)); raise SystemExit('below zero')
except ValueError: pass
print('OK')
'''

class ExtraBatch(unittest.TestCase):
    def test_extra_profile(self):
        env = dict(os.environ, SV_MESHY_BATCH='extra', PYTHONUTF8='1')
        r = subprocess.run([os.environ.get('SV_PY', sys.executable), '-c', CHILD], cwd=str(Path(__file__).parent), env=env, capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), 'OK', r.stdout + r.stderr)

DEC_CHILD = r'''
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
import tempfile
import run_batch as b
assert len(b.ANIMAL_BATCH) == 2 and len(b.PEOPLE_BATCH) == 28 and b.COMBINED_CAP == 1340 and b.APPROVED_FLOOR == 150 and b.APPROVED_RESERVE == 10
plan = b.approved_plan()
assert (plan['assets'], plan['plannedCredits'], plan['networkCalls']) == (30, 1340, 0)
assert [r['credits'] for r in plan['rows']] == [40]*2 + [45]*28
now = datetime.now(timezone.utc)
blk = lambda kind, cap: dict(assets=list(b.KIND_ASSETS[kind]), cap=cap, approvedAt=(now-timedelta(hours=1)).isoformat(), balanceAtApproval=4504)
acc = dict(verifiedAt=now.isoformat(), apiCreditBalanceConfirmed=True, batchStartingAPIBalance=4504,
           approvedAnimalBatch=blk('animal', 80), approvedPeopleBatch=blk('person', 1260))
d = tempfile.mkdtemp(); db = b.journal(Path(d)/'j.sqlite3'); b.claim_approved_journal(db)
calls = []
send = lambda *a: (calls.append(a), {'result': 'task-%d' % len(calls)})[1]
with patch.object(b, 'payload_for', return_value={'x': 1}):
    b.submit(db, b.spec_for('r098', 'approved'), acc, send)
    b.submit(db, b.spec_for('r047', 'approved'), acc, send)
    for asset in ('r040', 'r091', 'r088', 'cow'):          # earlier batches and unknown assets are refused
        try: b.spec_for(asset, 'approved'); raise SystemExit('accepted ' + asset)
        except ValueError: pass
    db.execute("UPDATE jobs SET cost=1250 WHERE asset='r047'"); db.commit()   # people so far stand at 1250
    try: b.submit(db, b.spec_for('r087', 'approved'), acc, send); raise SystemExit('people cap passed')
    except ValueError: pass
assert len(calls) == 2
print('OK')
'''

class DecBatch(unittest.TestCase):
    def test_dec_profile(self):
        env = dict(os.environ, SV_MESHY_BATCH='dec', PYTHONUTF8='1')
        r = subprocess.run([os.environ.get('SV_PY', sys.executable), '-c', DEC_CHILD], cwd=str(Path(__file__).parent), env=env, capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), 'OK', r.stdout + r.stderr)

if __name__ == '__main__':
    unittest.main()
