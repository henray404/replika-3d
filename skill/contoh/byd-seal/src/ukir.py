"""Lekuk halus bodi sebagai pergeseran searah normal (mm, positif = keluar): pintu, bahu, kap, moncong, bemper belakang. Dipakai setengah kiri (y<=0)."""
import numpy as np, json
from garis3d import proyk,KM
_G={k:np.array(v,float) for k,v in json.load(open('src/garis3d.json')).items()}
ss=lambda t: (lambda t: t*t*(3-2*t))(np.clip(t,0,1))
lunak=lambda t,r: (t+np.sqrt(t*t+r*r))/2      # max(t,0) dengan jari-jari r
def _kurva(k,ax=0,ay=2):
    q=_G[k]; q=q[np.argsort(q[:,ax])]; g=np.linspace(q[0,ax],q[-1,ax],24); return np.polyfit(q[:,ax]/1000,q[:,ay],6)
_k=_kurva('karakter'); _b=_kurva('bahu')
zl=lambda x: np.interp(x,[300,587,1200,1795,2373,2600],[272,287,322,355,390,402])
zk=lambda x: np.polyval(_k,np.clip(x,430,2586)/1000)
zb=lambda x: np.polyval(_b,np.clip(x,582,3480)/1000)
def _pintu(P):
    x,y,z=P.T; s=ss((-y-640)/120)*ss((z-180)/40)
    t=z-zl(x); m=ss((x-330)/260)*ss((2560-x)/160); A=np.interp(x,[560,1000,1600,2000,2300,2480],[0,7,13,14,8,0]); h=np.interp(x,[600,1130,1850,2300],[60,85,110,95])
    d=-.20*lunak(-t,5)*m+A*np.where(t>0,1-ss(t/h),1)
    t=z-zk(x); m=ss((x-440)/200)*ss((2600-x)/300); d+=-(.23*lunak(t,4)*(1-ss((t-20)/105)))*m
    t=z-zb(x); m=ss((x-560)/80)*ss((3480-x)/250); d+=-1.6*m*(.5+.5*np.tanh(t/3.5))*(1-ss(t/45)); return d*s
yc=lambda x: np.interp(x,[-720,-400,0,350],[255,300,345,385])
lk=lambda x: np.interp(x,[-720,-200,350],[22,36,56])
def _kap(P):
    x,y,z=P.T; a=np.abs(y); D=17*ss((x+700)/450)*ss((560-x)/120)*(z>560); return D*(1-ss((a-yc(x))/lk(x)))*(np.clip(a/yc(x),0,1)**1.5)
def _moncong(P):
    x,y,z=P.T; a=np.abs(y); t=z-(576-.05*a); return 6*np.exp(-(np.sqrt(t*t+64)-8)/26)*ss((640-a)/250)*ss((-560-x)/60)
TEPI=np.array([(300,1010),(450,1022),(520,1036),(650,1046),(800,1049),(840,1042),(858,1032),(930,1026),(1000,1022),(1060,1021),(1085,1030),(1105,1047),(1135,1105),(1160,1168),(1157,1190),(1127,1238),(1092,1258)],float)
def lekuk(P):
    """Koordinat foto ae-7 dan jarak (mm) ke tepi lekuk bemper belakang, positif di dalam."""
    from bagian import jarak
    u=proyk('belakang34b',P); return u,jarak(u,np.r_[TEPI,[(975,1262),(900,1500),(300,1500)]])/.572
def _belakang(P):
    d=np.zeros(len(P)); o=(P[:,0]>3280)&(P[:,2]<900); 
    if not o.any(): return d
    u,s=lekuk(P[o]); U,V=u.T; vt=np.interp(U,TEPI[:10,0],TEPI[:10,1]); vc=np.interp(U,[300,500,800,860,950,1045],[1060,1085,1092,1092,1076,1046]); D=np.interp(U,[600,850,1000,1080],[4,9,20,27])
    low=1-ss((V-1172)/86); rak=np.clip(1-(V-vt)/np.maximum(vc-vt,1),0,1)**1.6*ss((1050-U)/60); d[o]=-ss(s/19)*(D*low+13*rak)*(s>0); return d
def _tonjol(P):
    """Bibir bemper belakang: titik paling belakang mobil, diukur dari siluet foto samping."""
    x,y,z=P.T; return 16*np.exp(-((z-590)/75)**2)*ss((x-3600)/200)*ss((820+y)/220)
def _dalam(P):
    """Ceruk: lubang udara, kisi depan, difuser, ventilasi fender."""
    import bagian as b; d=np.zeros(len(P)); L4=s_L4()
    d-=9*ss(b.R['intake'](P)/4)+42*ss(b.foto('depan34b',L4,(-900,-300))(P)/45)*(b.R['intake'](P)>0)
    d-=np.where(P[:,0]<0,60*ss(np.minimum(b.R['kisi'](P),b.R['trim_d'](P))/22),0); d-=np.where(P[:,0]>3400,65*ss(np.minimum(b.R['difu'](P),b.R['trim_b'](P))/26),0); d-=7*ss(b.R['vent'](P)/3); d-=2.0*ss(b.R['dlo'](P)/3); return d
LIN=[[(x/2.6+1260,y/2.6+990) for x,y in L] for L in (
 [(362,117),(300,180),(200,285),(155,330),(147,355),(165,385),(250,430),(400,505),(560,580),(680,630),(760,652),(830,660),(960,660),(1085,655)],
 [(436,122),(370,185),(270,290),(235,330),(226,352),(245,380),(330,428),(480,500),(620,565),(730,605),(800,620),(900,624),(1065,618)],
 [(498,128),(430,190),(340,285),(305,325),(302,345),(325,372),(420,420),(560,490),(680,545),(780,580),(850,588),(940,590),(1042,585)],
 [(552,138),(490,195),(410,280),(375,320),(370,338),(395,368),(490,415),(620,475),(720,518),(800,545),(860,553),(1020,554)])]
def s_L4(): return LIN[3]+[(1700,1190),(1600,1000)]
def ukir(P,ceruk=True): return (_dalam(P) if ceruk else 0)+(0 if ceruk else _kap(P))+_pintu(P)+_moncong(P)+_belakang(P)+_tonjol(P)
# garis bantu supaya jala dihaluskan di sekitar lekuk
def garis_bantu():
    sis=lambda f,a,b: (lambda P: np.where((P[:,1]<-600)&(P[:,0]>a)&(P[:,0]<b),P[:,2]-f(P[:,0]),500.))
    import bagian as b
    kont=lambda k,g: (lambda P: b.R[k](P)-g)
    tepi=lambda g: (lambda P: (lambda r,o: (r.__setitem__(o,lekuk(P[o])[1]-g) if o.any() else None,r)[1])(np.full(len(P),500.),(P[:,0]>3280)&(P[:,2]<900)))
    return [tepi(3),tepi(11),kont('intake',4),kont('intake',25),kont('kisi',5),kont('kisi',12),kont('kisi',22),kont('difu',6),kont('difu',14),kont('difu',26),kont('vent',3),sis(zl,350,2560),sis(zk,450,2590),sis(zb,580,3480),lambda P: np.where((P[:,2]>640)&(P[:,0]<500),np.abs(P[:,1])-yc(P[:,0])-lk(P[:,0])/2,500.),
     lambda P: np.where(P[:,0]<-560,P[:,2]-576,500.),lambda P: (lambda r,o: (r.__setitem__(o,lekuk(P[o])[1]-6) if o.any() else None,r)[1])(np.full(len(P),500.),(P[:,0]>3280)&(P[:,2]<900))]
def daerah():
    """Daerah lekuk tajam yang butuh jala rapat: (fungsi titik -> bool, panjang rusuk mm)."""
    import bagian as b
    def blk(c):
        r=np.zeros(len(c),bool); o=(c[:,0]>3280)&(c[:,2]<900)
        if o.any(): u,s=lekuk(c[o]); r[o]=(s>-4)&(s<120)&(u[:,1]<1262)
        return r
    def bibir(c):
        r=np.zeros(len(c),bool); o=(c[:,0]>3280)&(c[:,2]<900)
        if o.any(): u,s=lekuk(c[o]); r[o]=(s>-5)&(s<24)&(u[:,1]<1262)
        return r
    return [(blk,9),(bibir,4.5),(lambda c: b.R['vent'](c)>-3,6),(lambda c: (c[:,2]>640)&(c[:,0]<560)&(c[:,0]>-740)&(np.abs(np.abs(c[:,1])-yc(c[:,0])-lk(c[:,0])/2)<lk(c[:,0])*.7),13)]
def terapkan(P,N,e=1.5,ceruk=True):
    a=np.where(np.abs(N[:,[2]])<.8,[[0,0,1.]],[[1.,0,0]]); t1=np.cross(a,N); t1/=np.linalg.norm(t1,axis=1)[:,None]; t2=np.cross(N,t1); d=ukir(P,ceruk); g=[(ukir(P+t*e,ceruk)-ukir(P-t*e,ceruk))/(2*e) for t in (t1,t2)]
    n=N-g[0][:,None]*t1-g[1][:,None]*t2; c=np.abs(P[:,1])<1e-6; n[c,1]=0; Q=P+N*d[:,None]; t=np.maximum(-Q[:,1]-928,0); Q[:,1]=np.where(t>0,-928-9.5*np.tanh(t/9.5),Q[:,1]); return Q,n/np.linalg.norm(n,axis=1)[:,None]   # lebar dibatasi ukuran resmi 1875
