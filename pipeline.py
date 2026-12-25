"""Rebuild the analytical store and offline review dashboard."""
import hashlib, json, sqlite3
from pathlib import Path
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from threadpoolctl import threadpool_limits


def require(condition, message):
    if not condition:
        raise ValueError(message)


def clean(d):
    d = d.copy()
    d.insert(0, 'source_row', range(1, len(d)+1))
    for col in d.columns[1:]:
        d[col] = d[col].str.replace(r'\s+', ' ', regex=True).str.strip()
    d['report_date'] = pd.to_datetime(d.report_date, format='%Y%m%d').dt.strftime('%Y-%m-%d')
    require(d.report_date.between('2021-01-01','2025-12-31').all(), 'Unexpected date')
    require(d.event_id.str.fullmatch('[0-9]+').all(), 'Invalid event ID')
    require(d.groupby(['report_date','event_id']).recalling_firm.nunique().max()==1,
            'Multiple firms per queue item')
    ids = d.recall_number
    require(ids[ids!=''].is_unique, 'Duplicate recall number')
    d['exception'] = (d.eq('').any(axis=1) |
                      ~d.classification.isin(['Class I','Class II','Class III'])).astype(int)
    return d


def themes(d):
    # Each event gets one vote regardless of the number of affected products.
    docs = d.groupby(['report_date','event_id']).reason_for_recall.agg(
        lambda x: ' '.join(dict.fromkeys(x)))
    vec = TfidfVectorizer(stop_words='english',min_df=10,max_df=.4,
                          token_pattern=r'(?u)\b[a-z]{3,}\b')
    matrix = vec.fit_transform(docs)
    with threadpool_limits(limits=1):
        model = KMeans(n_clusters=10,n_init=10,random_state=17).fit(matrix)
    names = [' / '.join(vec.get_feature_names_out()[v.argsort()[-4:][::-1]])
             for v in model.cluster_centers_]
    labels = [names[i] if matrix[j].nnz else 'Unassigned' for j,i in enumerate(model.labels_)]
    return d.join(pd.Series(labels,index=docs.index,name='topic'),on=['report_date','event_id'])


def build():
    manifest = json.loads(Path('manifest.json').read_text())
    require(hashlib.sha256(Path('source.csv').read_bytes()).hexdigest()==manifest['snapshot_sha256'],
            'Source checksum mismatch')
    d = themes(clean(pd.read_csv('source.csv',dtype=str,keep_default_na=False)))
    db = sqlite3.connect('build.tmp')
    try:
        d.to_sql('notice',db,index=False,if_exists='replace')
        db.executescript('DROP VIEW IF EXISTS monthly; DROP VIEW IF EXISTS queue;'+Path('model.sql').read_text())
        monthly = pd.read_sql('SELECT * FROM monthly ORDER BY month',db)
        require(len(monthly)==60 and monthly.notices.sum()==len(d), 'Monthly reconciliation failed')
        require(monthly.cases.sum()==len(d.drop_duplicates(['event_id','report_date'])), 'Case mismatch')
        require(db.execute('pragma integrity_check').fetchone()[0]=='ok','Database integrity')
        queue = pd.read_sql('SELECT * FROM queue ORDER BY products DESC',db)
    finally:
        db.close()
    print(monthly.sum(numeric_only=True),queue.head(3).to_string(),queue.topic.value_counts(),sep='\n')
    payload = d.to_json(orient='records',force_ascii=True).replace('<',r'\u003c')
    html = Path('template.html').read_text().replace('/*DATA*/',payload)
    Path('dashboard.tmp').write_text(html,encoding='utf8')
    monthly.to_csv('monthly.csv',index=False)
    queue.to_csv('queue.csv',index=False)
    Path('build.tmp').replace('reviews.db')
    Path('dashboard.tmp').replace('dashboard.html')


if __name__ == '__main__':
    build()
