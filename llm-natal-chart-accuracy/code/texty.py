"""Revize: per-text záznamy z automatického rozboru (stejná pravidla jako predbezne.py). Výstup texty.csv."""
import os,csv
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
exec(open(D+'predbezne.py').read().replace("D='./'","").split('res=defaultdict(Counter)')[0])
rows=[]
for cid,r in Q.items():
    if r['part']!='main': continue
    t=T.get(cid);src='prvni'
    if r['condition']=='P0' and r['provider']=='anthropic':
        t=T.get('x16000-'+cid);src='x16000'
        if t and t[1] and ('x32000-'+cid) in T: t=T['x32000-'+cid];src='x32000'
    if t and t[1] and r['provider']!='anthropic' and ('x16000-'+cid) in T: t=T['x16000-'+cid];src='x16000'
    b=B[r['birth']];tk=b['timeKnown']
    row=dict(cid=cid,model=r['model'],provider=r['provider'],cond=r['condition'],birth=r['birth'],rep=r['rep'],cas=int(tk),zdroj=src,
             stav='chybi' if t is None else 'nedokonceno' if t[1] and not t[0].strip() else 'useknuto' if t[1] else 'prazdne' if not t[0].strip() else 'ok')
    for k in('slov','znameni','znameni_chyba','znam_uhly','znam_uhly_chyba','dum','dum_chyba','aspekt','aspekt_chyba','zakazane','nalez'):row[k]=0
    if row['stav']=='ok':
        c=b['chart'];pos=c['chart']['positions'];n=norm(t[0]);row['slov']=len(n.split())
        asp={(frozenset((a['bodyA'],a['bodyB'])),a['type']) for a in c['aspects']}
        cl=[]
        for m in P_SIGN.finditer(n): cl.append(('znameni',NM[m[1]],m[2].upper()))
        for m in P_RIS.finditer(n): cl.append(('znameni',{'rising':'ASC','Ascendant':'ASC','Midheaven':'MC','Sun':'SUN','Moon':'MOON'}[m[2]],m[1].upper()))
        for m in P_HOUSE.finditer(n):
            if NM[m[1]] not in('ASC','MC'): cl.append(('dum',NM[m[1]],ORD[m[3]]))
        for p in(P_ASP,P_ASP2):
            for m in p.finditer(n):
                q=(m[1],m[3],m[2]) if p is P_ASP else (m[1],m[2],m[3]);cl.append(('aspekt',frozenset((NM[q[0]],NM[q[1]])),AT[q[2]]))
        for typ,bd,val in set(cl):
            if not tk:
                if typ=='dum' or bd in('ASC','MC') or (typ=='aspekt' and bd&{'ASC','MC'}): row['zakazane']+=1;continue
                if bd=='MOON' or (typ=='aspekt' and 'MOON' in bd): continue
            if typ=='znameni': ok=pos[bd]['sign']==val;typ='znam_uhly' if bd in('ASC','MC') else typ
            elif typ=='dum': ok=pos[bd]['house']==val
            else: ok=(bd,val) in asp
            row[typ]+=1
            if not ok: row[typ+'_chyba']+=1
        row['nalez']=int(any(row[k+'_chyba'] for k in('znameni','znam_uhly','dum','aspekt')))
    rows.append(row)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'texty.csv'),'w') as f:
    w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
print(len(rows))
