# Fish numbers and sizes for the lake guide, from the newest standard state survey of each lake (Minnesota DNR LakeFinder).
# "normal" is the DNR's own range for similar lakes: the middle half of them. Writes app/look/fish.json.
import json,pathlib
P=pathlib.Path(__file__).resolve().parent;SRC=P/'focus-inputs/surveys'
SP={'walleye':('WAE','gill'),'pike':('NOP','gill'),'crappie':('BLC','trap'),'sunfish':('BLG','trap'),'largemouth':('LMB','trap'),'smallmouth':('SMB','trap')}
out={}
for lake,ids in {'80003000':['80003000','29015700'],**{i:[i] for i in('80003400','80003700','80003900','29024900','29024800')}}.items():
    out[lake]=[]
    for i in ids:
        r=json.load(open(SRC/f'{i}.json'))['result'];s=max((s for s in r['surveys'] if s['surveyType']=='Standard Survey'),key=lambda s:s['surveyDate']);F={}
        for k,(c,g) in SP.items():
            rows=[x for x in s['fishCatchSummaries'] if x['species']==c and x['gear'] in('Standard gill nets','Standard trap nets')];rows.sort(key=lambda x:g not in x['gear'])
            if not rows:continue
            x=rows[0];q=x['quartileCount'].split('-');L=sorted(s['lengths'].get(c,{}).get('fishCount',[]))
            F[k]=dict(net=float(x['CPUE']),lo=float(q[0]) if len(q)==2 else None,hi=float(q[1]) if len(q)==2 else None,len=L)
        out[lake].append(dict(n=r['lakeName'],at=s['surveyDate'],fish=F))
(P.parent/'app/look/fish.json').write_text(json.dumps(out,separators=(',',':')))
for v in out.values():
    for l in v:print(l['n'],l['at'],{k:(f['net'],f['lo'],f['hi'],sum(c for _,c in f['len'])) for k,f in l['fish'].items()})
