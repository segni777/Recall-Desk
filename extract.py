"""Refresh the local source snapshot from openFDA's bulk export."""
import csv, hashlib, json, subprocess, zipfile
from pathlib import Path

URL = 'https://download.open.fda.gov/device/enforcement/device-enforcement-0001-of-0001.json.zip'
path = Path('raw/fda.zip')
path.parent.mkdir(exist_ok=True)
if not path.exists():
    subprocess.run(['curl','-fsSL','--retry','3',URL,'-o','raw/temp.zip'],check=True)
    Path('raw/temp.zip').replace(path)
with zipfile.ZipFile(path) as z:
    doc = json.load(z.open(z.namelist()[0]))
rows = doc['results']
if len(rows) != doc['meta']['results']['total']:
    raise ValueError('Incomplete export')
keys = 'report_date event_id recall_number recalling_firm classification reason_for_recall product_description'.split()
with open('source.tmp','w',newline='',encoding='utf8') as f:
    writer = csv.writer(f)
    writer.writerow(keys)
    for row in rows:
        if '20210101' <= row['report_date'] <= '20251231':
            writer.writerow([row[k] for k in keys])
Path('source.tmp').replace('source.csv')
def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
Path('manifest.json').write_text(json.dumps(dict(url=URL,updated=doc['meta']['last_updated'],
    records=len(rows),archive_sha256=digest(path),snapshot_sha256=digest('source.csv')),indent=2))
