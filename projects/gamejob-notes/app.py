import json
from pathlib import Path
import requests
from dotenv import dotenv_values
from flask import Flask, jsonify, render_template, request
from jsonschema import validate, ValidationError

ROOT = Path(__file__).resolve().parent
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100_000
CONFIG = dotenv_values(ROOT / '.env')
BASE_URL = (CONFIG.get('BASE_URL') or '').rstrip('/')
MODEL = CONFIG.get('MODEL') or 'openai/gpt-6-luna'
SCHEMA = json.loads((ROOT / 'schema.json').read_text(encoding='utf-8'))

def organize(text, rules_file='rules.txt'):
    key = dotenv_values(ROOT / '.env').get('API_KEY')
    if not key:
        raise ValueError('.env 파일에 API_KEY를 넣어 주세요.')
    if not BASE_URL:
        raise ValueError('.env 파일에 BASE_URL을 넣어 주세요.')
    rules = (ROOT / rules_file).read_text(encoding='utf-8')
    try:
        response = requests.post(BASE_URL + '/chat/completions',
            headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'},
            json={'model': MODEL, 'reasoning_effort': 'none',
                  'messages': [{'role': 'system', 'content': rules},
                               {'role': 'user', 'content': json.dumps({'공고_원문': text}, ensure_ascii=False)}],
                  'response_format': {'type': 'json_schema', 'json_schema': {
                      'name': 'gamejob_posting', 'strict': True, 'schema': SCHEMA}}}, timeout=(10, 90))
    except requests.RequestException:
        raise ValueError('AI 서버에 연결하지 못했습니다. 잠시 후 다시 시도해 주세요.') from None
    if not response.ok:
        # 응답 원문과 인증 헤더를 오류 화면이나 로그에 남기지 않습니다.
        raise ValueError(f'AI 요청이 실패했습니다(HTTP {response.status_code}). 키의 만료일과 교육용 연결 주소를 확인해 주세요.')
    try:
        payload = response.json()
        choice = payload['choices'][0]
        if choice.get('finish_reason') != 'stop':
            raise ValueError('답변이 끝까지 생성되지 않았습니다. 공고 본문을 줄여 다시 시도해 주세요.')
        result = json.loads(choice['message']['content'])
        validate(result, SCHEMA)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError, ValidationError):
        raise ValueError('AI 응답이 정해진 형식과 다릅니다. 결과를 사용하지 말고 다시 시도해 주세요.') from None
    norm = lambda value: ''.join(value.split())
    warnings = ['원문에서 찾을 수 없는 근거가 있습니다. 원문과 대조해 주세요.'] if any(
        norm(quote) not in norm(text) for quote in result['evidence']) else []
    return {'result': result, 'warnings': warnings, 'usage': payload.get('usage', {})}

@app.get('/')
def index():
    return render_template('index.html')

@app.get('/api/examples')
def examples():
    return jsonify([{'id': p.stem, 'text': p.read_text(encoding='utf-8')}
                    for p in sorted((ROOT / 'data').glob('*.txt'))])

@app.post('/api/organize')
def api_organize():
    body = request.get_json(silent=True) or {}
    text = body.get('text', '')
    if not isinstance(text, str) or not text.strip():
        return jsonify(error='게임잡 공고 원문을 붙여 넣어 주세요.'), 400
    if len(text) > 16000:
        return jsonify(error='공고 본문을 16,000자 이내로 줄여 주세요.'), 400
    try:
        return jsonify(organize(text.strip()))
    except ValueError as error:
        return jsonify(error=str(error)), 502

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
