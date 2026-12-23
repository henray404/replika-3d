"""Potong permukaan dasar menjadi bagian (panel, kaca, lampu, trim) memakai jiplakan foto. Hasil src/bagian.npz."""
import numpy as np, json
from garis3d import proyk,sinark,KM,T
from garis_foto import GARIS
from bodi import seg3,normal,G,kiri
z=np.load('src/bodi.npz'); V0=z['V']; T0=seg3(z['F']); N0=normal(V0,T0,np.where(np.abs(V0[:,1])<1e-9)[0])
def px(nm,rev=False):
    q=[(x+u/s,y+v/s) for x,y,s,l in GARIS[nm][3] for u,v in l]; return q[::-1] if rev else q
def tembak(v,uv):
    """Sinar foto -> titik di permukaan setengah kiri (terdekat ke kamera)."""
    c,d=sinark(v,np.array(uv,float)); a,b,e=(V0[T0[:,i]] for i in range(3)); H=[]
    for g in d:
        e1,e2=b-a,e-a; h=np.cross(g,e2); D=(e1*h).sum(1); D=np.where(np.abs(D)<1e-9,1e-9,D); s=c-a; u=(s*h).sum(1)/D; q=np.cross(s,e1); w=(q@g)/D; t=(e2*q).sum(1)/D; o=(u>-1e-6)&(w>-1e-6)&(u+w<1+1e-6)&(t>0)
        H.append(c+g*t[o].min() if o.any() else [np.nan]*3)
    H=np.array(H); return H[~np.isnan(H[:,0])]
def jarak(P,poly):
    """Jarak bertanda ke poligon tertutup, positif di dalam."""
    A=np.array(poly,float); lo,hi=A.min(0)-70,A.max(0)+70; o=((P>lo)&(P<hi)).all(1)   # di luar kotak cukup nilai tetap
    if not o.all():
        r=np.full(len(P),-70.); 
        if o.any(): r[o]=jarak(P[o],poly)
        return r
    B=np.roll(A,-1,0); d=B-A; ap=P[:,None]-A[None]; t=np.clip((ap*d).sum(-1)/((d*d).sum(-1)+1e-12),0,1); m=np.sqrt(((ap-t[...,None]*d)**2).sum(-1)).min(1)
    c=(A[None,:,1]>P[:,None,1])!=(B[None,:,1]>P[:,None,1]); xi=A[:,0]+(P[:,None,1]-A[:,1])*d[:,0]/np.where(np.abs(d[:,1])<1e-12,1e-12,d[:,1]); return np.where((c&(P[:,None,0]<xi)).sum(1)%2==1,m,-m)
def luwes(poly,maks=38,ulang=2):
    """Potong sudut tumpul (Chaikin) supaya jiplakan garis patah menjadi lengkung; sudut tajam dibiarkan."""
    A=np.array(poly,float)
    for _ in range(ulang):
        a,b=np.roll(A,1,0),np.roll(A,-1,0); u,v=A-a,b-A; lu,lv=np.linalg.norm(u,axis=1),np.linalg.norm(v,axis=1); s=np.degrees(np.arccos(np.clip((u*v).sum(1)/(lu*lv+1e-9),-1,1))); O=[]
        for i in range(len(A)): O+= [A[i]-u[i]*min(.25,60/(lu[i]+1e-9)),A[i]+v[i]*min(.25,60/(lv[i]+1e-9))] if 2<s[i]<maks else [A[i]]
        A=np.array(O)
    return A
# ---------- poligon ----------
DLO=[(1135,949),(1162,923),(1200,898),(1238,876),(1275,856.7),(1300,841.7),(1350,817),(1400,794),(1450,775),(1500,758),(1550,744),(1600,733),(1650,724),(1700,719),(1750,716.7),(1800,715.7),(1850,716),(1900,717),(1950,719),(2000,722),(2050,726.7),(2100,732.5),(2150,741.7),(2200,751.7),(2250,764),(2300,781),(2350,801),(2400,824),(2430,839),(2442,847),(2446,854),(2442,860),(2430,864),(2400,871.7),(2350,880.7),(2300,887),(2275,890),(2200,896),(2150,900),(2100,902.7),(1950,908.7),(1850,914),(1735,918),(1600,923),(1450,929),(1310,938),(1250,940.5),(1200,944)]
KACA1=[(1326,929),(1311,906),(1280,872),(1297,858),(1350,830),(1400,807),(1450,788),(1500,770.7),(1550,756),(1600,745),(1650,736.7),(1700,731),(1737,729.5),(1723,780),(1702,870),(1693,910),(1600,913.5),(1500,918),(1400,924)]
KACA2=[(1812,728),(1850,728),(1900,729.5),(1950,731),(2000,734),(2050,738),(2100,745),(2151,753),(2182,807),(2223,883.5),(2100,894),(1950,901.5),(1850,906),(1782,909),(1792,860),(1807,780)]
KACA3=[(2206,765),(2250,776),(2290,789),(2330,804),(2380,829),(2410,843),(2418,850),(2410,857),(2340,868),(2274,881),(2240,822)]
AMBANG=[(1000,1339),(1055,1338),(1128,1334),(1213,1330),(1300,1327),(1450,1321),(1550,1317.7),(1717,1312),(1780,1310.7),(1830,1310),(1867,1312),(1900,1318),(1947,1332.7),(1970,1340),(2000,1350),(2017,1355),(2080,1353.5),(2300,1353.5),(2300,1600),(2250,1600),(1000,1600)]
LAMPU_D=[(1212.5,903),(1250,885),(1300,860),(1350,840),(1410,822.5),(1470,811.5),(1550,804),(1625,800),(1700,798.5),(1765,800),(1787.5,805),(1796,815),(1794,830),(1780,860),(1755,895),(1725,932.5),(1700,952.5),(1665,962.5),(1600,969),(1500,974),(1465,972.5),(1447.5,965),(1444,959),(1460,954),(1550,947.5),(1640,940),(1680,932.5),(1705,917.5),(1720,902.5),(1722.5,892.5),(1650,897.5),(1550,903.5),(1450,908),(1350,910),(1250,910)]
DRL=[(1458,960),(1480,956),(1550,952),(1640,946),(1682,934),(1672,951),(1640,960),(1500,966),(1470,966)]
GARIS_L=[(1253,901),(1500,892.5),(1725,880),(1728,883.5),(1500,896),(1255,904)]
TRIM_D=[(1797,1329),(1618,1336),(1503,1336),(1476,1333),(1408,1297),(1329,1257),(1282,1237),(1203,1214),(1124,1198),(1061,1191),(900,1187),(700,1188),(600,1195),(540,1215),(300,1300),(300,1700),(1797,1700)]
TRIM_B=px('difuser')+[(1400,1311),(1470,1326),(1548,1338),(1548,1700),(200,1700),(200,1300)]
LAMPU_B=px('lampu_blk_atas')+px('lampu_blk_bawah')
BAGASI=[(1388,645)]+px('bagasi_atas')[1:]+px('bagasi_sudut')+px('bagasi')+[(440,760),(420,690),(560,655),(650,643.5)]+px('kaca_blk_bawah')[::-1][1:-1]
SLIT=[(1090,1048),(1104,1048),(1136,1105),(1161,1168),(1157,1190),(1128,1237),(1122,1240),(1148,1187),(1151,1170),(1127,1112)]
KAP_D=[(400,870),(645,878),(700,880.5),(764,882.6),(966,890),(1056,895.8),(1068,899.5),(1080,904),(1124,905.8),(1180,903.5),(1218,901),(1400,880),(1900,700),(2200,300),(400,300)]
s26=lambda L,x,y,s: [(x+u/s,y+v/s) for u,v in L]
VENT=s26([(80,88),(130,72),(185,62),(188,75),(180,160),(165,178),(165,215),(185,232),(243,395),(235,400),(155,408),(140,400),(62,232),(60,190),(70,110)],2080,810,2.6)
KISI=s26([(165,258),(200,205),(270,150),(350,133),(560,145),(1000,190),(1200,210),(1300,240),(1420,320),(1500,376),(1300,355),(1000,323),(700,293),(400,268)],420,1120,1.7)
DIFU=s26([(95,130),(150,82),(300,80),(560,88),(900,95),(1100,112),(1240,128),(1300,160),(1400,280),(1530,400),(1400,425),(1000,395),(700,375),(300,360),(100,330)],340,1040,1.6)
REL=[(1195,395),(1177,460),(1167,520),(1160,585),(1155,652),(1152,735),(1150,805)]
def rantai():
    ks=kiri(G['kaca_dpn_sisi']); ks=ks[np.argsort(ks[:,0])]; kb=kiri(G['kaca_dpn_bawah']); kb=kb[kb[:,1]<-240]; kb=kb[np.argsort(-kb[:,1])]; bs=kiri(G['kaca_blk_sisi']); bs=bs[np.argsort(bs[:,0])]; bb=kiri(G['kaca_blk_bawah'])
    r=tembak_m('atas1',REL); r=r[np.argsort(r[:,0])]; r=r[(r[:,0]>ks[-1,0]+60)&(r[:,0]<bs[0,0]-60)]
    bb=bb[(bb[:,1]>-600)&(bb[:,1]<-60)] if (bb[:,1]<-60).any() else bb; bb=bb[np.argsort(bb[:,1])]
    hal=lambda A,ax,g: np.stack([np.polyval(np.polyfit(A[:,ax]/1000,A[:,i],g),np.linspace(A[0,ax],A[-1,ax],40)/1000) if i!=ax else np.linspace(A[0,ax],A[-1,ax],40) for i in range(3)],1)
    kk=np.r_[kb*[1,-1,1],kb]; kb=hal(kk[np.argsort(kk[:,1])],1,6); kb=kb[kb[:,1]<=0][::-1]; bb=np.r_[bb,bb*[1,-1,1]]; bb=hal(bb[np.argsort(bb[:,1])],1,4); bb=bb[bb[:,1]<=0]
    sm=hal(np.r_[ks[2:],r,bs],0,7); kb[0,1]=0; return np.r_[kb*[1,1,1],sm,bb[bb[:,1]>-600],[[bb[-1,0],0,bb[-1,2]]]]
def tembak_m(v,uv):
    """Seperti tembak, tetapi foto memperlihatkan sisi kanan: sinar dicerminkan ke setengah kiri."""
    import garis3d; garis3d.KANAN.add(v); h=tembak(v,uv); garis3d.KANAN.discard(v); return h
AT=rantai()
kd=np.array(G['kap_depan']); kd=kiri(kd); kd=kd[np.argsort(-kd[:,1])]; ks_=kiri(G['kap_samping'])
KAP=np.r_[[[-1000,0,657],[-1000,-420,657],[-760,-470,657],[-600,-600,700],[-480,-740,760]],ks_,[[560,-845,940]],AT[:40][AT[:40,0]<492][::-1]]
P1,P2,P3=(G[k] for k in ('pintu1','pintu2','pintu3'))
gb=G['gap_bumper_blk']; gd=G['gap_bumper_dpn']; ld=G['lengkung_depan']; lb=G['lengkung_belakang']
xz=lambda A: [(p[0],p[2]) for p in A]
def foto(v,poly,kotak=(-9e9,9e9)):
    poly=luwes(poly); sk=np.exp(KM[v]['c'][0])/np.linalg.norm(np.array(KM[v]['c'][4:7])-[1400,0,700])
    def f(P):
        r=np.full(len(P),-500.); o=(P[:,0]>kotak[0])&(P[:,0]<kotak[1]); r[o]=jarak(proyk(v,P[o]),poly)/sk; return r
    return f
sisi=lambda poly: (lambda q: (lambda P: jarak(P[:,[0,2]],q)))(luwes(poly))
atas=lambda poly: (lambda P: np.where(P[:,2]>560,jarak(np.c_[P[:,0],np.abs(P[:,1])],[(poly[0][0],-200)]+[(a[0],abs(a[1])) for a in poly]+[(poly[-1][0],-200)]),-500))
def lubang(A,zb=100):
    A=np.array(xz(A)); o=np.argsort(np.arctan2(A[:,1]-335,-(A[:,0]-A[:,0].mean()))); A=A[np.argsort(np.unwrap(np.arctan2(A[:,1]-250,-(A[:,0]-np.median(A[:,0])))))] ; return [(A[0,0],zb)]+[tuple(a) for a in A]+[(A[-1,0],zb)]
R=dict(
 roda_d=sisi(lubang(ld)), roda_b=sisi(lubang(lb)),
 kaca_atas=atas(AT), kap=lambda P: np.minimum(atas(KAP)(P),np.where(P[:,0]<-480,jarak(proyk('depan34b',P),KAP_D)/.7,500.)),
 lampu_d=foto('depan34b',LAMPU_D,(-900,-150)), drl=foto('depan34b',DRL,(-900,-150)), garis_l=lambda P: np.full(len(P),-500.),
 intake=foto('depan34b',px('intake'),(-900,-300)), trim_d=foto('depan34b',TRIM_D,(-1000,-300)),
 dlo=foto('samping',DLO), kaca1=foto('samping',KACA1), kaca2=foto('samping',KACA2), kaca3=foto('samping',KACA3), ambang=foto('samping',AMBANG,(300,2600)),
 lampu_b=foto('belakang34a',LAMPU_B,(3250,4100)), bagasi=foto('belakang34a',BAGASI,(3250,4100)), trim_b=foto('belakang34a',TRIM_B,(3200,4100)),
 bumper_d=sisi([(-1100,0),(-1100,705),(-440,705),(-440,648)]+[p for p in xz(gd) if p[0]>-450]+[(-150,676),(-150,0)]),
 bumper_b=sisi([(3100,0),(3100,560)]+xz(gb)[::-1]+[(3400,905),(4200,905),(4200,0)]),
 depan_atap=lambda P: np.where(P[:,2]>1000,1318-3.2e-4*P[:,1]**2-P[:,0],-500.) , blk_atap=lambda P: np.where(P[:,2]>1000,P[:,0]-(2790-1.0e-4*P[:,1]**2),-500.),
 vent=foto('depan34b',VENT,(330,620)), kisi=foto('depan34b',KISI,(-1000,-300)), difu=foto('belakang34a',DIFU,(3500,4100)),
 frit=lambda P: atas(AT)(P)-42, slit=foto('belakang34b',SLIT,(3200,4000)),
 pintu1=sisi([(577,935),(600,1000),(600,1600)]+[(-2000,1600)]+[(-2000,0)]+[(585,0)]+xz(P1)[::-1]),   # di depan pintu depan
 pintu2=sisi([(-2000,0),(-2000,1600),(1790,1600),(1787,1386)]+xz(P2)+[(1676,0)]),              # di depan garis pilar B
 pintu3=sisi([(-2000,0),(-2000,1600),(2580,1600),(2580,1342)]+xz(P3)+[(2100,238),(2000,0)]),
)
# ---------- mesin potong ----------
def bagi_dekat(P,N,Tr,fs,h,daerah=()):
    """Haluskan segitiga yang dilewati garis potong: rusuk ditandai, pola 1/2/3 rusuk, titik baru di permukaan halus (PN)."""
    F=np.array([f(P) for f in fs]).T; e=np.stack([Tr[:,[0,1]],Tr[:,[1,2]],Tr[:,[2,0]]],1); L=np.linalg.norm(P[e[...,0]]-P[e[...,1]],axis=2); m=L.max(1); g=F[Tr]; lewat=((g.min(1)<=.3*m[:,None])&(g.max(1)>=-.3*m[:,None])).any(1)
    es=np.sort(e.reshape(-1,2),1); u,iv=np.unique(es,axis=0,return_inverse=True); iv=iv.reshape(-1,3); t=np.zeros(len(u),bool); t[iv[lewat][L[lewat]>h]]=1; c=P[Tr].mean(1)
    for f,hd in daerah: o=f(c); t[iv[o][L[o]>hd]]=1
    id=np.full(len(u),-1); id[t]=len(P)+np.arange(t.sum()); a,b=u[t].T; q=(P[a]+P[b])/2; w=((P[b]-P[a])*N[a]).sum(1)[:,None]*N[a]-((P[b]-P[a])*N[b]).sum(1)[:,None]*N[b]; q=q-w*.125; n=N[a]+N[b]; n/=np.linalg.norm(n,axis=1)[:,None]
    P=np.r_[P,q]; N=np.r_[N,n]; M=id[iv]; O=[]; k=(M>=0).sum(1); O.append(Tr[k==0])
    for r in range(3):
        T_=np.roll(Tr,-r,1); M_=np.roll(M,-r,1); s=(k==1)&(M_[:,0]>=0); a,b,c=T_[s].T; x=M_[s,0]; O+= [np.c_[a,x,c],np.c_[x,b,c]]
        s=(k==2)&(M_[:,0]<0); a,b,c=T_[s].T; y,zz=M_[s,1],M_[s,2]; O+=[np.c_[a,b,y],np.c_[a,y,zz],np.c_[zz,y,c]]
    s=k==3; a,b,c=Tr[s].T; x,y,zz=M[s].T; O+=[np.c_[a,x,zz],np.c_[x,b,y],np.c_[zz,y,c],np.c_[x,y,zz]]; return P,N,np.concatenate(O)
def iris(P,N,Tr,f):
    """Belah segitiga tepat di f=0; titik yang sudah dekat garis ditempelkan."""
    v=f(P); e=np.sort(np.concatenate([Tr[:,[0,1]],Tr[:,[1,2]],Tr[:,[2,0]]]),1); L=np.full(len(P),1e9); np.minimum.at(L,e.ravel(),np.repeat(np.linalg.norm(P[e[:,0]]-P[e[:,1]],axis=1),2)); v[np.abs(v)<.06*L]=0
    u,iv=np.unique(e,axis=0,return_inverse=True); iv=iv.reshape(3,-1).T; t=v[u[:,0]]*v[u[:,1]]<0; a,b=u[t].T; w=(v[a]/(v[a]-v[b]))[:,None]
    for _ in range(4): q=P[a]*(1-w)+P[b]*w; fq=f(q); s=np.sign(fq)==np.sign(v[a]); w=np.clip(w+ (fq/(np.abs(v[a])+np.abs(v[b])))[:,None]*np.sign(v[a])[:,None],.02,.98)
    n=N[a]*(1-w)+N[b]*w; n/=np.linalg.norm(n,axis=1)[:,None]; id=np.full(len(u),-1); id[t]=len(P)+np.arange(t.sum()); P=np.r_[P,P[a]*(1-w)+P[b]*w]; N=np.r_[N,n]; M=id[iv]; k=(M>=0).sum(1); O=[Tr[k==0]]
    for r in range(3):
        T_=np.roll(Tr,-r,1); M_=np.roll(M,-r,1); s=(k==1)&(M_[:,0]>=0); a,b,c=T_[s].T; x=M_[s,0]; O+=[np.c_[a,x,c],np.c_[x,b,c]]
        s=(k==2)&(M_[:,0]<0); a,b,c=T_[s].T; y,zz=M_[s,1],M_[s,2]; O+=[np.c_[a,b,y],np.c_[a,y,zz],np.c_[zz,y,c]]
    return P,N,np.concatenate(O)
def bersihkan(P,Tr,lb,luas=250):
    """Serpihan kecil hasil perpotongan dua garis ikut label tetangganya."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    e=np.sort(np.concatenate([Tr[:,[0,1]],Tr[:,[1,2]],Tr[:,[2,0]]]),1); t=np.tile(np.arange(len(Tr)),3); o=np.lexsort(e.T); e,t=e[o],t[o]; s=(e[1:]==e[:-1]).all(1); a,b=t[:-1][s],t[1:][s]; ar=np.linalg.norm(np.cross(P[Tr[:,1]]-P[Tr[:,0]],P[Tr[:,2]]-P[Tr[:,0]]),axis=1)/2; lb=lb.copy()
    for _ in range(2):
        q=lb[a]==lb[b]; _,k=cc(coo_matrix((np.ones(q.sum()),(a[q],b[q])),shape=(len(Tr),)*2),False); kecil=(np.bincount(k,ar)<luas)[k]
        for x,y in ((a,b),(b,a)): m=kecil[x]&~kecil[y]&~q; ke=dict(zip(k[x[m]],lb[y[m]])); i=np.where(kecil)[0]; lb[i]=[ke.get(k[j],lb[j]) for j in i]
    return lb
def potong(h=11):
    P,N,Tr=V0.copy(),N0.copy(),T0.copy(); fs=list(R.values())
    import ukir; bantu=ukir.garis_bantu()
    for _ in range(4): P,N,Tr=bagi_dekat(P,N,Tr,fs+bantu,h,ukir.daerah())
    for f in fs: P,N,Tr=iris(P,N,Tr,f)
    c=P[Tr].mean(1); D={k:f(c)>0 for k,f in R.items()}; ar=np.linalg.norm(np.cross(P[Tr[:,1]]-P[Tr[:,0]],P[Tr[:,2]]-P[Tr[:,0]]),axis=1); lb=np.full(len(Tr),'panel_samping',dtype='U20')
    def s(m,n): lb[m]=n
    s(~D['pintu3'],'panel_samping'); s(D['pintu3']&~D['pintu2'],'pintu_blk'); s(D['pintu2']&~D['pintu1'],'pintu_dpn'); s(D['pintu1'],'fender')
    s(~D['dlo']&(c[:,0]>600)&(c[:,2]>np.interp(c[:,0],ZT[0],ZT[1])),'panel_samping')
    s(D['bumper_b'],'bumper_blk'); s(D['bumper_d'],'bumper_dpn'); s(D['kap'],'kap'); s(D['bagasi'],'bagasi'); s(D['trim_b'],'trim_blk'); s(D['trim_d'],'trim_dpn'); s(D['intake'],'intake'); s(D['ambang'],'ambang'); s(D['slit'],'trim_blk'); s(D['vent'],'ventilasi'); s(D['kisi']&D['trim_d'],'kisi'); s(D['difu']&D['trim_b'],'kisi')
    s(D['lampu_b'],'lampu_blk'); s(D['lampu_d'],'lampu_dpn'); s(D['drl']|D['garis_l'],'drl'); s(D['dlo'],'trim_jendela'); s(D['kaca1'],'kaca_pintu_dpn'); s(D['kaca2'],'kaca_pintu_blk'); s(D['kaca3'],'kaca_segitiga')
    s(D['kaca_atas'],'kaca_atas'); k=D['kaca_atas']; s(k&D['depan_atap'],'kaca_dpn'); s(k&D['blk_atap'],'kaca_blk'); s(k&~D['frit']&(D['depan_atap']|D['blk_atap']),'bingkai_kaca')
    lb=bersihkan(P,Tr,lb); buang=D['roda_d']|D['roda_b']|(ar<1e-6); return P,N,Tr[~buang],lb[~buang]   # P,N permukaan dasar; lekuk dipasang per bagian
_q=tembak('samping',DLO); _i=int(np.argmax(_q[:,0])); _a,_b=_q[:_i+1],_q[_i:][::-1]; _g=np.linspace(_q[0,0]+2,_q[_i,0]-2,60); ZT=(_g,(np.interp(_g,_a[:,0],_a[:,2])+np.interp(_g,_b[:,0],_b[:,2]))/2)   # tengah jendela: di atasnya rel atap, di bawahnya pintu
PANEL='kap fender pintu_dpn pintu_blk panel_samping bumper_dpn bumper_blk bagasi'.split()
def rata_tepi(D,b,v,n=6):
    """Ratakan arah tarik sepanjang garis tepi supaya bibir celah tidak bergerigi."""
    id=np.zeros(v.max()+1,int); id[v]=np.arange(len(v)); a,c=id[b[:,0]],id[b[:,1]]
    for _ in range(n):
        D/=np.linalg.norm(D,axis=1)[:,None]+1e-9; S=D.copy(); np.add.at(S,a,D[c]); np.add.at(S,c,D[a]); D[:]=S
def berflensa(P,N,Tr,tarik,dalam):
    """Tarik tepi bagian menjauhi garis potong lalu lipat ke dalam, sehingga celah antarpanel punya kedalaman."""
    u,ix=np.unique(Tr,return_inverse=True); P=P[u].copy(); N=N[u].copy(); Tr=ix.reshape(-1,3); e=np.concatenate([Tr[:,[0,1]],Tr[:,[1,2]],Tr[:,[2,0]]]); k=np.sort(e,1); q,iv,c=np.unique(k,axis=0,return_inverse=True,return_counts=True); b=e[c[iv.ravel()]==1]; b=b[~((np.abs(P[b[:,0],1])<.05)&(np.abs(P[b[:,1],1])<.05))]
    if not len(b): return P,N,Tr,None
    t=P[b[:,1]]-P[b[:,0]]; t/=np.linalg.norm(t,axis=1)[:,None]+1e-9; d=np.cross((N[b[:,0]]+N[b[:,1]])/2,t); D=np.zeros_like(P); 
    for i in (0,1): np.add.at(D,b[:,i],d)
    v=np.unique(b); D=D[v]; rata_tepi(D,b,v); D/=np.linalg.norm(D,axis=1)[:,None]+1e-9; ct=np.abs(P[v,1])<.05; D[ct,1]=0; P[v]+=D*tarik; n=len(P); m=len(v); id=np.full(n,-1); id[v]=np.arange(m)
    A=P[v]; B=A-N[v]*dalam+D*dalam*.12; nl=N[v]-.35*D; nl/=np.linalg.norm(nl,axis=1)[:,None]; a,c_=id[b[:,0]],id[b[:,1]]; return P,N,Tr,(np.r_[A,B],np.r_[nl,-D],np.r_[np.c_[a,a+m,c_],np.c_[c_,a+m,c_+m]])
if __name__=='__main__':
    import time,ukir; t=time.time(); P,N,Tr,lb=potong(); H={}; CL=[]
    for k in np.unique(lb):
        u,ix=np.unique(Tr[lb==k],return_inverse=True); p,n=ukir.terapkan(P[u],N[u],ceruk=k not in PANEL); p,n,t_,cl=berflensa(p,n,ix.reshape(-1,3),*((1.7,14) if k in PANEL else (.6,.5) if k.startswith('kaca') or k=='bingkai_kaca' else (.6,8))); H['P_'+k]=p; H['N_'+k]=n; H['T_'+k]=t_
        if cl is not None and k in PANEL: CL.append(cl)
    n_=np.cumsum([0]+[len(c[0]) for c in CL]); H['P_celah']=np.concatenate([c[0] for c in CL]); H['N_celah']=np.concatenate([c[1] for c in CL]); H['T_celah']=np.concatenate([c[2]+k for c,k in zip(CL,n_)])
    c=V0[T0].mean(1); m=~((R['roda_d'](c)>-25)|(R['roda_b'](c)>-25)|(R['kaca_atas'](c)>-12)|(R['dlo'](c)>-10)|(R['intake'](c)>0)|(R['trim_d'](c)>0)|(R['trim_b'](c)>0)|(R['vent'](c)>0)); import ukir; H['P_rangka']=V0+N0*(np.minimum(ukir.ukir(V0),0)-17)[:,None]; H['N_rangka']=N0; H['T_rangka']=T0[m]; np.savez('src/bagian.npz',**H); print(len(Tr),round(time.time()-t,1),'s',{k:int((lb==k).sum()) for k in np.unique(lb)})
