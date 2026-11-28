"""Revize: statistika z texty.csv. Wilsonovy intervaly, párová srovnání (McNemar přesný, Holm),
rozdíly s intervaly z bootstrapu po narozeních (opakování téhož narození nejsou nezávislá). Výstupy: tab_*.csv a statistika.md."""
import csv,math,random,os
from collections import defaultdict
H=os.path.dirname(os.path.abspath(__file__))
R=list(csv.DictReader(open(os.path.join(H,'texty.csv'))))
for r in R:
    for k in r:
        if k not in('cid','model','provider','cond','birth','zdroj','stav'): r[k]=int(r[k])
NAME={'claude-fable-5-2':'Claude Fable 5.2','claude-opus-5-5':'Claude Opus 5.5','claude-sonnet-5-5':'Claude Sonnet 5.5','gpt-6.2-sol':'GPT-6.2 Sol','gpt-6.1-sol':'GPT-6.1 Sol','gpt-6.1-terra':'GPT-6.1 Terra','gpt-5.6-terra':'GPT-5.6 Terra','gpt-6-luna':'GPT-6 Luna','google/gemma-4-31b-it':'Gemma 4 31B','google/gemma-4-26b-a4b-it':'Gemma 4 26B A4B','google/gemma-3-4b-it':'Gemma 3 4B','mistralai/mistral-small-3.2-24b-instruct':'Mistral Small 3.2 24B','mistralai/ministral-8b-2512':'Ministral 3 8B','mistralai/ministral-3b-2512':'Ministral 3 3B','meta-llama/llama-3.1-8b-instruct':'Llama 3.1 8B','meta-llama/llama-3.2-3b-instruct':'Llama 3.2 3B','qwen/qwen3.5-9b':'Qwen 3.5 9B','openai/gpt-oss-20b':'gpt-oss-20b','microsoft/phi-4':'Phi-4','ibm-granite/granite-4.2-8b':'Granite 4.2 8B','liquid/lfm-3-1.7b':'LFM3 1.7B','deepseek/deepseek-v4.1-flash':'DeepSeek V4.1 Flash'}
CLOSED={'claude-fable-5-2','claude-opus-5-5','claude-sonnet-5-5','gpt-6.2-sol','gpt-6.1-sol','gpt-6.1-terra','gpt-5.6-terra','gpt-6-luna'}
ORDER=sorted(NAME,key=lambda m:(m not in CLOSED,list(NAME).index(m)))
def wilson(k,n,z=1.959964):
    if n==0: return (float('nan'),)*2
    p=k/n;d=1+z*z/n;c=p+z*z/(2*n);h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n));return max(0,(c-h)/d),min(1,(c+h)/d)
def binom_two(b,c):
    n=b+c
    if n==0: return 1.0
    k=min(b,c);p=sum(math.comb(n,i) for i in range(k+1))/2**n;return min(1,2*p)
def holm(ps):
    o=sorted(range(len(ps)),key=lambda i:ps[i]);adj=[0]*len(ps);m=len(ps);run=0
    for r,i in enumerate(o): run=max(run,min(1,(m-r)*ps[i]));adj[i]=run
    return adj
CL=('znameni','znam_uhly','dum','aspekt')
def claims(r): return sum(r[k] for k in CL)
def errs(r): return sum(r[k+'_chyba'] for k in CL)
g=defaultdict(list)
for r in R: g[r['model'],r['cond'],r['cas']].append(r)
# Tabulka A: automaticky detekovaná chybovost (známý čas)
A=[]
for m in ORDER:
    for c in('P0','P1','P2','P3','P4'):
        allr=[r for r in R if r['model']==m and r['cond']==c]
        if not allr: continue
        v=[r for r in g[m,c,1] if r['stav']=='ok'];n=len(v);k=sum(r['nalez'] for r in v);lo,hi=wilson(k,n)
        cl=sum(claims(r) for r in v);er=sum(errs(r) for r in v);clo,chi=wilson(er,cl)
        A.append(dict(model=NAME[m],typ='uzavřený' if m in CLOSED else 'otevřené váhy',podminka=c,pozadano=len(allr),dokonceno=sum(r['stav']=='ok' for r in allr),
            pozadano_znamy=len(g[m,c,1]),dokonceno_znamy=n,s_nalezem=k,podil=round(k/n,4) if n else '',ci_dolni=round(lo,4) if n else '',ci_horni=round(hi,4) if n else '',
            slov_prumer=round(sum(r['slov'] for r in v)/n) if n else '',tvrzeni_na_vyklad=round(cl/n,1) if n else '',vyklady_bez_tvrzeni=sum(claims(r)==0 for r in v),
            tvrzeni=cl,chybna_tvrzeni=er,chyb_na_100_tvrzeni=round(100*er/cl,1) if cl else '',ci100_dolni=round(100*clo,1) if cl else '',ci100_horni=round(100*chi,1) if cl else '',
            zakazane_bez_casu=sum(r['zakazane'] for r in g[m,c,0] if r['stav']=='ok'),dokonceno_bez_casu=sum(r['stav']=='ok' for r in g[m,c,0])))
with open(os.path.join(H,'tab_A_automaticka.csv'),'w') as f: w=csv.DictWriter(f,list(A[0]));w.writeheader();w.writerows(A)
# Párová srovnání: páry (narození, opakování), známý čas
def pairs(m,c1,c2):
    a={(r['birth'],r['rep']):r for r in g[m,c1,1] if r['stav']=='ok'};b={(r['birth'],r['rep']):r for r in g[m,c2,1] if r['stav']=='ok'}
    return [(a[k],b[k]) for k in sorted(set(a)&set(b))]
random.seed(20261126)
def boot(P,nb=4000):
    births=sorted({x[0]['birth'] for x in P});by=defaultdict(list)
    for x in P: by[x[0]['birth']].append(x)
    ds=[]
    for _ in range(nb):
        s=[x for bb in (random.choice(births) for _ in births) for x in by[bb]]
        ds.append(sum(y['nalez']-x['nalez'] for x,y in s)/len(s))
    ds.sort();return ds[int(.025*nb)],ds[int(.975*nb)-1]
C=[]
for fam,(c1,c2) in(('P0→P1',('P0','P1')),('P1→P2',('P1','P2')),('P1→P3',('P1','P3')),('P3→P4',('P3','P4'))):
    rows=[]
    for m in ORDER:
        P=pairs(m,c1,c2)
        if not P: continue
        b=sum(x['nalez'] and not y['nalez'] for x,y in P);cc=sum((not x['nalez']) and y['nalez'] for x,y in P)
        p1=sum(x['nalez'] for x,y in P)/len(P);p2=sum(y['nalez'] for x,y in P)/len(P);lo,hi=boot(P)
        rows.append(dict(srovnani=fam,model=NAME[m],paru=len(P),podil_pred=round(p1,4),podil_po=round(p2,4),rozdil_pb=round(100*(p2-p1),1),ci_pb_dolni=round(100*lo,1),ci_pb_horni=round(100*hi,1),
            relativni_snizeni=round(100*(p1-p2)/p1,1) if p1>0 else '',jen_pred=b,jen_po=cc,p_mcnemar=binom_two(b,cc)))
    adj=holm([r['p_mcnemar'] for r in rows])
    for r,a in zip(rows,adj): r['p_holm']=round(a,5);r['p_mcnemar']=round(r['p_mcnemar'],5)
    C+=rows
with open(os.path.join(H,'tab_C_parova.csv'),'w') as f: w=csv.DictWriter(f,list(C[0]));w.writeheader();w.writerows(C)
print(len(A),len(C))
