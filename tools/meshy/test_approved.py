"""Offline tests of the approved batches (28 Nov 2026): 22 animals (880 credits) and 14 regional people (630), one journal,
cap 1510, 150 credits kept. Fake transports only; no Meshy request is ever made."""
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch
import run_batch as b
import remesh_once
import rig_once

ANIMALS = list(b.ANIMAL_BATCH)
PEOPLE = list(b.PEOPLE_BATCH)
ENV = {'MESHY_API_KEY': 'offline-test-only'}

def account(**over):
    now = datetime.now(timezone.utc)
    acc = dict(verifiedAt=now.isoformat(), apiCreditBalanceConfirmed=True, batchStartingAPIBalance=1674,
        approvedAnimalBatch=dict(assets=ANIMALS, cap=880, approvedAt=(now-timedelta(hours=1)).isoformat(), balanceAtApproval=1674),
        approvedPeopleBatch=dict(assets=PEOPLE, cap=630, approvedAt=(now-timedelta(hours=1)).isoformat(), balanceAtApproval=1674))
    acc.update(over)
    return acc

class ApprovedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.path = self.root/'jobs.sqlite3'
        self.db = b.journal(self.path)
        b.claim_approved_journal(self.db)
        self.calls = []
    def tearDown(self):
        self.db.close(); self.temp.cleanup()
    def send(self, *a):
        self.calls.append(a); return {'result': 'task-%d' % len(self.calls)}
    def submit(self, asset, acc=None, transport=None):
        with patch.object(b, 'payload_for', return_value={'fixture': asset}):
            return b.submit(self.db, b.spec_for(asset, 'approved'), acc or account(), transport or self.send)
    def cost_row(self, asset, cost, state='SUCCEEDED'):
        self.db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,NULL)', (asset, cost, 'h', state, 't-'+asset)); self.db.commit()

    # --- scope: exactly the approved assets
    def test_scope_is_exactly_36_assets_in_order(self):
        self.assertEqual((len(ANIMALS), len(PEOPLE), len(b.APPROVED_BATCH)), (22, 14, 36))
        self.assertEqual(b.APPROVED_BATCH, tuple(ANIMALS+PEOPLE))
        self.assertEqual(ANIMALS[:7], ['r088', 'r089', 'r090', 'r092', 'r093', 'r096', 'r097'])
        for asset in b.APPROVED_BATCH:
            spec = b.spec_for(asset, 'approved')
            self.assertEqual(spec['parameters'], b.BODY_PARAMETERS)
            self.assertEqual(spec['plannedCredits'], 30)
            self.assertEqual(spec['totalCredits'], 40 if asset in ANIMALS else 45)
            self.assertEqual(spec['rigging'], asset in PEOPLE)
            self.assertEqual(len(b.payload_for(spec)['image_urls']), 3)   # real files, real hashes
            self.assertEqual(spec['inputImages'][0]['view'], 'front')
        self.assertEqual(sum(b.KIND_COST[b.kind_of(a)] for a in b.APPROVED_BATCH), 1510)

    def test_refuses_assets_outside_the_list(self):
        for asset in ('cow', 'duck', 'cockatoo', 'dingo', 'r045', 'r091', 'r042', 'clara', 'puppy'):
            with self.assertRaises(ValueError, msg=asset): b.spec_for(asset, 'approved')
        with self.assertRaises(ValueError): b.spec_for('r088', 'other')

    def test_unscoped_spec_for_is_unchanged(self):
        for asset in ANIMALS[:7]+PEOPLE:   # regional jobs exist for this scope only
            with self.assertRaises(ValueError): b.spec_for(asset)
        self.assertEqual(b.spec_for('pig')['parameters']['ai_model'], 'meshy-6-lite')      # the old plan is untouched
        self.assertEqual(b.spec_for('sheep')['tierOverride'], 'meshy-7.1')

    def test_changed_view_hash_is_refused(self):
        spec = json.loads((b.APPROVED_SPECS/'r088.json').read_text(encoding='utf-8'))
        spec['inputImages'][1]['sha256'] = '0'*64
        (self.root/'r088.json').write_text(json.dumps(spec), encoding='utf-8')
        with patch.object(b, 'APPROVED_SPECS', self.root), self.assertRaises(ValueError):
            b.approved_spec('r088')

    # --- the private account record
    def test_refuses_without_the_approval_blocks(self):
        for name, asset in (('approvedAnimalBatch', 'r088'), ('approvedPeopleBatch', 'r040')):
            acc = account(); del acc[name]
            with self.assertRaisesRegex(ValueError, name):
                self.submit(asset, acc)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0], 0)

    def test_refuses_stale_or_incomplete_account(self):
        stale = account(verifiedAt=(datetime.now(timezone.utc)-timedelta(hours=25)).isoformat())
        with self.assertRaisesRegex(ValueError, '24 hours'): self.submit('r088', stale)
        with self.assertRaises(ValueError): self.submit('r088', account(apiCreditBalanceConfirmed=False))
        bad_assets = account(); bad_assets['approvedAnimalBatch']['assets'] = ANIMALS[:-1]
        with self.assertRaises(ValueError): self.submit('r088', bad_assets)
        extra = account(); extra['approvedAnimalBatch']['assets'] = ANIMALS[:-1]+['cow']
        with self.assertRaises(ValueError): self.submit('r088', extra)
        for kind, name in b.KIND_BLOCK.items():
            wrong = account(); wrong[name]['cap'] = b.KIND_CAP[kind]+10
            with self.assertRaises(ValueError): self.submit(ANIMALS[0] if kind == 'animal' else PEOPLE[0], wrong)
        low = account(); low['approvedAnimalBatch']['balanceAtApproval'] = 1000
        with self.assertRaises(ValueError): self.submit('r088', low)
        future = account(); future['approvedAnimalBatch']['approvedAt'] = (datetime.now(timezone.utc)+timedelta(days=1)).isoformat()
        with self.assertRaises(ValueError): self.submit('r088', future)
        self.assertEqual(self.calls, [])

    # --- credits
    def test_combined_cap_is_1510_and_animals_stop_at_880(self):
        self.cost_row('r088', 40*21)                            # stands for 21 animals (840)
        self.submit('crane')                                    # 870 <= 880
        self.assertEqual(b.kind_spent(self.db, 'animal'), 870)
        with self.assertRaisesRegex(ValueError, 'cap'):         # 870 + 30 > 880
            self.submit('bull')
        self.assertEqual(len(self.calls), 1)

    def test_people_stop_at_630(self):
        self.cost_row('r040', 595)                              # people so far: 595
        self.submit('r073')                                     # 625 <= 630
        with self.assertRaisesRegex(ValueError, 'cap'):         # 625 + 30 > 630
            self.submit('r068')
        self.assertEqual(len(self.calls), 1)

    def test_journal_cap_follows_the_approved_blocks(self):
        self.assertEqual(b.approved_limits(account(), 'r088')[0], 1510)
        only = account(); del only['approvedPeopleBatch']
        self.assertEqual(b.approved_limits(only, 'r088')[0], 880)
        with self.assertRaises(ValueError): self.submit('r040', only)

    def test_balance_floor_of_150_credits(self):
        acc = account(); acc['approvedPeopleBatch']['balanceAtApproval'] = 780   # the lowest balance counts: 780 - (used + next) >= 150
        self.cost_row('r088', 600)
        self.submit('r040', acc)                                # 780 - 630 = 150: allowed
        self.assertEqual(len(self.calls), 1)
        self.db.execute("UPDATE jobs SET cost=610 WHERE asset='r088'"); self.db.commit()
        with self.assertRaisesRegex(ValueError, '150'):         # 780 - (610+30+30) = 110
            self.submit('r041', acc)
        self.assertEqual(len(self.calls), 1)

    def test_ten_credit_reserve_still_applies(self):
        acc = account(batchStartingAPIBalance=895)
        self.cost_row('r088', 860)
        with self.assertRaisesRegex(ValueError, 'reserve|cap'): self.submit('r089', acc)
        self.assertEqual(self.calls, [])

    # --- idempotency and failures
    def test_second_submit_of_an_asset_is_refused(self):
        self.submit('r088')
        with self.assertRaises(ValueError): self.submit('r088')
        self.assertEqual(len(self.calls), 1)

    def test_transport_failure_leaves_ambiguous_row_and_blocks(self):
        def lost(*a): raise TimeoutError('response lost')
        with self.assertRaises(TimeoutError): self.submit('r088', transport=lost)
        self.assertEqual(self.db.execute('SELECT state,cost FROM jobs').fetchone(), ('ambiguous', 30))
        with self.assertRaises(ValueError): self.submit('r088')
        with self.assertRaises(ValueError): self.submit('r089')      # nothing else until it is reconciled
        self.assertEqual(self.calls, [])

    def test_bad_response_is_ambiguous(self):
        with self.assertRaises(ValueError): self.submit('chicken', transport=lambda *a: {'unexpected': 1})
        self.assertEqual(self.db.execute('SELECT state FROM jobs').fetchone()[0], 'ambiguous')

    def test_journals_are_kept_apart(self):
        self.submit('r088')
        # the unscoped runner refuses the approved journal ...
        old = dict(verifiedAt=datetime.now(timezone.utc).isoformat(), apiCreditBalanceConfirmed=True, creditCap=120,
            batchStartingAPIBalance=500, approvedTierOverrides=['sheep'])
        with self.assertRaisesRegex(ValueError, 'approved'): b.submit(self.db, b.spec_for('sheep'), old, self.send)
        # ... and the approved scope refuses a journal that already holds other jobs
        other = b.journal(self.root/'other.sqlite3')
        other.execute("INSERT INTO jobs VALUES ('cow',30,'h','SUCCEEDED','t',NULL)"); other.commit()
        with patch.object(b, 'payload_for', return_value={}), self.assertRaisesRegex(ValueError, 'own new journal'):
            b.submit(other, b.spec_for('r089', 'approved'), account(), self.send)
        other.close()

    # --- the remesh and rig steps
    def run_tool(self, module, *argv):
        full = [module.__name__+'.py', *argv, '--journal', str(self.path), '--account', str(self.root/'account.json')]
        (self.root/'account.json').write_text(json.dumps(account()))
        with patch.dict('os.environ', ENV), patch.object(sys, 'argv', full), patch.object(module, 'api', side_effect=self.send) as send:
            try:
                module.main(); return send, 0
            except SystemExit as e:
                return send, e.code

    def test_animal_chain_and_person_chain(self):
        # animal: model -> 30k -> 9k from the 30k task, no rig
        self.submit('sheep'); self.db.execute("UPDATE jobs SET state='SUCCEEDED', task_id='model-sheep' WHERE asset='sheep'"); self.db.commit()
        send, code = self.run_tool(remesh_once, 'submit', '--scope', 'approved', '--source-asset', 'sheep', '--polycount', '30000', '--approved')
        self.assertEqual(code, 0); self.assertEqual(send.call_args.args[2]['input_task_id'], 'model-sheep')
        send, code = self.run_tool(remesh_once, 'submit', '--scope', 'approved', '--source-asset', 'sheep@9000', '--polycount', '9000', '--approved')
        self.assertEqual(code, 1); send.assert_not_called()                  # the 30k has not succeeded yet
        self.db.execute("UPDATE remesh SET state='SUCCEEDED', task_id='thirty-sheep' WHERE source='sheep'"); self.db.commit()
        send, code = self.run_tool(remesh_once, 'submit', '--scope', 'approved', '--source-asset', 'sheep@9000', '--polycount', '9000', '--approved')
        self.assertEqual(code, 0); self.assertEqual(send.call_args.args[2]['input_task_id'], 'thirty-sheep')
        send, code = self.run_tool(rig_once, 'submit', '--scope', 'approved', '--source-asset', 'sheep', '--height', '1.25', '--approved')
        self.assertEqual(code, 1); send.assert_not_called()                  # animals are never rigged
        # person: model -> 30k -> 9k from the MODEL task (as regional_pilot.py) -> rig of the 30k task at 1.25
        self.submit('r040'); self.db.execute("UPDATE jobs SET state='SUCCEEDED', task_id='model-r040' WHERE asset='r040'"); self.db.commit()
        send, code = self.run_tool(remesh_once, 'submit', '--scope', 'approved', '--source-asset', 'r040', '--polycount', '30000', '--approved')
        self.assertEqual(code, 0)
        send, code = self.run_tool(remesh_once, 'submit', '--scope', 'approved', '--source-asset', 'r040@9000', '--polycount', '9000', '--approved')
        self.assertEqual(code, 0); self.assertEqual(send.call_args.args[2]['input_task_id'], 'model-r040')
        send, code = self.run_tool(rig_once, 'submit', '--scope', 'approved', '--source-asset', 'r040', '--height', '1.25', '--approved')
        self.assertEqual(code, 1); send.assert_not_called()                  # the 30k remesh has not succeeded
        self.db.execute("UPDATE remesh SET state='SUCCEEDED', task_id='thirty-r040' WHERE source='r040'"); self.db.commit()
        send, code = self.run_tool(rig_once, 'submit', '--scope', 'approved', '--source-asset', 'r040', '--height', '2', '--approved')
        self.assertEqual(code, 1); send.assert_not_called()                  # only the pilot's height
        send, code = self.run_tool(rig_once, 'submit', '--scope', 'approved', '--source-asset', 'r040', '--height', '1.25', '--approved')
        self.assertEqual(code, 0); self.assertEqual(send.call_args.args[2], {'input_task_id': 'thirty-r040', 'height_meters': 1.25})
        send, code = self.run_tool(rig_once, 'submit', '--scope', 'approved', '--source-asset', 'r040', '--height', '1.25', '--approved')
        self.assertEqual(code, 1); send.assert_not_called()                  # never rigged twice
        self.assertEqual(b.kind_spent(self.db, 'person'), 30+5+5+5)
        self.assertEqual(b.kind_spent(self.db, 'animal'), 30+5+5)
        # the unscoped remesh and rig tools refuse this journal
        send, code = self.run_tool(remesh_once, 'submit', '--source-asset', 'pig', '--approved'); self.assertEqual(code, 1); send.assert_not_called()
        send, code = self.run_tool(rig_once, 'submit', '--source-asset', 'r040', '--approved'); self.assertEqual(code, 1); send.assert_not_called()

    # --- offline plan
    def test_plan_makes_no_network_call(self):
        def refuse(*a, **k): raise AssertionError('network call')
        with patch.object(socket.socket, 'connect', refuse), patch.object(socket, 'getaddrinfo', refuse), \
             patch('urllib.request.OpenerDirector.open', refuse), patch.dict('os.environ', {}, clear=False):
            plan = b.approved_plan()
        self.assertEqual((plan['assets'], plan['plannedCredits'], plan['networkCalls']), (36, 1510, 0))
        self.assertEqual(plan['order'], ANIMALS+PEOPLE)
        self.assertEqual([r['credits'] for r in plan['rows']], [40]*22+[45]*14)
        self.assertEqual(plan['rows'][-1]['steps'][-1].split(' (')[0], 'rig 5')

if __name__ == '__main__':
    unittest.main()
