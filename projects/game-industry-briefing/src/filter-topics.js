const configs = $('브리핑 설정').all().map(i => i.json);
const cutoff=Date.now()-7*86400000;
const relevant=/게임|넥슨|엔씨|크래프톤|넷마블|펄어비스|스마일게이트|카카오게임즈|컴투스|위메이드|네오위즈|시프트업|웹젠|NHN|데브시스터즈|RPG|MMORPG/i;
const grouped=configs.map(()=>[]);
for(const [itemIndex,item] of $input.all().entries()){
  const keyword=$('브리핑 설정').itemMatching(itemIndex).json.keyword;
  const index=configs.findIndex(c=>c.keyword===keyword);
  if(!Number.isInteger(index)||!grouped[index])throw new Error('RSS 키워드 연결 정보를 확인할 수 없어 발송 중단');
  const a=item.json,date=Date.parse(a.isoDate||a.pubDate||'');
  if(!a.title||!/^https?:\/\/[^\s<>"']+$/i.test(a.link||'')||!relevant.test(a.title)||!Number.isFinite(date)||date<cutoff||date>Date.now()+300000)continue;
  grouped[index].push(a);
}
const output=[];
for(let index=0;index<configs.length;index++){
  const seen=new Set(),config=configs[index];
  const articles=grouped[index].sort((a,b)=>Date.parse(b.isoDate||b.pubDate)-Date.parse(a.isoDate||a.pubDate)).filter(a=>{if(seen.has(a.title))return false;seen.add(a.title);return true;}).slice(0,config.maxArticles);
  if(!articles.length)throw new Error(config.keyword+'의 최근 게임 기사가 없어 발송 중단');
  for(let i=0;i<articles.length;i++){const a=articles[i];output.push({json:{id:i+1,title:a.title,publishedAt:a.isoDate||a.pubDate,link:a.link,keyword:config.keyword}});}
}
return output;
