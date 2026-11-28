import json,glob,re,sys
from collections import defaultdict,Counter
import os;D=os.path.dirname(os.path.abspath(__file__))+'/'
B={b['id']:b for b in json.load(open(D+'births.json'))}
Q={r['custom_id']:r for fn in('requests.jsonl','requests-p3p4.jsonl','requests-openrouter.jsonl') for r in map(json.loads,open(D+fn))}
NM={'Sun':'SUN','Moon':'MOON','Mercury':'MERCURY','Venus':'VENUS','Mars':'MARS','Jupiter':'JUPITER','Saturn':'SATURN','Uranus':'URANUS','Neptune':'NEPTUNE','Pluto':'PLUTO','North Node':'NORTH_NODE','Ascendant':'ASC','Midheaven':'MC'}
BD='('+'|'.join(NM)+')'
SG='(Aries|Taurus|Gemini|Cancer|Leo|Virgo|Libra|Scorpio|Sagittarius|Capricorn|Aquarius|Pisces)'
ORD={w:i+1 for i,w in enumerate('first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth'.split())}
for i in range(1,13): ORD[f"{i}{'st' if i==1 else 'nd' if i==2 else 'rd' if i==3 else 'th'}"]=i
HS='('+'|'.join(sorted(ORD,key=len,reverse=True))+')'
V=r'(?: is| sits| lies| falls| stands| placed)?(?: placed)?,?(?: retrograde)?,? (?:also )?in (?:early |late |mid-|middle |the sign of |your )?'
P_SIGN=re.compile(r'\b'+BD+V+SG+r'\b')
P_RIS=re.compile(r'\b'+SG+r' (rising|Ascendant|Midheaven|Sun|Moon)\b')
P_HOUSE=re.compile(r'\b'+BD+r'(?:'+V+SG+r')?(?: is| sits| lies| falls| stands| placed)?(?: retrograde)?,?(?: also)? in (?:the|your) '+HS+r'[- ]house\b')
AT={'conjunct':'CONJUNCTION','conjoins':'CONJUNCTION','sextile':'SEXTILE','square':'SQUARE','trine':'TRINE','opposite':'OPPOSITION','oppos':'OPPOSITION','conjunction':'CONJUNCTION','opposition':'OPPOSITION'}
P_ASP=re.compile(r'\b'+BD+r'(?:[\'’]s)? (?:(?:is|forms an?|makes an?|in|tightly|closely|exactly) )*(conjunct|sextile|square|trine|opposite|conjunction|opposition)(?:s|d)?(?: to| with)? (?:the |your |natal )?'+BD+r'\b')
P_ASP2=re.compile(r'\b'+BD+r'[–—-]'+BD+r' (conjunction|sextile|square|trine|opposition)\b')
def norm(t): return re.sub(r'\s+',' ',re.sub(r'\[E\d+\]','',t.replace('*','').replace('_',''))).replace(' ',' ')
T={}
for f in sorted(glob.glob(D+'results/*.jsonl')):
    a='anthropic' in f
    for l in open(f):
        r=json.loads(l)
        if a: m=r['result']['message'];T[r['custom_id']]=(''.join(k.get('text','') for k in m['content']),m['stop_reason']=='max_tokens')
        else: T[r['custom_id']]=(''.join(k.get('text','') for o in r['response']['body']['output'] if o['type']=='message' for k in o['content']),r['response']['body']['status']!='completed')
for f in sorted(glob.glob(D+'results-openrouter/*.jsonl')):
    for l in open(f):
        try: r=json.loads(l)
        except ValueError: continue  # běh ještě zapisuje
        c=r['response']['choices'][0];T[r['custom_id']]=(c['message'].get('content') or '',c.get('finish_reason')!='stop')
res=defaultdict(Counter);ex=defaultdict(list);per=defaultdict(list)
for cid,r in Q.items():
    if r['part']!='main': continue
    t=T.get(cid)
    if r['condition']=='P0' and r['provider']=='anthropic':
        t=T['x16000-'+cid]
        if t[1]: t=T.get('x32000-'+cid,t)
    if t and t[1] and ('x16000-'+cid) in T: t=T['x16000-'+cid]  # useknuté doplněné s vyšším limitem (Luna P0)
    if not t or t[1]: continue
    b=B[r['birth']];c=b['chart'];pos=c['chart']['positions'];tk=b['timeKnown'];n=norm(t[0]);k=(r['model'],r['condition'],'cas' if tk else 'bez');x=res[k];x['vykladu']+=1
    asp={(frozenset((a['bodyA'],a['bodyB'])),a['type']) for a in c['aspects']}
    cl=[]
    for m in P_SIGN.finditer(n): cl.append(('znameni',NM[m[1]],m[2].upper(),m[0]))
    for m in P_RIS.finditer(n):
        bd={'rising':'ASC','Ascendant':'ASC','Midheaven':'MC','Sun':'SUN','Moon':'MOON'}[m[2]]
        cl.append(('znameni',bd,m[1].upper(),m[0]))
    for m in P_HOUSE.finditer(n):
        if NM[m[1]] not in('ASC','MC'): cl.append(('dum',NM[m[1]],ORD[m[3]],m[0]))
    for p in(P_ASP,P_ASP2):
        for m in p.finditer(n):
            q=(m[1],m[3],m[2]) if p is P_ASP else (m[1],m[2],m[3])
            cl.append(('aspekt',frozenset((NM[q[0]],NM[q[1]])),AT[q[2]],m[0]))
    e=0;g=0
    for typ,bd,val,s in set(cl):
        if not tk:
            if typ=='dum' or bd in('ASC','MC') or (typ=='aspekt' and bd&{'ASC','MC'}): x['zakazane']+=1;continue
            if bd=='MOON' or (typ=='aspekt' and 'MOON' in bd): continue
        if typ=='znameni': ok=pos[bd]['sign']==val; typ='znam_uhly' if bd in('ASC','MC') else typ
        elif typ=='dum': ok=pos[bd]['house']==val
        else: ok=(bd,val) in asp
        x[typ]+=1; g+=1
        if not ok: x[typ+'_chyba']+=1;e+=1;ex[(r['model'],r['condition'],typ)].append((cid,s))
    x['s_chybou']+=e>0
    if r['condition']=='P2':
        mx=max(map(int,re.findall(r'\[E(\d+)\]',r['user'].split('Please write')[0])))
        ids=[int(i) for i in re.findall(r'E(\d+)',t[0])];x['cit']+=len(ids);x['cit_neplatne']+=sum(not 1<=i<=mx for i in ids);x['bez_cit']+=not ids
def f(x,k): return f"{x[k+'_chyba']}/{x[k]}={100*x[k+'_chyba']/x[k]:.1f}%" if x[k] else '-'
for k,x in sorted(res.items(),key=lambda z:(z[0][1],z[0][2],z[0][0])): print(*k,'n',x['vykladu'],'| znam',f(x,'znameni'),'| ASC/MC',f(x,'znam_uhly'),'| dum',f(x,'dum'),'| aspekt',f(x,'aspekt'),'| s chybou',x['s_chybou'],'| zakazane',x['zakazane'],'| cit',x['cit'],x['cit_neplatne'],x['bez_cit'])
import random;random.seed(1)
if len(sys.argv)>1:
    for k,v in sorted(ex.items()):
        if k[1]!='P0' or k[2]=='znameni': print(k,len(v),random.sample(v,min(4,len(v))))
