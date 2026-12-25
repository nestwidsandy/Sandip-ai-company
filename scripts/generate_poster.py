import os,sys,json,base64,urllib.request,urllib.error
key=os.environ.get('GEMINI_API_KEY','').strip()
if not key: sys.exit('GEMINI_API_KEY secret missing')
out='output/groups/posters/rs399-scheme-poster.png'
if os.path.exists(out) and os.path.getsize(out)>10000:
 print('poster exists, skip'); raise SystemExit(0)
prompt=('Premium English advertising poster, square, dark navy and gold, clean modern design. '
'Exact headline text: Rs399 Monthly Posting Scheme. Subtext: Daily Posts | Professional Content | Grow Your Business Online. '
'Call to action: Message Now To Start. No area name, no city name, no phone number, no extra text, correct spelling.')
models=['gemini-2.5-flash-image','gemini-2.0-flash-preview-image-generation']
err=''
for m in models:
 url=f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent'
 body=json.dumps({'contents':[{'parts':[{'text':prompt}]}],'generationConfig':{'responseModalities':['TEXT','IMAGE']}}).encode()
 req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','x-goog-api-key':key})
 try:
  with urllib.request.urlopen(req,timeout=120) as r: data=json.load(r)
 except urllib.error.HTTPError as e:
  err=f'{m} HTTP {e.code}: '+e.read().decode()[:500]; print(err); continue
 for c in data.get('candidates',[]):
  for p in c.get('content',{}).get('parts',[]):
   d=(p.get('inlineData') or p.get('inline_data') or {}).get('data')
   if d:
    os.makedirs(os.path.dirname(out),exist_ok=True)
    open(out,'wb').write(base64.b64decode(d))
    print('saved',out,os.path.getsize(out),'model',m); raise SystemExit(0)
 err=f'{m} no image in response: '+json.dumps(data)[:500]; print(err)
sys.exit('Poster generation failed: '+err)
