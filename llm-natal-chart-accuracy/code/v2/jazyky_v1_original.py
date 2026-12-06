"""Jazyková část (P2): znamení uvedené ve větě musí patřit některému z řádků, které věta cituje.
Nezávislé na jazyku: kmeny názvů znamení + značky [E#]. Angličtina (main P2, stejných 10 narození, rep 1–2) jako srovnání."""
import json,re,glob
from collections import defaultdict,Counter
D='/Users/oslik/work/correlation-c/'
EN='ARIES TAURUS GEMINI CANCER LEO VIRGO LIBRA SCORPIO SAGITTARIUS CAPRICORN AQUARIUS PISCES'.split()
ST={'en':'Aries|Taurus|Gemini|Cancer|Leo\\b|Virgo|Libra|Scorpio|Sagittarius|Capricorn|Aquarius|Pisces',
'cs':'Beran|Býk|Blížen[ceců]|Ra[kc][aeuio]?\\w{0,3}\\b|L[ev]v?[auůiem]{0,3}\\b|Pann|V[áa]h(?:ách|ami|y|ám|\\b)|Štír|Střel[ce]|Kozoroh|Vodnář|Ryb',
'sk':'Baran|Býk|Blížen[ceco]|Rak|Lev|Pann|Váh|Škorpión|Strel[ce]|Kozorož|Vodnár|Ryb',
'pl':'Baran|Byk|Bliźni|Rak|Lw|Pann|Wag|Skorpion|Strzel[ce]|Koziorož|Wodnik|Ryb',
'de':'Widder|Stier|Zwilling|Krebs|Löwe|Jungfrau|Waage|Skorpion|Schütz|Steinbock|Wassermann|Fische',
'es':'Aries|Tauro|Géminis|Cáncer|Leo\\b|Virgo|Libra|Escorpio|Sagitario|Capricornio|Acuario|Piscis',
'fr':'Bélier|Taureau|Gémeaux|Cancer|Lion\\b|Vierge|Balance|Scorpion|Sagittaire|Capricorne|Verseau|Poissons',
'it':'Ariete|Toro\\b|Gemelli|Cancro|Leone|Vergine|Bilancia|Scorpione|Sagittario|Capricorno|Acquario|Pesci'}
ST['cs']='Beran|Býk|Blížen|Rak|Lv|Pann|Vah|Štír|Střelc|Kozoroh|Vodnář|Ryb';ST['pl']='Baran|Byk|Bliźni|Rak|Lw|Pann|Wag|Skorpion|Strzel|Koziorożc|Wodnik|Ryb';ST['sk']='Baran|Býk|Blížen|Rak|Lev|Pann|Váh|Škorpión|Streľc|Strelc|Kozorož|Vodnár|Ryb'
SX={l:[p for p in s.split('|')] for l,s in ST.items()}
SX['sk']=['Baran','Býk','Blížen','Rak','Lev|Lv','Pann','Váh','Škorpión','Stre[lľ]c','Kozoro','Vodnár','Ryb'];SX['cs'][4]='Lv|Lev\\b'
B={b['id']:b for b in json.load(open(D+'births.json'))}
T={}
for f in glob.glob(D+'results/*.jsonl'):
    for l in open(f):
        r=json.loads(l);c=r['custom_id']
        if not(c.startswith('lang-') or '-P2-' in c):continue
        if 'openai' in f.split('/')[-1]: T[c]=''.join(k.get('text','') for o in r['response']['body']['output'] if o['type']=='message' for k in o['content'])
        elif 'x16000' not in c and 'x32000' not in c: T[c]=''.join(k.get('text','') for k in r['result']['message']['content'])
for d in('results-openrouter-lang','results-openrouter'):
    for f in glob.glob(D+d+'/*.jsonl'):
        for l in open(f):
            try:r=json.loads(l)
            except ValueError:continue
            if '-P2-' in r['custom_id']: T[r['custom_id']]=r['response']['choices'][0]['message'].get('content') or ''
ORD='SUN MOON MERCURY VENUS MARS JUPITER SATURN URANUS NEPTUNE PLUTO NORTH_NODE ASC MC'.split()
def rows(bid):
    b=B[bid];pos=b['chart']['chart']['positions'];out={}
    n=0
    for k in ORD[:11]+(ORD[11:] if b['timeKnown'] else []): n+=1;out[n]=[k]
    for a in b['chart']['aspects']:
        if a['bodyA'] in pos and a['bodyB'] in pos and a['bodyA'] in ORD and a['bodyB'] in ORD: n+=1;out[n]=[a['bodyA'],a['bodyB']]
    return out,pos
R=defaultdict(Counter);ex=defaultdict(list)
for c,t in T.items():
    m=re.match(r'(lang|main)-(.+)-P2-(B\d+)-(\w\w)-r(\d)',c)
    if not m or m[3]>'B10' or m[5]=='3':continue
    if m[1]=='main' and m[4]!='en': continue
    if m[1]=='lang' and m[4]=='en':continue
    lg=m[4]; 
    if lg not in SX:continue
    rw,pos=rows(m[3]);x=R[m[2],lg];x['n']+=1
    u=re.sub(r'(\d)\.(?=\s+[a-zěščřžýáíéúůľťňĺŕôäłśćńóąę])',r'\1',t.replace('*',''))  # řadové číslovky „3. domě“
    u=re.sub(r'([.!?])((?:\s*\[E[\d, E]+\])+)',r'\2\1',u)  # odkaz za tečkou patří k předchozí větě
    for s in re.split(r'(?<=[.!?])\s+|\n+',u):
        ids=[int(i) for i in re.findall(r'E(\d+)',s)]
        if not ids:continue
        x['cit']+=len(ids);x['neex']+=sum(i not in rw for i in ids)
        sg={EN[i] for i,p in enumerate(SX[lg]) if re.search(r'(?<!\w)(?:'+p+')',s)}
        if not sg: continue
        ok={pos[k]['sign'] for i in ids if i in rw for k in rw[i]}
        x['vet']+=1
        if not sg<=ok: x['mimo']+=1;ex[m[2],lg].append((c,sorted(sg-ok),s[:150]))
ms=['claude-sonnet-5-5','gpt-6.1-sol','gpt-6.2-sol','google__gemma-4-26b-a4b-it','google__gemma-4-31b-it','mistralai__mistral-small-3.2-24b-instruct']
for m in ms:
    for lg in 'en cs sk pl de es fr it'.split():
        x=R[m,lg]
        if x['n']: print(m,lg,'n',x['n'],'vet se znamenim',x['vet'],'mimo citovane',x['mimo'],f"{100*x['mimo']/max(x['vet'],1):.1f}%",'| odkazu',x['cit'],'neexistuje',x['neex'])
import sys
if len(sys.argv)>1:
    for k in ex:
        if k[1]==sys.argv[1]:print(k,ex[k][:3])
