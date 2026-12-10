"""Meshy batch submission with a durable no-duplicate journal. Never retries POST.

Defaults to an offline summary. Paid submission requires an explicit subcommand,
a secure MESHY_API_KEY binding and recent account verification metadata.
Journal and account files belong outside the repository. See BATCH-RUNNER.md.
"""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import struct
import uuid
from urllib.parse import urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'docs/meshy-production-20261107'
ENDPOINT = 'https://api.meshy.ai/openapi/v1/multi-image-to-3d'

FARM_ASSETS = ('cow', 'sheep', 'chicken')

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError('API redirect refused')

def api(method, suffix, payload=None):
    key = os.environ.get('MESHY_API_KEY')
    if not key:
        raise ValueError('Bind MESHY_API_KEY securely in environment settings')
    assert not suffix or re.fullmatch(r'/[A-Za-z0-9-]+', suffix)
    data = None if payload is None else json.dumps(payload).encode()
    request = Request(ENDPOINT+suffix, data=data, method=method,
        headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    with build_opener(NoRedirect).open(request, timeout=60) as response:
        return json.load(response)

BODY = ROOT/'docs/friends-body-sheets-20261108'
BODY_PARAMETERS = {'ai_model':'meshy-7.1','geometry_resolution':'standard','should_texture':True,'texture_resolution':'2k',
    'enable_pbr':False,'pose_mode':'','target_formats':['glb'],'image_enhancement':False}

def body_spec(spec):
    """(8 Nov 2026, owner: friends as a Meshy body + clothes made in the game) a body job (assetId '<friend>-body') sends
    views cut from that friend's body sheet (tools/meshy/crop_body_sheets.py), checked against their recorded hashes:
    an ordered subset of the sheet's views starting with the front, the reviewed model tier, 30 credits."""
    # (the T-shirt pack's views are in its MANIFEST; a later pack's chosen colour in its own SELECTION.json, e.g. the grey
    # swim kit: <friend>-swim, docs/friends-swim-sheets-20261108)
    pack = spec.get('bodyPack', 'docs/friends-body-sheets-20261108')
    if pack not in ('docs/friends-body-sheets-20261108', 'docs/friends-swim-sheets-20261108'):
        raise ValueError('Unknown body-sheet pack')
    suffix = '-body' if pack.endswith('body-sheets-20261108') else '-swim'
    man = json.loads(((ROOT/pack)/('MANIFEST.json' if suffix == '-body' else 'SELECTION.json')).read_text(encoding='utf-8'))
    friend = spec['bodyOf']; a = next((x for x in man['assets'] if x['id']==friend), None)
    if a is None or spec['assetId'] != friend+suffix:
        raise ValueError('A body job must be <friend>-body or <friend>-swim for a friend in its pack')
    if suffix == '-swim' and hashlib.sha256((ROOT/pack/a['image']).read_bytes()).hexdigest() != a['imageSHA256']:
        raise ValueError('The chosen swim sheet changed since it was selected')
    reviewed = [(pack+'/'+c['path'], c['sha256']) for c in a.get('viewCrops', [])]
    inputs = [(i['localPath'], i['sha256']) for i in spec['inputImages']]
    if not reviewed or len(inputs) < 2 or not all(x in reviewed for x in inputs) or inputs != [r for r in reviewed if r in inputs] or inputs[0] != reviewed[0]:
        raise ValueError('Body job inputs differ from the recorded body-sheet views')
    if spec['parameters'] != BODY_PARAMETERS or spec['plannedCredits'] != 30 or not spec.get('bodyReason'):
        raise ValueError('Body job parameters, budget or reason differ from the reviewed plan')
    return spec

# Owner, 28 Nov 2026 (pop-ups): two approved batches through Meshy 7.1, one journal, run animals first then people.
#   animals: 22 assets, 880 credits, 40 each (model 30 + 30k remesh 5 + 9k remesh chained from the 30k 5, no rig)
#   people:  14 regional persons, 630 credits, 45 each (model 30 + 30k remesh 5 + 9k remesh 5 + Auto-Rigging 5), as regional_pilot.py did r045
ANIMAL_REGIONAL = ('r088', 'r089', 'r090', 'r092', 'r093', 'r096', 'r097')
ANIMAL_FARM = ('chicken', 'sheep', 'pig', 'buffalo', 'bull')
ANIMAL_WILD = ('bear', 'unicorn', 'koala', 'emu', 'platypus', 'elephant', 'penguin', 'turtle', 'peacock', 'crane')
ANIMAL_BATCH = ANIMAL_REGIONAL + ANIMAL_FARM + ANIMAL_WILD     # the run order
PEOPLE_BATCH = ('r040', 'r041', 'r044', 'r048', 'r049', 'r052', 'r056', 'r060', 'r061', 'r065', 'r068', 'r069', 'r072', 'r073')
# Owner, 28 Nov 2026 (pop-up, 164 credits left): a second, separate batch of 4 regional animals, 160 credits, new journal, no
# 10-credit reserve and nothing kept. Selected with the environment variable SV_MESHY_BATCH=extra (animals_batch.ps1 -Batch extra);
# without it every constant below is the first batch, unchanged.
EXTRA = os.environ.get('SV_MESHY_BATCH') == 'extra'
# Owner, 10 Dec 2026 ("làm meshy cho tất cả còn lại"): the third batch, every regional asset still unmade: 2 animals (80) and
# 28 people (1260), 1340 credits, own journal, 150 kept and the 10-credit reserve. SV_MESHY_BATCH=dec (animals_batch.ps1 -Batch dec).
DEC = os.environ.get('SV_MESHY_BATCH') == 'dec'
if EXTRA:
    ANIMAL_BATCH = ('r091', 'r094', 'r095', 'r100')             # cockatoo, dingo, duck, kingfisher
    PEOPLE_BATCH = ()
if DEC:
    ANIMAL_BATCH = ('r098', 'r099')                             # Sa Pa pony, douc langur
    PEOPLE_BATCH = ('r042', 'r043', 'r046', 'r047', 'r051', 'r053', 'r054', 'r055', 'r058', 'r059', 'r062', 'r063', 'r066', 'r067',
                    'r070', 'r071', 'r075', 'r076', 'r077', 'r078', 'r079', 'r080', 'r081', 'r082', 'r083', 'r085', 'r086', 'r087')
APPROVED_BATCH = ANIMAL_BATCH + PEOPLE_BATCH                   # animals first, then people
KIND_ASSETS = {'animal': ANIMAL_BATCH, 'person': PEOPLE_BATCH}
KIND_CAP = {'animal': 160 if EXTRA else 80 if DEC else 880, 'person': 0 if EXTRA else 1260 if DEC else 630}
KIND_COST = {'animal': 40, 'person': 45}
KIND_BLOCK = {'animal': 'approvedAnimalBatch', 'person': 'approvedPeopleBatch'}
KIND_GROUP = {'animal': None, 'person': 'B'}
COMBINED_CAP = 160 if EXTRA else 1340 if DEC else 1510
APPROVED_FLOOR = 0 if EXTRA else 150      # credits that must stay in the account: balanceAtApproval - (used + next) >= floor
APPROVED_RESERVE = 0 if EXTRA else 10     # balance - reserve >= used + next
APPROVED_SCOPE = 'approved-extra' if EXTRA else 'approved-dec' if DEC else 'approved-1510'
RIG_HEIGHT = 1.25             # regional_pilot.py rigged every pilot person at --height 1.25
APPROVED_SPECS = ROOT/'docs/meshy-animals/job-specifications'
APPROVED_REGIONAL_ROOT = ROOT/'docs/meshy-regional-40-100'

def kind_of(asset):
    return 'animal' if asset in ANIMAL_BATCH else 'person' if asset in PEOPLE_BATCH else None

def approved_spec(asset):
    """The approved batches only (assetId in APPROVED_BATCH, docs/meshy-animals/job-specifications/<asset>.json): the reviewed
    views of the asset's own manifest (an ordered subset starting with the front, hashes checked), meshy-7.1, 30 credits."""
    kind = kind_of(asset)
    if kind is None:
        raise ValueError('Asset is outside the approved batches')
    spec = json.loads((APPROVED_SPECS/(asset+'.json')).read_text(encoding='utf-8'))
    if spec.get('assetId') != asset or spec.get('approvedBatch') != kind or 'tierOverride' in spec:
        raise ValueError('Job specification is not marked for the approved batch of this asset')
    if asset.startswith('r'):
        man = json.loads((APPROVED_REGIONAL_ROOT/'ASSET-MANIFEST.json').read_text(encoding='utf-8'))
        a = next((x for x in man['assets'] if x['id'] == spec.get('regionalOf')), None)
        want = 'animal' if kind == 'animal' else 'humanoid'
        if a is None or asset != 'r%03d' % a['number'] or a.get('kind') != want or spec.get('group') != ('R' if kind == 'animal' else 'B'):
            raise ValueError('A regional job must be r<nnn> for an animal or person of the regional manifest in its approved batch')
    else:
        man = json.loads((OUT/'ASSET-MANIFEST.json').read_text(encoding='utf-8'))
        a = next((x for x in man['assets'] if x['id'] == asset), None)
        if a is None or a['group'] != ('E' if asset in ANIMAL_FARM else 'F') or spec.get('group') != a['group']:
            raise ValueError('A farm or wild animal job must match its reviewed asset and group')
    reviewed = [(c['path'], c['sha256']) for c in a.get('viewCrops', [])]
    inputs = [(i['localPath'], i['sha256']) for i in spec['inputImages']]
    if a.get('reviewStatus') != 'technical_pass' or len(inputs) < 2 or inputs != [r for r in reviewed if r in inputs] or inputs[0] != reviewed[0]:
        raise ValueError('Job inputs differ from the reviewed views')
    if spec['parameters'] != BODY_PARAMETERS or spec['plannedCredits'] != 30 or spec.get('totalCredits') != KIND_COST[kind] or spec.get('rigging') is not (kind == 'person'):
        raise ValueError('Job parameters, budget or rigging differ from the approved plan')
    return spec

def spec_for(asset, scope=None):
    if scope == 'approved':
        return approved_spec(asset)
    if scope is not None:
        raise ValueError('Unknown scope')
    paths = list((OUT/'job-specifications').glob(f'*-{asset}.json'))
    if len(paths) != 1:
        raise ValueError('Unknown or ambiguous asset')
    spec = json.loads(paths[0].read_text())
    if spec.get('bodyOf'):
        return body_spec(spec)
    manifest = json.loads((OUT/'ASSET-MANIFEST.json').read_text())
    if len(manifest['assets'])!=43 or not all(a['reviewStatus']=='technical_pass' and len(a.get('viewCrops',[]))==len(a['views']) for a in manifest['assets']):
        raise ValueError('Finish technical review and cropping for all 43 original assets first')
    # (7 Nov 2026) an owner-approved revision of a reviewed asset (its own asset ID, e.g. clara-r2): the same reviewed
    # views, a subset of them in their reviewed order, e.g. leaving out a view that disagrees with the others
    base_id = spec.get('revisionOf') or asset
    if spec.get('revisionOf') and not spec.get('revisionReason'):
        raise ValueError('A revision must record its reason')
    expected = next(a for a in manifest['assets'] if a['id']==base_id)
    parameters = {'ai_model':'meshy-7.1' if expected['group'] in 'ABCD' else 'meshy-6-lite',
        'geometry_resolution':'standard','should_texture':True,'texture_resolution':'2k',
        'enable_pbr':False,'pose_mode':'','target_formats':['glb']}
    # Owner, 13 Nov 2026 AEDT: three farm trials, 120 credits including two remeshes each.
    override = spec.get('tierOverride')
    credits = expected['plannedCredits']
    if override is not None:
        if asset not in FARM_ASSETS or expected['group'] != 'E' or override != 'meshy-7.1' or not spec.get('approval'):
            raise ValueError('Unapproved tier override scope or missing approval reason')
        parameters['ai_model'] = override
        credits = 30
    if parameters['ai_model']=='meshy-7.1':
        parameters['image_enhancement']=False
    if spec['assetId']!=asset or spec['parameters']!=parameters or spec['plannedCredits']!=credits or spec['group']!=expected['group']:
        raise ValueError('Job parameters differ from reviewed model tier and budget')
    inputs = [(i['localPath'],i['sha256']) for i in spec['inputImages']]
    reviewed = [(i['path'],i['sha256']) for i in expected['viewCrops']]
    if spec.get('revisionOf'):
        same = len(inputs)>=2 and all(x in reviewed for x in inputs) and inputs==[r for r in reviewed if r in inputs] and inputs[0]==reviewed[0]
    else:
        same = inputs==reviewed
    if expected['reviewStatus']!='technical_pass' or not same:
        raise ValueError('Job inputs differ from reviewed views')
    return spec

def payload_for(spec):
    payload = dict(spec['parameters'])
    urls = []
    base = (ROOT/spec.get('bodyPack', 'docs/friends-body-sheets-20261108')) if spec.get('bodyOf') else OUT   # (a body job's views are repository paths in its pack)
    images_root = ROOT if spec.get('bodyOf') else OUT
    if spec.get('approvedBatch') and spec.get('regionalOf'):   # (a regional job's views are in the regional folder)
        base = images_root = APPROVED_REGIONAL_ROOT
    for image in spec['inputImages']:
        path = (images_root/image['localPath']).resolve()
        if not path.is_relative_to(base) or not path.is_file():
            raise ValueError('Invalid local image')
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != image['sha256']:
            raise ValueError('Input image changed since review')
        urls.append('data:image/png;base64,'+base64.b64encode(data).decode())
    if len(urls) not in (2,3):
        raise ValueError('Unexpected view count')
    payload['image_urls'] = urls
    return payload

def journal(path):
    path = Path(path).resolve()
    if path.is_relative_to(ROOT):
        raise ValueError('Keep the live journal outside the repository')
    db = sqlite3.connect(path, timeout=10)
    db.execute('PRAGMA synchronous=FULL')
    db.execute('CREATE TABLE IF NOT EXISTS jobs (asset TEXT PRIMARY KEY, cost INTEGER NOT NULL, payload_hash TEXT NOT NULL, state TEXT NOT NULL, task_id TEXT UNIQUE, result TEXT)')
    db.commit()
    return db

def has_table(db, name):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None

def journal_scope(db):
    if not has_table(db, 'meta'):
        return None
    row = db.execute("SELECT value FROM meta WHERE key='scope'").fetchone()
    return row[0] if row else None

def claim_approved_journal(db):
    """Both approved batches count their credits over one journal of their own: a journal that already holds other jobs is refused."""
    db.execute('CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
    scope = journal_scope(db)
    if scope == APPROVED_SCOPE:
        return
    others = sum(db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('jobs', 'remesh', 'rigging') if has_table(db, t))
    if scope is not None or others:
        raise ValueError('The approved batches need their own new journal')
    with db:
        db.execute("INSERT INTO meta VALUES ('scope',?)", (APPROVED_SCOPE,))

def refuse_approved_journal(db):
    if str(journal_scope(db)).startswith('approved-'):
        raise ValueError('This journal belongs to the approved batches: use --scope approved')

def reserved_cost(db):
    total = 0
    for table in ('jobs', 'remesh', 'rigging'):
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
            total += db.execute('SELECT COALESCE(SUM(cost),0) FROM '+table).fetchone()[0]
            if db.execute("SELECT 1 FROM "+table+" WHERE state IN ('ambiguous','FAILED','CANCELED','CANCELLED')").fetchone():
                raise ValueError('Stop and reconcile ambiguous or failed jobs before continuing')
    return total

def check_floor(used_with_next, floor):
    """floor = (balanceAtApproval, credits to keep): refuse when the account would end below the kept credits."""
    if floor is not None and floor[0]-used_with_next < floor[1]:
        raise ValueError('The account would fall below the %d credits that must stay in it' % floor[1])

def kind_spent(db, kind):
    """Credits reserved in the journal for the assets of one approved batch (model, remeshes and rig)."""
    members = KIND_ASSETS[kind]; total = 0
    for table, column in (('jobs', 'asset'), ('remesh', 'source'), ('rigging', 'source')):
        if has_table(db, table):
            total += sum(c for src, c in db.execute('SELECT %s, cost FROM %s' % (column, table)) if src.split('@')[0] in members)
    return total

def check_kind_cap(db, kind_cap, cost):
    """kind_cap = (kind, cap): the credits of that approved batch alone stay within its own cap."""
    if kind_cap is not None and kind_spent(db, kind_cap[0])+cost > kind_cap[1]:
        raise ValueError('The %s batch cap of %d credits would be exceeded' % kind_cap)

def reserve(db, asset, cost, digest, balance, cap=990, floor=None, kind_cap=None, keep=10):
    if cost not in (15,30):
        raise ValueError('Unexpected job cost')
    try:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT 1 FROM jobs WHERE asset=?',(asset,)).fetchone():
            raise ValueError('Asset already reserved/submitted; reconcile it, never repeat POST')
        if db.execute("SELECT 1 FROM jobs WHERE state='ambiguous'").fetchone():
            raise ValueError('Reconcile every ambiguous submission before continuing')
        total = reserved_cost(db)
        if total+cost > cap or total+cost > balance-keep:
            raise ValueError('Credit budget or 10-credit reserve would be exceeded')
        check_floor(total+cost, floor)
        check_kind_cap(db, kind_cap, cost)
        db.execute('INSERT INTO jobs VALUES (?,?,?,?,NULL,NULL)',(asset,cost,digest,'ambiguous'))
        db.commit()  # Persist BEFORE the network request, including crash/lost-response cases.
    except Exception:
        db.rollback()
        raise

def approved_block(account, kind):
    """account['approvedAnimalBatch' | 'approvedPeopleBatch'] = {assets, cap, approvedAt, balanceAtApproval}, validated."""
    name = KIND_BLOCK[kind]; approved = account.get(name)
    if not isinstance(approved, dict):
        raise ValueError('The owner has not approved this batch in the account record (%s)' % name)
    assets = approved.get('assets')
    if not isinstance(assets, list) or len(assets) != len(KIND_ASSETS[kind]) or sorted(assets) != sorted(KIND_ASSETS[kind]):
        raise ValueError('%s.assets must be exactly the %d approved assets' % (name, len(KIND_ASSETS[kind])))
    if approved.get('cap') != KIND_CAP[kind]:
        raise ValueError('%s.cap must be %d' % (name, KIND_CAP[kind]))
    balance = approved.get('balanceAtApproval')
    if type(balance) is not int or balance < KIND_CAP[kind]+APPROVED_FLOOR:
        raise ValueError('%s.balanceAtApproval must leave %d credits after %d' % (name, APPROVED_FLOOR, KIND_CAP[kind]))
    try:
        when = datetime.fromisoformat(str(approved.get('approvedAt')).replace('Z', '+00:00'))
    except ValueError:
        raise ValueError('%s.approvedAt must be an ISO time' % name)
    if when.tzinfo is None or when > datetime.now(timezone.utc):
        raise ValueError('%s.approvedAt must be a past ISO time with a zone' % name)
    return approved

def check_approved_account(account, spec):
    kind = kind_of(spec['assetId'])
    if kind is None:
        raise ValueError('Asset is outside the approved batches')
    approved_block(account, kind)
    start = account.get('batchStartingAPIBalance')
    if account.get('apiCreditBalanceConfirmed') is not True or type(start) is not int or start < KIND_CAP[kind]+APPROVED_RESERVE:
        raise ValueError('The approved batches require a confirmed API balance of at least %d' % (KIND_CAP[kind]+APPROVED_RESERVE))

def approved_limits(account, asset):
    """(journal cap, floor, kind cap) for reserve() and the remesh and rig reservations. The journal cap is the sum of the
    caps of the approved blocks in the account record (880, or 1510 with both); the kept balance uses the lowest balanceAtApproval."""
    blocks = []
    for kind in KIND_BLOCK:
        if account.get(KIND_BLOCK[kind]) is not None:
            blocks.append(approved_block(account, kind))
    cap = sum(b['cap'] for b in blocks)
    return cap, (min(b['balanceAtApproval'] for b in blocks), APPROVED_FLOOR), (kind_of(asset), KIND_CAP[kind_of(asset)])

def check_account(account, spec):
    stamp = datetime.fromisoformat(account['verifiedAt'].replace('Z','+00:00'))
    age = (datetime.now(timezone.utc)-stamp).total_seconds()
    if age < 0 or age > 86400:
        raise ValueError('Account verification must be within the last 24 hours')
    if spec.get('approvedBatch'):
        return check_approved_account(account, spec)
    if spec.get('tierOverride'):
        # This owner-approved trial uses the live balance GET and its own cap,
        # without claiming old web-account/private-settings checks were performed.
        if spec['assetId'] not in FARM_ASSETS or spec['assetId'] not in account.get('approvedTierOverrides', []):
            raise ValueError('Owner tier override missing from private account metadata')
        if account.get('apiCreditBalanceConfirmed') is not True or account.get('creditCap') != 120 or account.get('batchStartingAPIBalance', 0) < 130:
            raise ValueError('Farm trial requires verified balance, cap 120 and 10-credit reserve')
        return
    for key in ('sameAccountAsKey','privateAssetsConfirmed','apiCreditBalanceConfirmed','pricingConfirmed'):
        if account.get(key) is not True:
            raise ValueError('Missing verified account setting: '+key)
    if account.get('batchStartingAPIBalance',0) < 1000:
        raise ValueError('This batch needs at least 1000 verified API credits')
    if spec.get('revisionOf') and spec['assetId'] not in (account.get('approvedRevisions') or []):
        raise ValueError('The owner has not approved this revision in the account record')
    if spec.get('bodyOf') and spec['assetId'] not in (account.get('approvedBodies') or []):
        raise ValueError('The owner has not approved this body job in the account record')
    if spec['assetId'] != 'clara' and spec.get('revisionOf') != 'clara' and account.get('claraPilotAccepted') is not True:
        raise ValueError('Inspect the Clara pilot before continuing A to G')

def submit(db, spec, account, transport=api):
    check_account(account,spec)
    kind_cap = None
    if spec.get('approvedBatch'):
        claim_approved_journal(db)
        cap, floor, kind_cap = approved_limits(account, spec['assetId'])
    else:
        refuse_approved_journal(db)
        cap, floor = (120 if spec.get('tierOverride') else 990), None
    payload = payload_for(spec)
    digest = hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
    reserve(db,spec['assetId'],spec['plannedCredits'],digest,account['batchStartingAPIBalance'],cap,floor,kind_cap,APPROVED_RESERVE if spec.get('approvedBatch') else 10)
    # Any transport/parse failure deliberately leaves the row ambiguous and reserved.
    result = transport('POST','',payload)
    task = result.get('result')
    if not isinstance(task,str) or not re.fullmatch(r'[A-Za-z0-9-]+',task):
        raise ValueError('Unrecognized response; reconcile account tasks before proceeding')
    with db:
        db.execute('UPDATE jobs SET state=?,task_id=? WHERE asset=?',('submitted',task,spec['assetId']))
    return {'asset':spec['assetId'],'taskId':task,'state':'submitted'}

def download(db, asset, raw_root, scope=None):
    destination = Path(raw_root).resolve()
    if destination.is_relative_to(ROOT):
        raise ValueError('Keep raw Meshy models outside the game repository')
    row = db.execute('SELECT state,result FROM jobs WHERE asset=?',(asset,)).fetchone()
    if not row or row[0] != 'SUCCEEDED':
        raise ValueError('Poll a successful task before downloading')
    url = json.loads(row[1])['model_urls']['glb']
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname != 'assets.meshy.ai' or parsed.port not in (None,443) or parsed.username:
        raise ValueError('Unrecognized asset host; verify official download host first')
    spec = spec_for(asset, scope)
    target = destination/spec['group']/(asset+'.glb')
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():
        raise ValueError('Raw download exists; preserve it and inspect before replacing')
    temporary = target.with_suffix('.'+uuid.uuid4().hex+'.partial')
    try:
        # No Authorization header is sent to the asset download host.
        with build_opener(NoRedirect).open(url,timeout=60) as response, temporary.open('xb') as stream:
            size = 0
            while chunk := response.read(1024*1024):
                size += len(chunk)
                if size > 256*1024*1024:
                    raise ValueError('Raw model exceeds 256 MB download limit')
                stream.write(chunk)
        with temporary.open('rb') as stream:
            header = stream.read(12)
        if len(header)!=12 or struct.unpack('<4sII',header)!=(b'glTF',2,size):
            raise ValueError('Downloaded file is not a complete GLB v2')
        os.link(temporary,target)  # Atomic publish, refusing to overwrite an existing raw asset.
    finally:
        temporary.unlink(missing_ok=True)
    return {'asset':asset,'rawPath':str(target),'bytes':size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}

def approved_plan():
    """Offline plan of the approved batches: every spec and payload is built and hash-checked, nothing is sent."""
    rows = []
    for n, asset in enumerate(APPROVED_BATCH, 1):
        spec = spec_for(asset, 'approved'); payload = payload_for(spec); kind = kind_of(asset)
        steps = ['model 30', 'remesh30k 5', 'remesh9k 5 (from the 30k remesh)' if kind == 'animal' else 'remesh9k 5 (from the model task, as the pilot)'] + (['rig 5 (the 30k remesh, height %s)' % RIG_HEIGHT] if kind == 'person' else [])
        rows.append({'n':n,'asset':asset,'kind':kind,'group':spec['group'],'views':[i['view'] for i in spec['inputImages']],'model':spec['parameters']['ai_model'],
            'steps':steps,'credits':KIND_COST[kind],'payloadSHA256':hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()})
    assert sum(r['credits'] for r in rows) == COMBINED_CAP == sum(KIND_CAP.values())
    return {'scope':APPROVED_SCOPE,'assets':len(rows),'animals':len(ANIMAL_BATCH),'people':len(PEOPLE_BATCH),'plannedCredits':COMBINED_CAP,
        'caps':{'animals':KIND_CAP['animal'],'people':KIND_CAP['person'],'combined':COMBINED_CAP},'floorKept':APPROVED_FLOOR,'reserveCredits':APPROVED_RESERVE,'tenCreditReserve':APPROVED_RESERVE == 10,
        'order':list(APPROVED_BATCH),'rows':rows,'networkCalls':0,
        'checks':['approvedAnimalBatch (22 animals, cap 880) and approvedPeopleBatch (14 people, cap 630) in the private account JSON, each with assets, cap, approvedAt, balanceAtApproval',
            'verifiedAt within 24 h, apiCreditBalanceConfirmed true, batchStartingAPIBalance given',
            'reserve in the durable journal before each POST; one POST per step; never retried; a failure leaves the row ambiguous',
            'one new journal for the run: refused if it already holds other jobs; the unscoped runners refuse it',
            'input image hashes match the reviewed views',
            'before each paid step: used + next <= combined cap 1510 and the batch own cap; balance - %d >= used + next; balanceAtApproval - (used + next) >= %d' % (APPROVED_RESERVE, APPROVED_FLOOR),
            'every asset made once; animals: model, 30k, 9k chained from the 30k, no rig; people: model, 30k, 9k, rig']}

def approved_status(db, raw_root=None):
    """Per asset: the journal state of the model, the remeshes and the rig, and which raw files exist (offline)."""
    rows = []
    raw = Path(raw_root) if raw_root else None
    for asset in APPROVED_BATCH:
        spec = spec_for(asset, 'approved'); group = spec['group']
        def state(table, key):
            row = db.execute('SELECT state FROM %s WHERE source=?' % table, (key,)).fetchone() if has_table(db, table) else None
            return row and row[0]
        job = db.execute('SELECT state FROM jobs WHERE asset=?', (asset,)).fetchone()
        rows.append({'asset':asset,'kind':kind_of(asset),'model':job and job[0],'remesh30k':state('remesh', asset),'remesh9k':state('remesh', asset+'@9000'),'rig':state('rigging', asset),
            'rawModel':bool(raw and (raw/group/(asset+'.glb')).exists()),'raw30k':bool(raw and (raw/'remesh'/(asset+'.glb')).exists()),
            'raw9k':bool(raw and (raw/'remesh'/(asset+'-9000.glb')).exists()),'rawRig':bool(raw and (raw/'rigged'/(asset+'.glb')).exists())})
    try:
        spent = reserved_cost(db)
    except ValueError:   # an ambiguous or failed row: reconcile it first
        spent = None
    return {'scope':journal_scope(db),'spent':spent,'ambiguousOrFailed':spent is None,'assets':rows}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',nargs='?',default='plan',choices=['plan','check','submit','poll','attach','download','status'])
    parser.add_argument('--scope',choices=['approved'])
    parser.add_argument('--asset')
    parser.add_argument('--journal',type=Path)
    parser.add_argument('--account',type=Path)
    parser.add_argument('--task-id')
    parser.add_argument('--raw-root',type=Path)
    parser.add_argument('--confirmed-task-matches',action='store_true')
    args = parser.parse_args()
    if args.command == 'plan' and args.scope == 'approved':
        print(json.dumps(approved_plan(),indent=1))
        return
    if args.command == 'plan':
        print(json.dumps({'assets':43,'plannedCredits':990,'reserveCredits':10,'networkCalls':0,'next':'Clara pilot after verified account connection'}))
        return
    if args.command == 'check':   # (offline: the job's views and payload as they would be sent; no key, no journal, no network)
        spec = spec_for(args.asset,args.scope); payload = payload_for(spec)
        print(json.dumps({'asset':spec['assetId'],'views':[i['view'] for i in spec['inputImages']],'plannedCredits':spec['plannedCredits'],
            'payloadSHA256':hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest(),'networkCalls':0}))
        return
    if args.command == 'status':   # (offline: the animal batch's journal as it stands)
        if args.scope != 'approved' or not args.journal:
            parser.error('status needs --scope approved and --journal')
        db = journal(args.journal)
        try:
            print(json.dumps(approved_status(db,args.raw_root)))
        finally:
            db.close()
        return
    if not args.journal or not args.asset:
        parser.error('--journal outside the repository and --asset are required')
    if args.command != 'download' and not os.environ.get('MESHY_API_KEY'):
        raise ValueError('MESHY_API_KEY is not bound; no job was reserved or submitted')
    db = journal(args.journal)
    try:
        if args.command == 'submit':
            if not args.account or args.account.resolve().is_relative_to(ROOT):
                parser.error('--account metadata file outside the repository is required')
            print(json.dumps(submit(db,spec_for(args.asset,args.scope),json.loads(args.account.read_text(encoding='utf-8')))))
        elif args.command == 'download':
            if not args.raw_root:
                parser.error('--raw-root outside the repository is required')
            print(json.dumps(download(db,args.asset,args.raw_root,args.scope)))
        else:
            row = db.execute('SELECT state,task_id FROM jobs WHERE asset=?',(args.asset,)).fetchone()
            if row is None:
                raise ValueError('No reserved job for this asset')
            task = row[1]
            if args.command == 'attach':
                if row[0]!='ambiguous' or task or not args.confirmed_task_matches:
                    raise ValueError('Attach only after matching the ambiguous job to its dashboard request')
                task = args.task_id
            if not task or not re.fullmatch(r'[A-Za-z0-9-]+',task):
                raise ValueError('Missing task ID; reconcile in dashboard, never resubmit')
            result = api('GET','/'+task)
            if result.get('id') != task or result.get('status') not in ('PENDING','IN_PROGRESS','SUCCEEDED','FAILED','CANCELED','CANCELLED'):
                raise ValueError('Unrecognized task response')
            with db:
                db.execute('UPDATE jobs SET state=?,task_id=?,result=? WHERE asset=?',
                    (result['status'],task,json.dumps(result),args.asset))
            print(json.dumps({'asset':args.asset,'taskId':task,'state':result['status']}))
    finally:
        db.close()

if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Never print provider response bodies, request headers, keys or signed URLs.
        print(json.dumps({'errorType':type(error).__name__,'message':str(error) if isinstance(error,ValueError) else 'Operation failed; inspect/reconcile the durable journal. No POST retry was attempted.'}))
        raise SystemExit(1)
