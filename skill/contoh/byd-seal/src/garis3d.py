"""Triangulasi garis ciri: titik 3D di sepanjang sinar foto acuan, ditempel ke garis yang sama di foto lain (snap berpemrograman dinamis)."""
import numpy as np, json, cv2, sys
from scipy.interpolate import RBFInterpolator, splprep, splev
from scipy.ndimage import map_coordinates
from scipy.optimize import lsq_linear
from scipy.spatial.transform import Rotation as R
from garis_foto import GARIS
K=json.load(open('src/kamera.json')); KM=K['kamera']; T={k:np.array(v) for k,v in K['titik'].items()}
def proy(n,P):
    c=np.array(KM[n]['c']); q=R.from_rotvec(c[1:4]).apply(P-c[4:7]); return q[:,:2]/q[:,2:]*np.exp(c[0])+KM[n]['pp']
def sinar(n,uv):
    c=np.array(KM[n]['c']); d=np.c_[(uv-np.array(KM[n]['pp']))/np.exp(c[0]),np.ones(len(uv))]; d=R.from_rotvec(c[1:4]).inv().apply(d); return c[4:7],d/np.linalg.norm(d,axis=1)[:,None]
_g={}
def abu(n):
    if n not in _g:
        im=cv2.imread(KM[n]['file']); L=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32); s=1.2 if 'orto' not in KM[n]['file'] else .7
        _g[n]=cv2.GaussianBlur(255*(L[...,0]/255)**.6,(0,0),s)
    return _g[n]
def sampel(p,jarak):
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; t=np.linspace(0,s[-1],max(int(s[-1]/jarak),4)+1); return np.c_[np.interp(t,s,p[:,0]),np.interp(t,s,p[:,1])]
def snap(n,p,r,jenis):
    """Geser tiap titik tegak lurus garis ke respons terkuat, jalur mulus. Kembali: titik, normal, bobot."""
    tg=np.gradient(p,axis=0); tg/=np.linalg.norm(tg,axis=1)[:,None]+1e-9; nn=np.c_[-tg[:,1],tg[:,0]]; o=np.arange(-r,r+.01,.5)
    q=p[:,None]+nn[:,None]*o[None,:,None]; v=map_coordinates(abu(n),[q[...,1],q[...,0]],order=1,mode='nearest')
    if jenis=='tepi': e=np.abs(np.gradient(v,axis=1))*2
    else: k=5; e=np.maximum(0,(np.roll(v,k,1)+np.roll(v,-k,1))/2-v); e[:,:k]=0; e[:,-k:]=0
    e=e/(np.percentile(e.max(1),70)+1e-6); e=np.minimum(e,1.2)-.25*(o/r)**2
    c=e[0].copy(); bk=[]; dd=(o[:,None]-o[None])**2*.12
    for i in range(1,len(p)): m=c[None]-dd; j=m.argmax(1); bk.append(j); c=m[np.arange(len(o)),j]+e[i]
    j=[c.argmax()]; 
    for b in bk[::-1]: j.append(b[j[-1]])
    j=np.array(j[::-1]); w=np.clip(e[np.arange(len(p)),j],0.02,1); return p+nn*o[j][:,None],nn,w
KANAN={'belakang34a','belakang34b'}  # foto yang memperlihatkan sisi kanan: model kiri dicerminkan
M=np.array([1,-1,1.])
def proyk(v,P): return proy(v,P*M if v in KANAN else P)
def sinark(v,uv):
    c,d=sinar(v,uv); return (c*M,d*M) if v in KANAN else (c,d)
LB=dict(y='WF WR HLt BG BGa VT VB VN DG0 MC DC DB FS BPt BPb D2C D2B HFf HFr HRf HRr QB QK QL AL WT TLf RG RGa RB FBc TK GL GRt WSt WSb'.split(),
 xd='HLi CAM FI PS HLt DRLi BG FBc'.split(), xb='TLg TLb TLf RCAM RPS TK RB RG'.split(), z='DG0 HG HLi HLt WSb WSt GRt GL TK MC'.split())
def awal(jenis,c,d):
    """Kedalaman awal: potong sinar dengan permukaan kasar dari titik ciri."""
    ax={'y':1,'xd':0,'xb':0,'z':2}[jenis]; o=[i for i in range(3) if i!=ax]; Q=np.array([T[k]*M for k in LB[jenis]])
    if jenis!='y': Q=np.r_[Q,Q*M]
    if jenis=='xd': Q=np.r_[Q,[[-820,0,650],[-760,0,300],[-740,-450,260],[-740,450,260]]]
    if jenis=='xb': Q=np.r_[Q,[[3800,0,980],[3790,0,900],[3760,0,820],[3880,0,650],[3880,0,520],[3850,-500,500],[3850,500,500],[3700,-700,280],[3700,700,280]]]
    f=RBFInterpolator(Q[:,o],Q[:,ax],kernel='thin_plate_spline',smoothing=50)
    t=np.linspace(np.linalg.norm(c-[1400,0,700])-4000,np.linalg.norm(c-[1400,0,700])+3500,900); P=c+d[:,None]*t[None,:,None]; g=P[...,ax]-f(P[...,o].reshape(-1,2)).reshape(P.shape[:2])
    box=(P[...,0]>-1000)&(P[...,0]<4100)&(np.abs(P[...,1])<1100)&(P[...,2]>100)&(P[...,2]<1500)
    r=np.full(len(d),np.nan)
    for i in range(len(d)):
        j=np.where((g[i,:-1]*g[i,1:]<=0)&box[i,:-1])[0]
        if len(j): j=j[0]; r[i]=t[j]+(t[j+1]-t[j])*g[i,j]/(g[i,j]-g[i,j+1])
        else: b=np.where(box[i],np.abs(g[i]),1e9); r[i]=t[b.argmin()]
    return r
JENIS={k:'y' for k in GARIS}; JENIS.update(lampu_dpn='xd',kap_depan='xd',intake='xd',bumper_dpn_bawah='xd',kaca_dpn_sisi='z',kaca_dpn_bawah='z',lampu_blk_atas='xb',lampu_blk_bawah='xb',bagasi='xb',bagasi_atas='z',bagasi_sudut='xb',spoiler='xb',kaca_blk_sisi='z',kaca_blk_bawah='z',difuser='xb')
def triang(nm,ac,jn,lain,p,jen,rad=(18,14,10,7,6,5),lamb=1.):
    p,_,_=snap(ac,p,4,jn); c,d=sinark(ac,p); t=awal(jen,c,d); n=len(p); t0=t.copy()
    D2=np.zeros((n-2,n)); r_=np.arange(n-2); D2[r_,r_]=1; D2[r_,r_+1]=-2; D2[r_,r_+2]=1; D1=np.diff(np.eye(n),axis=0)
    for it,r in enumerate(rad):
        k=(20,10,5,2,1,1)[it]*lamb; H=(D2.T@D2)*k+(D1.T@D1)*(2. if it==0 else 0)+np.eye(n)*(.02,.01,.004,.002,.001,.001)[it]; q=H@np.zeros(n)-(D2.T@D2)@t*k-(D1.T@D1)@(t-t0)*(2. if it==0 else 0)-(t-t0)*(.02,.01,.004,.002,.001,.001)[it]
        for v in lain:
            orto='orto' in KM[v]['file']; rr=max(r/2.5,3) if orto else r; Pt=c+d*t[:,None]; u=proyk(v,Pt); du=proyk(v,Pt+d)-u; sn,nn,ww=snap(v,u,rr,jn)
            sk=np.linalg.norm(proyk(v,Pt+[0,0,1.])-u,axis=1); a=(nn*du).sum(1)/sk; b=(nn*(sn-u)).sum(1)/sk; W=ww*(.5 if orto else 1); 
            if it>2: W=W/(1+(b/8)**2)
            H[np.arange(n),np.arange(n)]+=(a*W)**2; q+=a*b*W*W
        t=t+np.linalg.solve(H,q)
    return c+d*t[:,None],p
def silang(a,pa,b,pb,x0=(-1000,4100),jarak=8):
    """Titik 3D dari dua jiplakan garis yang sama tanpa penempelan: titik pada sinar a yang jatuh di garis pb."""
    p=sampel(np.array(pa,float),jarak); c,d=sinark(a,p); Q=sampel(np.array(pb,float),2); H=[]
    for e in d:
        t=np.linspace(np.linalg.norm(c-[1400,0,700])-3500,np.linalg.norm(c-[1400,0,700])+3500,3000); P=c+e*t[:,None]
        o=(P[:,0]>x0[0])&(P[:,0]<x0[1])&(np.abs(P[:,1])<1000)&(P[:,2]>100)&(P[:,2]<1450); 
        if not o.any(): continue
        P=P[o]; u=proyk(b,P); m=np.hypot(*(u[:,None]-Q[None]).transpose(2,0,1)).min(1); j=m.argmin()
        if m[j]<2.5: H.append(P[j])
    return np.array(H)
if __name__=='__main__':
    hasil={}; gbr={}
    for nm,(ac,jn,lain,bg) in GARIS.items():
        p=np.array([(x+u/s,y+v/s) for x,y,s,l in bg for u,v in l],float); p=sampel(p,9 if 'pers' in KM[ac]['file'] else 5)
        Pt,_=triang(nm,ac,jn,lain,p,JENIS[nm]); hasil[nm]=Pt.tolist(); s=''
        for v in [ac]+lain:
            u=proyk(v,Pt); gbr.setdefault(v,[]).append((nm,u))
            if v!=ac: sn,_,_=snap(v,u,12 if 'orto' not in KM[v]['file'] else 5,jn); sk=np.linalg.norm(proyk(v,Pt+[0,0,1.])-u,axis=1); e=np.linalg.norm(sn-u,axis=1)/sk; s+=f' {v}:{np.median(e):.1f}/{np.percentile(e,90):.1f}'
        print(f"{nm:18s} x {Pt[:,0].min():6.0f}..{Pt[:,0].max():6.0f} y {Pt[:,1].min():5.0f}..{Pt[:,1].max():5.0f} z {Pt[:,2].min():5.0f}..{Pt[:,2].max():5.0f}{s}")
    k=silang('atas1',[(745,297),(775,281.5),(810,275.5),(860,271),(910,271),(945,272.5)],'depan34b',[(1300,642.7),(1500,646.7),(1700,655),(1800,663),(2059,677)],(100,700)); hasil['kaca_dpn_bawah']=k.tolist(); print('kaca_dpn_bawah',k[::4].round().tolist())
    a=silang('samping',[(605,1333),(606,1290),(612,1240),(625,1195),(645,1157)],'depan34b',snap('depan34b',sampel(np.array([(1797,1329),(1800,1255),(1810,1165),(1833,1075),(1868,985),(1913,908)],float),8),6,'tepi')[0],(-500,0)); print('lengkung bawah',a[::3].round().tolist())
    b=np.array(hasil['lengkung_depan']); hasil['lengkung_depan']=np.r_[a,b[(b[:,0]>a[-1,0])|(b[:,2]>a[-1,2]+5)]].tolist()
    json.dump(hasil,open('src/garis3d.json','w'))
    rng=np.random.default_rng(1); KOT=dict(atas1=(540,140,1400,980),depan34b=(420,380,2900,1500),belakang34a=(350,420,2560,1420),depan=(200,500,790,910),belakang=(2145,530,2735,960),depan34a=(320,370,2900,1400),belakang34b=(400,530,2950,1420),samping=(420,660,2860,1500),depan2=(640,180,2660,1540),belakang2=(540,280,2520,1500))
    for v,l in gbr.items():
        x0,y0,x1,y1=KOT[v]; im=cv2.imread(KM[v]['file'])[y0:y1,x0:x1]; s=2000/im.shape[1]; im=cv2.resize(im,None,fx=s,fy=s,interpolation=3); im=(255*(im/255.)**.6).astype(np.uint8)
        for nm,u in l:
            u=(u-[x0,y0])*s; cv2.polylines(im,[np.round(u*8).astype(int).reshape(-1,1,2)],False,(0,0,255),1,cv2.LINE_AA,3); cv2.putText(im,nm,tuple(int(x) for x in u[len(u)//2]),0,.5,(0,255,255),1,cv2.LINE_AA)
        cv2.imwrite(f'src/lihat/gc_{v}.jpg',im)
