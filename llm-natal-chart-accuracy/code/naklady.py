"""Revize: tokeny a náklady po modelu a podmínce včetně neúspěšných a opakovaných požadavků. Ceny: ceník v USD za 1M tokenů
k 24.–26. 11. 2026 (Anthropic podle ceníku, OpenAI podle api-server/internal/llm/pricing.go), dávky −50 %; OpenRouter skutečná účtovaná cena z odpovědi."""
import json,glob,csv,os
from collections import defaultdict
H=os.path.dirname(os.path.abspath(__file__));D=os.path.dirname(H)
PR={'claude-fable-5-2':(8,40),'claude-opus-5-5':(4,20),'claude-sonnet-5-5':(2,10),'gpt-6.1-sol':(2,10),'gpt-6.2-sol':(2,10),'gpt-6.1-terra':(1,5),'gpt-5.6-terra':(2,12),'gpt-6-luna':(0.1,0.5)}
Q={r['custom_id']:r for f in('requests.jsonl','requests-p3p4.jsonl','requests-openrouter.jsonl') for r in map(json.loads,open(os.path.join(D,f)))}
agg=defaultdict(lambda:defaultdict(float))
def add(m,c,kind,inp,cached,out,reas,usd,ok):
    a=agg[m,c];a['pozadavku']+=1;a['dokonceno']+=ok;a[kind]+=1;a['input']+=inp;a['cached']+=cached;a['output']+=out;a['reasoning']+=reas;a['usd']+=usd
    if not ok: a['usd_neuspesne']+=usd
for f in glob.glob(os.path.join(D,'results/*.jsonl')):
    batch=('openai-luna-x16000' not in f)
    for l in open(f):
        r=json.loads(l);c=r['custom_id'];base=c.split('-',1)[1] if c.startswith('x') else c
        q=Q.get(base)
        if not q or q['part']!='main': continue
        m=q['model'];p=PR[m];k=0.5 if batch else 1.0
        kind='opakovani' if c.startswith('x') else 'prvni'
        if 'result' in r:
            msg=r['result'].get('message')
            if not msg: add(m,q['condition'],kind,0,0,0,0,0,0);continue
            u=msg['usage'];ok=msg['stop_reason']=='end_turn';inp=u['input_tokens'];out=u['output_tokens'];reas=0;cached=u.get('cache_read_input_tokens') or 0
        else:
            b=r['response']['body'];u=b['usage'];ok=b['status']=='completed';inp=u['input_tokens'];out=u['output_tokens'];reas=(u.get('output_tokens_details') or {}).get('reasoning_tokens',0);cached=(u.get('input_tokens_details') or {}).get('cached_tokens',0)
        add(m,q['condition'],kind,inp,cached,out,reas,k*(inp*p[0]+out*p[1])/1e6,ok)
for f in glob.glob(os.path.join(D,'results-openrouter/*.jsonl')):
    for l in open(f):
        r=json.loads(l);q=Q[r['custom_id']];d=r['response'];u=d['usage'];ch=d['choices'][0]
        ok=ch['finish_reason']=='stop' and bool((ch['message'].get('content') or '').strip())
        add(q['model'],q['condition'],'prvni',u['prompt_tokens'],(u.get('prompt_tokens_details') or {}).get('cached_tokens',0) or 0,u['completion_tokens'],(u.get('completion_tokens_details') or {}).get('reasoning_tokens',0) or 0,u.get('cost',0),ok)
rows=[]
for (m,c),a in sorted(agg.items()):
    n=a['pozadavku']
    rows.append(dict(model=m,podminka=c,pozadavku=int(n),z_toho_opakovani=int(a['opakovani']),dokonceno=int(a['dokonceno']),input_prumer=round(a['input']/n),cached_prumer=round(a['cached']/n),output_prumer=round(a['output']/n),reasoning_prumer=round(a['reasoning']/n),
        usd_celkem=round(a['usd'],3),usd_neuspesne=round(a['usd_neuspesne'],3),usd_na_dokonceny=round(a['usd']/a['dokonceno'],5) if a['dokonceno'] else ''))
with open(os.path.join(H,'tab_E_naklady.csv'),'w') as f: w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
tot=defaultdict(float)
for r in rows: tot['anthropic' if r['model'].startswith('claude') else 'openai' if r['model'].startswith('gpt-') else 'openrouter']+=r['usd_celkem']
print({k:round(v,2) for k,v in tot.items()})
