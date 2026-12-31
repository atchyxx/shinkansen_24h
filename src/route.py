# OpenStreetMapの新幹線の線路（raw/rail.json）と駅（raw/st.json）を、駅から駅へたどって1本の線にする。取得データのフォルダーで実行する
import json,math,heapq,collections,sys;sys.path.insert(0,'.')
from lines import LINES
D=json.load(open('raw/rail.json'))['elements'];W={e['id']:e for e in D if e['type']=='way'}
km=lambda a,b:math.hypot((a[0]-b[0])*111.32*math.cos(math.radians((a[1]+b[1])/2)),(a[1]-b[1])*110.97)
G=collections.defaultdict(dict)
for w in W.values():
    t=w['tags']
    if t.get('railway')!='rail':continue
    P=[(round(q['lon'],6),round(q['lat'],6)) for q in w['geometry']];f=1.5 if t.get('service') else 1
    for a,b in zip(P,P[1:]):
        d=km(a,b)*f
        if d<G[a].get(b,9e9):G[a][b]=G[b][a]=d
# 端どうしが離れている所をつなぐ（400m以内）
cell=collections.defaultdict(list)
for p in G:cell[int(p[0]*200),int(p[1]*200)].append(p)
def nb(p,r=1):return [q for i in range(-r,r+1) for j in range(-r,r+1) for q in cell[int(p[0]*200)+i,int(p[1]*200)+j]]
ends=[p for p in G if len(G[p])==1]
for p in list(G):                                     # 上下線の間は乗り移れるようにする
    for q in nb(p):
        d=km(p,q)
        if q!=p and d<.06 and q not in G[p]:G[p][q]=G[q][p]=d+.12
def seg(p,r=1.2):                                     # 途切れた端は、近くの線路の点へつなぐ
    for q in sorted((q for q in nb(p,3) if q!=p and q not in G[p] and km(p,q)<r),key=lambda q:km(p,q))[:12]:G[p][q]=G[q][p]=min(G[p].get(q,9e9),km(p,q)*1.3+.15)
for p in ends:seg(p)
S=collections.defaultdict(list)
for e in json.load(open('raw/st.json'))['elements']:
    c=e.get('center',e);S[e['tags']['name'].removesuffix('駅')].append((c['lon'],c['lat']))
OUT={}
for i,nm,col,st in LINES:
    st=st.split();rel=next(e for e in D if e['type']=='relation' and e['tags']['name']==nm);V={(round(q['lon'],6),round(q['lat'],6)) for m in rel['members'] if m['type']=='way' and m['ref'] in W and W[m['ref']]['tags'].get('railway')=='rail' for q in W[m['ref']]['geometry']}
    at=[];pos=[]
    for s in st:
        b=min(((km(p,q),q,p) for p in S.get(s,[]) for q in nb(p,2) if q in V),default=None)
        if not b:print('!! 駅なし',nm,s,len(S.get(s,[])));sys.exit(1)
        if b[0]>.35:print('! 駅が線路から',nm,s,round(b[0],2),'km')
        at.append(b[1]);pos.append(b[2])
    path=[at[0]];L=[0]
    for a,b in zip(at,at[1:]):
        h=[(0,a)];ds={a:0};pv={}
        while h:
            d,u=heapq.heappop(h)
            if u==b:break
            if d>ds[u]:continue
            for v,w in G[u].items():
                if d+w<ds.get(v,9e9):ds[v]=d+w;pv[v]=u;heapq.heappush(h,(d+w,v))
        if b not in ds:print('!! つながらない',nm,st[at.index(a)],st[at.index(b)]);path.append(b);L.append(L[-1]+km(a,b));continue
        r=[b]
        while r[-1]!=a:r.append(pv[r[-1]])
        r=r[::-1];L.append(L[-1]+sum(km(x,y) for x,y in zip(r,r[1:])));path+=r[1:]
        j=max(km(x,y) for x,y in zip(r,r[1:]))
        if L[-1]-L[-2]>1.35*km(a,b)+3:print('? 遠回り',nm,st[at.index(a)],st[at.index(b)],round(L[-1]-L[-2],1),'直線',round(km(a,b),1))
    OUT[i]=dict(name=nm,color=col,st=st,km=[round(x,1) for x in L],path=path);print(nm,round(L[-1],1),'km',len(path),'点')
json.dump(OUT,open('route.json','w'),ensure_ascii=False)

REAL=dict(tohoku=674.9,hokkaido=148.8,yamagata=148.6,akita=127.3,joetsu=269.5,hokuriku=470.6,tokaido=515.4,sanyo=553.7,kyushu=256.8,nishikyushu=66.0)
for k,v in OUT.items():
    j=max(km(a,b) for a,b in zip(v['path'],v['path'][1:]));print(v['name'],v['km'][-1],'実際 約',REAL[k],'差',round(v['km'][-1]-REAL[k],1),'最大の点間隔',round(j,2))
