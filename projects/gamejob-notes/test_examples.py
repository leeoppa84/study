import json
from pathlib import Path
from app import app, organize
root=Path(__file__).resolve().parent
results=[]
for p in sorted((root/'data').glob('*.txt')):
    data=organize(p.read_text(encoding='utf-8'))
    r=data['result']
    assert not data['warnings'], data['warnings']
    if p.stem.startswith('01'): assert r['experience_type']=='경력' and '3년' in r['experience_detail']
    if p.stem.startswith('02'): assert r['experience_type']=='신입'
    if p.stem.startswith('03'):
        assert r['experience_type']=='판단불가' and r['deadline']=='판단불가'
        assert r['required_skills']==[] and r['employment_type']=='판단불가'
    results.append({'input':p.name,**data})
    print(p.name,'PASS',r['experience_type'],r['deadline'])
client=app.test_client()
assert client.get('/').status_code==200
assert client.post('/api/organize',json={'text':''}).status_code==400
assert client.post('/api/organize',json={'text':'x'*16001}).status_code==400
assert client.post('/api/organize',data='invalid',content_type='application/json').status_code==400
assert len(client.get('/api/examples').json)==3
(root/'output').mkdir(exist_ok=True)
(root/'output'/'examples.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print('입력 검증 / 예제 목록 / 화면 응답 PASS')
