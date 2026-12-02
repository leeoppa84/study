import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';

const root=new URL('../',import.meta.url);
const workflow=JSON.parse(fs.readFileSync(new URL('workflow.json',root),'utf8'));
const code=fs.readFileSync(new URL('src/compose-combined.js',root),'utf8');
const filter=fs.readFileSync(new URL('src/filter-topics.js',root),'utf8');
assert.equal(workflow.active,false);
assert.deepEqual(workflow.pinData,{});
assert.equal(workflow.settings.timezone,'Asia/Seoul');
assert.equal(workflow.nodes.filter(n=>n.type==='n8n-nodes-base.emailSend').length,1);
assert(workflow.nodes.every(n=>!n.credentials));
assert.equal(workflow.nodes.find(n=>n.name==='메일 구성 및 수치 검증').parameters.jsCode,code);
assert.equal(workflow.nodes.find(n=>n.name==='최근 게임 기사 최대 4건').parameters.jsCode,filter);

const keywords=['국내 게임 신작','게임 업계 채용'];
const groups=keywords.map((keyword,g)=>({keyword,articles:Array.from({length:4},(_,i)=>({
  id:i+1,title:`[가상 예시] ${g?'별빛스튜디오의 기획자 모집':'새벽스튜디오의 RPG 공개'} · ${i+1}차 안내`,
  link:`https://example.com/${g}/${i}`,publishedAt:'2026-12-01T00:00:00.000Z'
}))}));
const input=groups.map(g=>({message:{content:{trend:['가상 기사로 만든 화면 예시입니다.'],
  articles:g.articles.map(a=>({id:a.id,summary:a.title,needsCheck:true})),
  interview:['관련 기획의 판단 기준을 어떻게 정했는지 질문해 보세요.']}}}));
const run=(items=input,source=groups)=>vm.runInNewContext('(function(){'+code+'})()',{
  $input:{all:()=>items.map(json=>({json}))},$:()=>({all:()=>source.map(json=>({json}))})
});
const result=run();assert.equal(result.length,1);assert.equal(result[0].json.articleCount,8);
assert.equal((result[0].json.html.match(/>원문 &rarr;/g)||[]).length,8);
const duplicate=structuredClone(groups);duplicate[1].articles[0].link=duplicate[0].articles[0].link;
assert.equal(run(input,duplicate)[0].json.articleCount,7);
const bad=structuredClone(input);bad[0].message.content.articles[0].summary='9999명 채용 예정';
assert.throws(()=>run(bad),/제목에 없는/);
assert.throws(()=>run(input.slice(0,1)),/요약 개수/);
const badId=structuredClone(input);badId[0].message.content.articles[0].id=99;
assert.throws(()=>run(badId),/기사 ID/);
const escaped=structuredClone(groups);escaped[0].articles[0].title='<script>가상 기사 1</script>';
assert(!run(input,escaped)[0].json.html.includes('<script>'));

const now=Date.now();
const feeds=keywords.flatMap(keyword=>Array.from({length:6},(_,i)=>({keyword,title:`게임 예시 ${i}`,link:`https://example.com/${encodeURIComponent(keyword)}/${i}`,isoDate:new Date(now-i*3600000).toISOString()})));
feeds.push({keyword:keywords[0],title:'게임 오래된 기사',link:'https://example.com/old',isoDate:new Date(now-8*86400000).toISOString()});
feeds.push({keyword:keywords[0],title:'게임 잘못된 링크',link:'javascript:alert(1)',isoDate:new Date(now).toISOString()});
const configs=keywords.map(keyword=>({json:{keyword,maxArticles:4}}));
const selected=vm.runInNewContext('(function(){'+filter+'})()',{$input:{all:()=>feeds.map(json=>({json}))},$:()=>({all:()=>configs,itemMatching:i=>({json:{keyword:feeds[i].keyword}})})});
assert.equal(selected.length,8);
assert(!selected.some(x=>/오래된|잘못된/.test(x.json.title)));
fs.writeFileSync(new URL('preview.html',root),result[0].json.html);
console.log('PASS: 가져오기 설정, 8건→메일 1개, 중복 제거, 수치·누락·ID 차단, HTML 이스케이프, 최근 기사 선별');
