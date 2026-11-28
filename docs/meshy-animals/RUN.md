# Approved Meshy batches: 22 animals and 14 people (28 Nov 2026)

Owner pop-ups, 28 Nov 2026: **22 animals, 880 credits** and **14 regional people, 630 credits**; 1510 in total, all Meshy 7.1.
One new journal and one runner for both. Animals first, then people. The tooling is offline until you run the script;
nothing in this branch has made a paid call.

| Kind | Assets | Per asset | Steps |
|---|---|---|---|
| Animal (40) | r088 r089 r090 r092 r093 r096 r097, chicken sheep pig buffalo bull, bear unicorn koala emu platypus elephant penguin turtle peacock crane | 40 | model 30, 30k remesh 5, 9k remesh 5 chained from the 30k remesh. No rig |
| Person (45) | r040 r041 r044 r048 r049 r052 r056 r060 r061 r065 r068 r069 r072 r073 | 45 | model 30, 30k remesh 5, 9k remesh 5 made from the model task, rig 5 of the 30k remesh at height 1.25 |

The person steps are copied from `regional_pilot.py` (branch `meshy-regional-cloud`): its 9k remesh is `remesh_once.py submit
--source-asset <id>@9000 --polycount 9000`, which sends the model task (not the 30k task) as `input_task_id`; its rig is
`rig_once.py submit --source-asset <id> --height 1.25`, which sends the 30k remesh task. Animals chain the 9k from the 30k, as the cow.
Job specifications: `docs/meshy-animals/job-specifications/<asset>.json` (36 files; the older specs in
`docs/meshy-production-20261107` and `docs/meshy-regional-40-100` are unchanged). Views sent: the reviewed viewCrops, front first
(front, left-side, back for all 36).

## 1. Private account JSON (you fill it in; `D:\WorkSpace\meshy\private\meshy-account.json`)

```json
{
  "verifiedAt": "2026-11-28T10:00:00+11:00",
  "apiCreditBalanceConfirmed": true,
  "batchStartingAPIBalance": 1674,
  "approvedAnimalBatch": { "assets": ["r088","r089","r090","r092","r093","r096","r097","chicken","sheep","pig","buffalo","bull","bear","unicorn","koala","emu","platypus","elephant","penguin","turtle","peacock","crane"],
                           "cap": 880, "approvedAt": "2026-11-28T09:30:00+11:00", "balanceAtApproval": 1674 },
  "approvedPeopleBatch": { "assets": ["r040","r041","r044","r048","r049","r052","r056","r060","r061","r065","r068","r069","r072","r073"],
                           "cap": 630, "approvedAt": "2026-11-28T09:35:00+11:00", "balanceAtApproval": 1674 }
}
```

`verifiedAt` must be within 24 hours of each submit (refresh it the day you run). An asset list must be exactly the approved one,
`cap` exactly 880 / 630. A person is refused without `approvedPeopleBatch`, an animal without `approvedAnimalBatch`; with only
the animal block the journal cap is 880, with both 1510. The old fields (`approvedTierOverrides`, `creditCap`, ...) are not used.
`-StartBalance` must equal `batchStartingAPIBalance`.

## 2. Look first (offline, no key, no network)

```powershell
cd D:\WorkSpace\sv-meshy-animals
$py = 'C:\Users\nguye\tools\blender-4.2.23-windows-x64\4.2\python\bin\python.exe'
$env:PYTHONUTF8 = '1'
& $py tools\meshy\run_batch.py plan --scope approved          # 36 assets, 1510 credits, order, checks, payload hashes
& $py tools\meshy\run_batch.py check --scope approved --asset r088     # one job's views and payload hash
& $py tools\meshy\run_batch.py status --scope approved --journal D:\WorkSpace\meshy\private\meshy-animals-jobs.sqlite3 --raw-root D:\WorkSpace\meshy\raw-models
```

## 3. Run (PowerShell 5.1; the key is read from the `MESHY_API_KEY` user variable only)

```powershell
cd D:\WorkSpace\sv-meshy-animals
powershell -ExecutionPolicy Bypass -File tools\meshy\animals_batch.ps1 -StartBalance 1674            # all 36 in order
powershell -ExecutionPolicy Bypass -File tools\meshy\animals_batch.ps1 -StartBalance 1674 -Assets r088,r089   # only some, still in order
```

Defaults: `-Cap 1510`, `-Journal D:\WorkSpace\meshy\private\meshy-animals-jobs.sqlite3` (a NEW file; use no other journal),
`-Account D:\WorkSpace\meshy\private\meshy-account.json`, `-Raw D:\WorkSpace\meshy\raw-models`,
`-LogFile D:\WorkSpace\meshy\private\animals-batch.log`. Raw files: `raw\R\r088.glb`, `raw\E|F|B\<asset>.glb`, `raw\remesh\<asset>.glb`,
`raw\remesh\<asset>-9000.glb`, and for people `raw\rigged\<asset>.glb`.

Safety (every paid step is one POST, reserved in the journal first, never retried):
- before each step the script reads the live balance (`GET /balance`) and stops if `spent + step > Cap` (spent = start balance minus live balance) or if the live balance after the step would be below 150;
- the python side re-checks from the journal: journal total within the approved caps (880 animals, 630 people, 1510 together), balance minus 10, and `balanceAtApproval - (used + next) >= 150` (the lowest `balanceAtApproval` of the two blocks counts);
- an asset is made once; a journal holding other jobs is refused, and the unscoped runners refuse this journal;
- input image hashes are checked; stops at the first error; the key is never printed or logged.

## 4. When a step is `ambiguous`

A row is `ambiguous` if the POST failed, timed out, or answered something unexpected. The credits stay reserved and nothing else runs.
1. Do **not** run the script again hoping it will resubmit: it will not, and it stops.
2. Open the Meshy dashboard (the task list of the account) and look for a task made just then for that asset (model, remesh or rigging).
3. Found a task: tell the chat which asset and step, with the task id. For a model job, `run_batch.py attach --asset <id> --task-id <id> --confirmed-task-matches --journal J` fills the id in; for a remesh or rig, an owner-approved edit of the journal row (`task_id`, state `submitted`) is needed. Then run the script again: it polls and downloads.
4. No task found: the POST never arrived. The reservation is still counted; the owner decides in the chat whether to clear that one row. Never delete a row without the owner.

A `FAILED` or `CANCELED` task also stops the run and counts as spent; reconcile it the same way.

## 5. Resume

Run the same command again (same `-StartBalance`). The script reads `run_batch.py status`, skips every step already in the journal, keeps polling a
submitted task, downloads missing raw files, and carries on with the next step. A raw file that exists with no matching job stops the run before any payment (move it away).

## Tests

```powershell
cd D:\WorkSpace\sv-meshy-animals\tools\meshy
$env:PYTHONUTF8 = '1'
& $py -m unittest test_approved test_batch test_farm
```
