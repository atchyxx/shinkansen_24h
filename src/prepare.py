# 線路・地形・推定ダイヤ → 路線・駅・全列車の位置データ   python3 -I prepare.py <取得データのフォルダー> <出力先>
import json,sys,os,glob,math,struct,collections
sys.dont_write_bytecode=True
SRC,OUT=sys.argv[1:3];sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import dia
K=30;EX=8                                             # 1 = 30km、高さは8倍に強調
LON0,LAT0=137.6,37.2;KX=math.cos(math.radians(LAT0))*111.32/K;KY=110.97/K
xy=lambda p:((p[0]-LON0)*KX,(p[1]-LAT0)*KY);STEP=.04;CELL=.11;dist=math.dist
RT=json.load(open(SRC+'/route.json'))
def simp(P,e):
    if len(P)<3:return P
    a,b=P[0],P[-1];n=dist(a,b);d=[abs((b[0]-a[0])*(a[1]-p[1])-(a[0]-p[0])*(b[1]-a[1]))/n if n else dist(a,p) for p in P];k=max(range(len(P)),key=d.__getitem__)
    return simp(P[:k+1],e)[:-1]+simp(P[k:],e) if d[k]>e else [a,b]
# ── 陸地：本州・北海道・九州・四国と主な島 ──
area=lambda P:abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(P,P[1:])))/2
g=next(f for f in json.load(open(SRC+'/raw/land.json'))['features'] if f['properties']['ADM0_A3']=='JPN')['geometry'];LAND=[]
for p in g['coordinates']:
    r=p[0];c=(sum(q[0] for q in r)/len(r),sum(q[1] for q in r)/len(r))
    if 128.3<c[0]<149.2 and 30.9<c[1]<45.7:
        P=[xy(q) for q in r]
        if area(P)>.055:LAND.append(simp(P[:len(P)//2],.006)[:-1]+simp(P[len(P)//2:],.006))
BOX=[min(q[0] for P in LAND for q in P)-.2,min(q[1] for P in LAND for q in P)-.2,max(q[0] for P in LAND for q in P)+.2,max(q[1] for P in LAND for q in P)+.2]
DEM={}
for f in glob.glob(SRC+'/raw/dem/*.txt'):
    a,b=map(int,os.path.basename(f)[:-4].split('-'));DEM[a,b]=[[0. if v=='e' else float(v) for v in l.split(',')] for l in open(f).read().split()]
MISS=collections.Counter();N7=128*256
def elev(q):                                          # 標高m（国土地理院 標高タイル、拡大率7）
    lo,la=q[0]/KX+LON0,math.radians(q[1]/KY+LAT0);u=(lo+180)/360*N7-.5;v=(1-math.asinh(math.tan(la))/math.pi)/2*N7-.5;i,j=int(u),int(v);f,g=u-i,v-j
    def e(a,b):
        t=DEM.get((a//256,b//256))
        if t is None:MISS[a//256,b//256]+=1;return 0.
        return max(0.,t[b%256][a%256])
    return (e(i,j)*(1-f)+e(i+1,j)*f)*(1-g)+(e(i,j+1)*(1-f)+e(i+1,j+1)*f)*g
Z=lambda q:elev(q)/1000/K*EX
# ── 路線 ──
OP=dict(tohoku=0,hokkaido=0,yamagata=0,akita=0,joetsu=0,hokuriku=0,tokaido=1,sanyo=1,kyushu=1,nishikyushu=1)
lines=[];LI={};KM={};LEN={}
for i,r in RT.items():
    P=[xy(p) for p in r['path']];cum=[0]
    for a,b in zip(P,P[1:]):cum.append(cum[-1]+dist(a,b))
    n=max(2,math.ceil(cum[-1]/STEP-1e-9)+1);Q=[];j=0
    for k in range(n):
        x=min(k*STEP,cum[-1])
        while j<len(cum)-2 and cum[j+1]<x:j+=1
        g=(x-cum[j])/((cum[j+1]-cum[j]) or 1);Q.append(tuple(P[j][m]*(1-g)+P[j+1][m]*g for m in(0,1)))
    # 駅は、道のりの割合で線路上に置く
    pos=[k/r['km'][-1]*cum[-1] for k in r['km']];z=[Z(q) for q in Q]
    for h in(8,5):z=[sum(z[max(0,a-h):a+h+1])/len(z[max(0,a-h):a+h+1]) for a in range(len(z))]
    z=[v+.012 for v in z];LI[i]=len(lines);KM[i]=dict(zip(r['st'],r['km']));LEN[i]=dict(zip(r['st'],pos));dia.ORD[i]=r['st']
    lines.append(dict(id=i,name=r['name'],op=OP[i],color=r['color'],inside=[1]*n,cars=16 if i in('tokaido','sanyo') else 10,path=[round(v*1000) for q,h in zip(Q,z) for v in(*q,h)],st=[[s,round(p*1000)] for s,p in zip(r['st'],pos)]))
# ── 推定ダイヤ ──
mi=lambda t:int(t[:2])*60+int(t[3:])
def leg(route,a,b):                                   # [(線,駅,駅)…] を下りの向きで返す
    r=[];on=False
    for l in dia.R[route]:
        S=dia.ORD[l]
        for p,q in zip(S,S[1:]):
            if p==a:on=True
            if on and (q in cut(l,route)):r.append((l,p,q))
            if q==b and on:return r
    raise SystemExit(f'経路がない {route} {a} {b}')
def cut(l,route):                                     # 途中の駅で別の線に移る場合は、そこまで
    R=dia.R[route];S=dia.ORD[l];k=R.index(l)
    if k+1<len(R):
        t=dia.ORD[R[k+1]][0]
        if t in S:return S[1:S.index(t)+1]
    return S[1:]
def times(name,G,stop,total):                         # 各駅の (着,発) を分で返す。最初の発車を0とする
    N=[G[0][1]]+[g[2] for g in G];Sx=set(N) if stop=='all' else {N[0],N[-1],*stop.split()};run=[];d=0;t=0
    for l,a,b in G:
        k=KM[l];t+=(k[b]-k[a])/(min(dia.vmax(l,a,b),dia.CAP.get(name,999))*.93)*60
        if b in Sx:run.append(t+1.8);t=0
    H=[n for n in N if n in Sx];m=len(H)-2;raw=sum(run);dw=1.
    if total:
        if total-raw-m>m*3.5 or stop=='all':dw=max(1,(total-raw)/m) if m else 0   # 各駅停車は、追い抜き待ちの停車を長くする
        f=(total-m*dw)/raw
        if not .8<f<1.35:print('!! 所要時間が合わない',name,N[0],N[-1],round(raw+m),total)
    else:f=1.04
    o=[(0,0)];c=0
    for k,r in enumerate(run):c+=r*f;o.append((c,c+(dw if k<len(run)-1 else 0)));c=o[-1][1]
    return H,o
TN=[''];TR=[];hub=collections.Counter();slot=collections.defaultdict(list);log=[];RUNS=collections.defaultdict(list);cnt=collections.Counter()
def place(name,G,H,o,t0,up):                          # 1本の列車を、路線ごとの動きに分けて入れる
    if name not in TN:TN.append(name)
    ev=dict(zip(H,o));e=o[-1][0]
    if up:ev={s:(e-d,e-a) for s,(a,d) in ev.items()}
    by=collections.OrderedDict()
    for l,a,b in G:by.setdefault(l,[a]).append(b)
    for l,S in by.items():
        # 線の境目で止まらない駅（通過）は、前後の停車駅の間を道のりで割って時刻を決める
        E=[]
        for s in S:
            if s in ev:E+=[(ev[s][0],LEN[l][s]),(ev[s][1],LEN[l][s])]
            elif s in(S[0],S[-1]):E.append((thru(G,ev,s),LEN[l][s]))
        E.sort(key=lambda q:(q[0],-q[1] if up else q[1]));E=[(round((t0+t-180)*60),p) for t,p in E];E=[q for k,q in enumerate(E) if k==0 or q!=E[k-1]]
        TR.append((LI[l],E,TN.index(name)));cnt[LI[l]]+=1
    for s in ev:hub[s]+=1
def thru(G,ev,s):
    c=0;at={G[0][1]:0}
    for l,a,b in G:c+=KM[l][b]-KM[l][a];at[b]=c
    P=sorted((at[k],v) for k,v in ev.items() if k in at);x=at[s];a=max((p for p in P if p[0]<x),key=lambda p:p[0]);b=min((p for p in P if p[0]>x),key=lambda p:p[0]);f=(x-a[0])/(b[0]-a[0])
    return a[1][1]+(b[1][0]-a[1][1])*f if a[1][1]<=b[1][0] else a[1][0]+(b[1][1]-a[1][0])*f
def free(key,t,lo,hi):                                # 始発駅で前の列車と3分あける
    for d in range(0,40):
        for x in(t+d,t-d):
            if lo<=x<=hi and all(abs(x-y)>=3 for y in slot[key]):slot[key].append(x);return x
    slot[key].append(t);return t
for name,rt,a,b,n,t1,t2,stop,total,src in dia.D:
    G=leg(rt,a,b);H,o=times(name,G,stop,total);dur=o[-1][0]
    for up in(0,1):
        hi=min(mi(t2),int(1440-dur));lo=max(360,min(mi(t1),hi));m=n[up];org=(G[-1][0],b) if up else (G[0][0],a)
        for k in range(m):
            t=free((*org,up),round(lo+(hi-lo)*(k+(.37 if m>4 else 0))/max(1,m-1+(.37 if m>4 else 0))) if m>1 else lo if not up else hi,360,int(1440-dur));place(name,G,H,o,t,up);RUNS[name,b,up].append((t,dict(zip(H,o)),dur))
    log.append((name,a,b,n,round(dur),src))
used=set()
for name,rt,a,b,n,host,dst,stop,total,src in dia.SPLIT:
    G=leg(rt,a,b);H,o=times(name,G,stop,total);dur=o[-1][0]
    for up in(0,1):
        C=[]                                          # 併結相手：分かれる駅に着く時刻
        for d in dst:
            for j,(t,ev,du) in enumerate(RUNS[host,d,up]):
                if a in ev:
                    x=t+(ev[a][1] if not up else du-ev[a][1])+(2 if not up else -dur-2)
                    if 360<=x and x+dur<=1440 and (host,d,up,j) not in used:C.append((x,(host,d,up,j)))
        C.sort();m=n[up];assert len(C)>=m,(name,b,up,len(C),m)
        for k in range(m):x,q=C[round(k*(len(C)-1)/max(1,m-1))];used.add(q);place(name,G,H,o,x,up)
    log.append((name,a,b,n,round(dur),src))
TR.sort(key=lambda t:t[1][0][0]);off=[0];tt=[];ss=[]
for li,e,_ in TR:
    assert all(p[0]<=q[0] for p,q in zip(e,e[1:])),e
    for t,p in e:assert 0<=t<=131070;tt.append(round(t/2));ss.append(round(p*1000))
    off.append(len(tt))
assert max(ss)<65536
with open(OUT+'/trips.bin','wb') as f:f.write(struct.pack('<2I',len(TR),len(tt))+struct.pack(f'<{len(off)}I',*off)+struct.pack(f'<{len(tt)}H',*tt)+struct.pack(f'<{len(ss)}H',*ss)+bytes(t[0] for t in TR)+bytes(t[2] for t in TR))
for k,l in enumerate(lines):l['n']=cnt[k]
G={}
for k,l in enumerate(lines):
    for nm,p in l['st']:
        j=min(round(p/40),len(l['path'])//3-1)*3;q=[v/1000 for v in l['path'][j:j+3]];s=G.setdefault(nm,dict(name=nm,x=round(q[0],3),y=round(q[1],3),z=round(q[2],3),n=hub[nm],lines=[]));s['lines'].append(k)
stations=sorted(G.values(),key=lambda s:-s['n'])
# ── 地形 ──
NX,NY=[int((BOX[k+2]-BOX[k])/CELL)+1 for k in(0,1)];INN=[[0]*NX for _ in range(NY)]
for P in LAND:                                        # 横1列ごとに陸の範囲を求める
    for j in range(NY):
        y=BOX[1]+j*CELL;X=sorted(a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]) for a,b in zip(P,P[1:]+P[:1]) if (a[1]>y)!=(b[1]>y))
        for a,b in zip(X[::2],X[1::2]):
            for i in range(max(0,math.ceil((a-BOX[0])/CELL)),min(NX,int((b-BOX[0])/CELL)+1)):INN[j][i]=1
MISS.clear();H=[[Z((BOX[0]+i*CELL,BOX[1]+j*CELL)) if INN[j][i] else 0. for i in range(NX)] for j in range(NY)];print('陸の標高が欠けた所',dict(MISS))
ND={}
for l in lines:
    P=l['path']
    for k in range(0,len(P),3):
        x,y,z=[v/1000 for v in P[k:k+3]];ci,cj=(x-BOX[0])/CELL,(y-BOX[1])/CELL
        for j in range(max(0,int(cj)-2),min(NY,int(cj)+4)):
            for i in range(max(0,int(ci)-2),min(NX,int(ci)+4)):
                d=math.hypot(i-ci,j-cj)*CELL
                if d<ND.get((i,j),(9,))[0]:ND[i,j]=(d,z)
for (i,j),(d,z) in ND.items():
    t=max(0,min(1,(d-.15)/.12));t=t*t*(3-2*t)
    if INN[j][i]:H[j][i]=max(0,min(H[j][i],z-.035)*(1-t)+H[j][i]*t)
cell=collections.defaultdict(list)                    # 海岸のすぐ外の格子点を、海岸線の上に動かす
for P in LAND:
    for a,b in zip(P,P[1:]+P[:1]):
        n=max(1,math.ceil(dist(a,b)/.03))
        for k in range(n):q=(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n);cell[int((q[0]-BOX[0])/CELL),int((q[1]-BOX[1])/CELL)].append(q)
snap=[]
for j in range(NY):
    for i in range(NX):
        if INN[j][i] or not any(INN[y][x] for y in range(max(0,j-1),min(NY,j+2)) for x in range(max(0,i-1),min(NX,i+2))):continue
        p=(BOX[0]+i*CELL,BOX[1]+j*CELL);c=[q for a in range(i-2,i+2) for b in range(j-2,j+2) for q in cell[a,b]];q=min(c,key=lambda q:dist(p,q)) if c else p;snap+=[j*NX+i,round(q[0],3),round(q[1],3)]
terrain=dict(x=round(BOX[0],3),y=round(BOX[1],3),cell=CELL,nx=NX,ny=NY,h=[round(v,3) for r in H for v in r],inn=[v for r in INN for v in r],snap=snap)
def ground(q):
    u,v=(q[0]-BOX[0])/CELL,(q[1]-BOX[1])/CELL;i,j=min(NX-2,max(0,int(u))),min(NY-2,max(0,int(v)));f,g=u-i,v-j
    return (H[j][i]*(1-f)+H[j][i+1]*f)*(1-g)+(H[j+1][i]*(1-f)+H[j+1][i+1]*f)*g
def drape(P,up):
    o=[]
    for a,b in zip(P,P[1:]):n=max(1,int(dist(a,b)/.12));o+=[(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n) for k in range(n)]
    return [(*q,ground(q)+up) for q in o+[P[-1]]]
def onland(P):                                        # 海の上の境は描かない
    r=[[]]
    for q in P:
        i,j=round((q[0]-BOX[0])/CELL),round((q[1]-BOX[1])/CELL)
        if INN[j][i]:r[-1].append(q)
        elif r[-1]:r.append([])
    return [c for c in r if len(c)>2]
rnd=lambda P:[round(v,3) for p in P for v in p];borders=[]
for f in json.load(open(SRC+'/raw/pref.json'))['features']:
    if 'JPN' in(f['properties'].get('ADM0_A3'),f['properties'].get('adm0_a3')):
        for c in([f['geometry']['coordinates']] if f['geometry']['type']=='LineString' else f['geometry']['coordinates']):borders+=[rnd(p) for p in onland(drape(simp([xy(q) for q in c],.02),.012))]
lakes=[]
for f in json.load(open(SRC+'/raw/lakes.json'))['features']:
    if f['properties'].get('name')=='Biwa Ko':P=simp([xy(q) for q in f['geometry']['coordinates'][0]][:-1],.006);lakes.append(dict(name='琵琶湖',z=round(max(ground(q) for q in P)*.35+Z(P[0])*.65+.03,3),p=rnd(P)))
def act(t):return sum(e[0][0]<=t<=e[-1][0] for _,e,_ in TR)
A=[act(k*600) for k in range(145)]
json.dump(dict(lines=lines,stations=stations,coast=[rnd([(*q,.004) for q in P+P[:1]]) for P in LAND],borders=borders,lakes=lakes,terrain=terrain,names=TN,active=A,box=[round(b,3) for b in BOX]),open(OUT+'/network.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
print('範囲',[round(b,1) for b in BOX],'格子',NX,NY,'陸',sum(map(sum,INN)),'最高',max(map(max,H)),'島',len(LAND),'境界',len(borders));print('列車',len(TR),'点',len(tt),'本数(3時から1時間ごと)',A[::6])
for r in log:print(*r)
v=[(abs(q[1]-p[1])*K/((q[0]-p[0])/3600),lines[l]['name'],TN[n]) for l,e,n in TR for p,q in zip(e,e[1:]) if q[1]!=p[1]];print('最速',sorted({(round(a),b,c) for a,b,c in v},reverse=True)[:4],'最遅',sorted({(round(a),b,c) for a,b,c in v})[:4])
print('各線',[(l['name'],l['n'],len(l['path'])//3) for l in lines],'時間帯',min(e[0][0] for _,e,_ in TR)/3600+3,max(e[-1][0] for _,e,_ in TR)/3600+3)
