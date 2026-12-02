"""키·네트워크 없이 확인하는 서버 경계와 구조화 출력 회귀 검사."""
import json
import unittest
from unittest.mock import Mock, patch
import requests
import app as module

VALID = {
    'company':'가상게임', 'job_title':'퀘스트 기획자', 'experience_type':'판단불가',
    'experience_detail':'판단불가', 'employment_type':'판단불가',
    'work_location':'판단불가', 'deadline':'판단불가', 'required_skills':[],
    'preferred_skills':[], 'uncertainties':['경력 조건 없음'], 'evidence':['퀘스트 기획자']
}

class AppTests(unittest.TestCase):
    def setUp(self):
        self.client=module.app.test_client()
        self.config=patch.object(module,'dotenv_values',return_value={'API_KEY':'test-placeholder'})
        self.base=patch.object(module,'BASE_URL','https://api.example.com/v1')
        self.config.start();self.base.start()
        self.addCleanup(self.config.stop);self.addCleanup(self.base.stop)

    def response(self,content,finish='stop'):
        return Mock(ok=True,json=lambda:{'choices':[{'finish_reason':finish,'message':{'content':content}}]})

    def test_page_and_examples(self):
        self.assertEqual(self.client.get('/').status_code,200)
        self.assertEqual(len(self.client.get('/api/examples').json),3)

    def test_invalid_input_does_not_call_model(self):
        with patch.object(module.requests,'post') as post:
            for text in ['',None,12,'x'*16001]:
                self.assertEqual(self.client.post('/api/organize',json={'text':text}).status_code,400)
            post.assert_not_called()

    def test_structured_request_and_result(self):
        with patch.object(module.requests,'post',return_value=self.response(json.dumps(VALID))) as post:
            result=self.client.post('/api/organize',json={'text':'가상게임 퀘스트 기획자'})
            self.assertEqual(result.status_code,200)
            self.assertEqual(result.json['warnings'],[])
            self.assertEqual(result.json['result']['deadline'],'판단불가')
            request=post.call_args.kwargs['json']
            self.assertTrue(request['response_format']['json_schema']['strict'])
            self.assertEqual(request['reasoning_effort'],'none')
            self.assertNotIn('temperature',request)
            self.assertIn('판단불가',request['response_format']['json_schema']['schema']['properties']['experience_type']['enum'])
            self.assertNotIn('test-placeholder',result.get_data(as_text=True))

    def test_unmatched_quote_warns(self):
        with patch.object(module.requests,'post',return_value=self.response(json.dumps(VALID))):
            result=self.client.post('/api/organize',json={'text':'아무 정보도 없는 공고'})
            self.assertTrue(result.json['warnings'])

    def test_bad_model_responses_are_not_results(self):
        bad_enum={**VALID,'experience_type':'아마 경력'}
        for content,finish in [('not json','stop'),('{}','stop'),(json.dumps(VALID),'length'),(json.dumps(bad_enum),'stop')]:
            with self.subTest(content=content,finish=finish),patch.object(module.requests,'post',return_value=self.response(content,finish)):
                result=self.client.post('/api/organize',json={'text':'공고'})
                self.assertEqual(result.status_code,502)
                self.assertNotIn('result',result.json)

    def test_http_and_connection_errors(self):
        with patch.object(module.requests,'post',return_value=Mock(ok=False,status_code=401)):
            self.assertEqual(self.client.post('/api/organize',json={'text':'공고'}).status_code,502)
        with patch.object(module.requests,'post',side_effect=requests.Timeout):
            self.assertEqual(self.client.post('/api/organize',json={'text':'공고'}).status_code,502)

    def test_missing_configuration(self):
        with patch.object(module,'dotenv_values',return_value={}):
            self.assertIn('API_KEY',self.client.post('/api/organize',json={'text':'공고'}).json['error'])
        with patch.object(module,'BASE_URL',''):
            self.assertIn('BASE_URL',self.client.post('/api/organize',json={'text':'공고'}).json['error'])

if __name__=='__main__':unittest.main()
