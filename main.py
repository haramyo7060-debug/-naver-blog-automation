import os, json, pathlib, datetime, base64, re, time, hmac, hashlib
import requests
from openai import OpenAI
KST=datetime.timezone(datetime.timedelta(hours=9))
today=datetime.datetime.now(KST).date()
root=pathlib.Path(__file__).parent
out=root/"output"/str(today)
out.mkdir(parents=True,exist_ok=True)
cfg=json.loads((root/"topics.json").read_text())
history_path=root/"history.json"
history=json.loads(history_path.read_text()) if history_path.exists() else []
def trend(topics):
    headers={"X-Naver-Client-Id":os.environ["NAVER_CLIENT_ID"],"X-Naver-Client-Secret":os.environ["NAVER_CLIENT_SECRET"]}
    end=today-datetime.timedelta(days=1)
    data={"startDate":str(end-datetime.timedelta(days=29)),"endDate":str(end),"timeUnit":"date","keywordGroups":[{"groupName":t,"keywords":[t]} for t in topics]}
    r=requests.post("https://openapi.naver.com/v1/datalab/search",headers=headers,json=data,timeout=30)
    r.raise_for_status()
    return r.json()["results"]
def ad_volume(topics):
    if not all(os.getenv(k) for k in ["NAVER_AD_CUSTOMER_ID","NAVER_AD_ACCESS_LICENSE","NAVER_AD_SECRET_KEY"]): return {}
    stamp=str(int(time.time()*1000))
    sig=base64.b64encode(hmac.new(os.environ["NAVER_AD_SECRET_KEY"].encode(),f"{stamp}.GET./keywordstool".encode(),hashlib.sha256).digest()).decode()
    h={"X-Timestamp":stamp,"X-API-KEY":os.environ["NAVER_AD_ACCESS_LICENSE"],"X-Customer":os.environ["NAVER_AD_CUSTOMER_ID"],"X-Signature":sig}
    r=requests.get("https://api.searchad.naver.com/keywordstool",headers=h,params={"hintKeywords":",".join(t.replace(" ","") for t in topics),"showDetail":"1"},timeout=30)
    r.raise_for_status()
    def num(v): return 0 if str(v).startswith("<") else int(v)
    return {x["relKeyword"]:num(x["monthlyPcQcCnt"])+num(x["monthlyMobileQcCnt"]) for x in r.json()["keywordList"]}
pool=[t for t in cfg["topics"] if t not in cfg["excluded"] and not any(h["topic"]==t and (today-datetime.date.fromisoformat(h["date"])).days<30 for h in history)]
if not pool: raise SystemExit("No unused topics; expand topics.json")
scores=[]
for i in range(0,len(pool),5):
    batch=pool[i:i+5]
    volumes=ad_volume(batch)
    for t in trend(batch):
        vals=[d["ratio"] for d in t["data"]]
        recent=sum(vals[-7:])/max(1,len(vals[-7:]))
        previous=sum(vals[:-7])/max(1,len(vals[:-7]))
        scores.append({"topic":t["title"],"growth":round((recent+1)/(previous+1),3),"monthly_searches":volumes.get(t["title"].replace(" ",""))})
scores.sort(key=lambda x:(x["monthly_searches"] is not None,x["monthly_searches"] or 0,x["growth"]),reverse=True)
(out/"keyword_scores.json").write_text(json.dumps(scores,ensure_ascii=False,indent=2))
client=OpenAI()
for i, item in enumerate(scores[:3],1):
    topic=item["topic"]
    prompt=f"""오늘은 {today} 한국시간. 네이버 정보성 블로그 초안을 작성한다. 주제: {topic}. 검색 데이터: {item}. 공식 정부기관 웹 자료를 검색하고 날짜와 정책 확정 여부를 검증한다. 확인되지 않은 숫자나 링크는 작성하지 않는다. 제목은 핵심 키워드를 앞에 두고 과장하지 않는다. 본문은 한국어 1200~1700자, 소제목 포함, 해시태그 3~5개, 마지막에 실제 확인한 공식 출처 URL 및 확인일을 적는다. 확인 불가하면 발행 보류 표시. 기존 작성 주제: {[h["topic"] for h in history]}. 독자에게 제공할 완성 초안만 출력한다."""
    response=client.responses.create(model=os.getenv("OPENAI_TEXT_MODEL","gpt-5"),tools=[{"type":"web_search"}],input=prompt)
    draft=response.output_text
    if not draft.strip(): raise RuntimeError("Empty draft")
    folder=out/f"{i:02d}"
    folder.mkdir(exist_ok=True)
    (folder/"draft.md").write_text(draft,encoding="utf-8")
    if os.getenv("GENERATE_IMAGE","true").lower()=="true":
        result=client.images.generate(model=os.getenv("OPENAI_IMAGE_MODEL","gpt-image-1"),size="1024x1024",quality="medium",prompt=f"네이버 정보성 블로그 정사각형 썸네일. 주제: {topic}. 간결한 한국어 핵심 제목 '{topic}', 선명한 타이포그래피, 정돈된 편집 디자인, 공식 기관 로고나 사람 없이. 다른 숫자나 글자는 넣지 말 것.")
        (folder/"thumbnail.png").write_bytes(base64.b64decode(result.data[0].b64_json))
    history.append({"topic":topic,"date":str(today)})
    history_path.write_text(json.dumps(history,ensure_ascii=False,indent=2),encoding="utf-8")
