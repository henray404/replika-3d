"""Permukaan dasar bodi (setengah kiri, y<=0): jala halus yang ditarik ke garis 3D dan siluet foto, dengan energi kelengkungan minimum."""
import numpy as np, json, sys, time, warnings; warnings.simplefilter('ignore')
import scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
from garis3d import proyk,sinark,KM,T
G={k:np.array(v,float) for k,v in json.load(open('src/garis3d.json')).items()}; S=json.load(open('src/siluet.json'))
def kiri(P): P=P.copy(); P[:,1]=-np.abs(P[:,1]); return P
# profil tengah dari siluet samping (bidang y=0)
def tengah(uv):
    c,d=sinark('samping',np.array(uv,float)); return c+d*(-c[1]/d[:,1])[:,None]
_s=S['samping']; TOP=np.concatenate([tengah(_s[k]) for k in ('kap','atap','ekor')]); TOP=TOP[np.argsort(TOP[:,0])]
ztop=lambda x: np.interp(x,TOP[:,0],TOP[:,2])
SX=[-800,-745,-650,-520,-360,-180,40,260,450,620,830,1150,1550,1950,2330,2620,2860,3080,3280,3450,3600,3710,3795,3850]
SB=[0,.2,.4,.58,.73,.85,.94,1]; SC=[0,.09,.2,.33,.46,.58,.69,.79,.89,1]
def jala():
    """Cage kasar setengah kiri, topologi kotak: atas, sisi, depan, belakang."""
    nx,ny,nz=len(SX)-1,len(SB)-1,len(SC)-1; id={}; V=[]; F=[]
    def tik(i,j,k):
        if (i,j,k) not in id:
            a,b,c=(SX[i]+800)/4650,SB[j],SC[k]; y=b*925; X0=-800+430*b**3.2; X1=3850-420*b**3.2; x=X0+a*(X1-X0); zb=190; zt=max(ztop(np.clip(x,-790,3790)),560); z=zb+c*(zt-zb)
            W=925 if z<950 else 925-(z-950)*.62; y=b*W; z-=(b**5)*c*70; id[i,j,k]=len(V); V.append((x,-y,z))
        return id[i,j,k]
    for i in range(nx):
        for j in range(ny): F.append((tik(i,j,nz),tik(i,j+1,nz),tik(i+1,j+1,nz),tik(i+1,j,nz)))
        for k in range(nz): F.append((tik(i,ny,k),tik(i+1,ny,k),tik(i+1,ny,k+1),tik(i,ny,k+1)))
    for j in range(ny):
        for k in range(nz): F.append((tik(0,j,k),tik(0,j+1,k),tik(0,j+1,k+1),tik(0,j,k+1))); F.append((tik(nx,j,k),tik(nx,j,k+1),tik(nx,j+1,k+1),tik(nx,j+1,k)))
    # garis cage menerus untuk energi kehalusan: (indeks, jarak, cermin di awal, cermin di akhir)
    hx,hy,hz=np.array(SX,float),np.array(SB)*925,np.array(SC)*800; g=lambda I,h: (np.array([id[t] for t in I]),np.array(h,float)); L=[]
    for j in range(ny+1): L.append((*g([(0,j,k) for k in range(nz)]+[(i,j,nz) for i in range(nx+1)]+[(nx,j,k) for k in range(nz-1,-1,-1)],np.r_[np.diff(hz),np.diff(hx),np.diff(hz)[::-1]]),0,0))
    for i in range(nx+1): L.append((*g([(i,j,nz) for j in range(ny+1)]+[(i,ny,k) for k in range(nz-1,-1,-1)],np.r_[np.diff(hy),np.diff(hz)[::-1]]),1,0))
    for k in range(nz): L.append((*g([(0,j,k) for j in range(ny+1)]+[(i,ny,k) for i in range(1,nx+1)]+[(nx,j,k) for j in range(ny-1,-1,-1)],np.r_[np.diff(hy),np.diff(hx),np.diff(hy)[::-1]]),1,1))
    return np.array(V,float),np.array(F),np.array([v for (i,j,k),v in id.items() if k==0]),np.array([v for (i,j,k),v in id.items() if j==0]),L
def beda(L,n,y):
    """Baris beda kedua (belokan) dan ketiga (perubahan kelengkungan) sepanjang garis cage. y=True: koordinat ganjil terhadap cermin."""
    R2=[];R3=[];s=-1. if y else 1.
    for I,h,a,b in L:
        m=len(I); M=np.eye(m); H=h
        if a: M=np.r_[s*M[1:2],M]; H=np.r_[h[0],H]
        if b: M=np.r_[M,s*M[m-2:m-1]]; H=np.r_[H,h[-1]]
        D=np.diff(M,axis=0)/H[:,None]; K2=np.diff(D,axis=0); hb=(H[1:]+H[:-1])/2; K3=np.diff(K2/hb[:,None],axis=0)*150
        for R,K in ((R2,K2),(R3,K3)): R.append(sp.csr_matrix((K.ravel(),(np.repeat(np.arange(len(K)),m),np.tile(I,len(K)))),(len(K),n)))
    return sp.vstack(R2).tocsr(),sp.vstack(R3).tocsr()
def bagi(n,F):
    """Satu langkah Catmull-Clark sebagai matriks jarang: V_baru = S V."""
    nf=len(F); E=np.sort(np.stack([F,np.roll(F,-1,1)],-1).reshape(-1,2),1); u,iv,ct=np.unique(E,axis=0,return_inverse=True,return_counts=True); iv=iv.ravel(); ne=len(u); r=np.arange
    Pf=sp.csr_matrix((np.full(nf*4,.25),(np.repeat(r(nf),4),F.ravel())),(nf,n)); Em=sp.csr_matrix((np.full(ne*2,.5),(np.repeat(r(ne),2),u.ravel())),(ne,n)); EF=sp.csr_matrix((np.ones(nf*4),(iv,np.repeat(r(nf),4))),(ne,nf))
    dl=ct==2; Pe=sp.diags(np.where(dl,.5,1.))@Em+sp.diags(np.where(dl,.25,0))@EF@Pf
    val=np.bincount(F.ravel(),minlength=n).astype(float); A=sp.csr_matrix((np.ones(nf*4),(F.ravel(),np.repeat(r(nf),4))),(n,nf)); B=sp.csr_matrix((np.ones(ne*2),(u.ravel(),np.repeat(r(ne),2))),(n,ne)); nev=np.asarray(B.sum(1)).ravel()
    Pv=sp.diags(1/val)@(sp.diags(1/val)@A@Pf+sp.diags(2/nev)@B@Em+sp.diags(val-3)); bt=np.where(~dl)[0]; tb=np.zeros(n,bool); tb[u[bt].ravel()]=1
    Bb=sp.csr_matrix((np.ones(len(bt)*2),(u[bt].ravel(),np.repeat(bt,2))),(n,ne)); Pv=sp.diags((~tb)*1.)@Pv+sp.diags(tb*.5)+sp.diags(tb*.25)@Bb@Em
    iv=iv.reshape(-1,4)+n; fi=r(nf)+n+ne; return sp.vstack([Pv,Pe,Pf]).tocsr(),np.concatenate([np.c_[F[:,i],iv[:,i],fi,iv[:,i-1]] for i in range(4)])
def operator(V,F,tg,tingkat):
    """Matriks cage setengah -> permukaan halus setengah; x,z genap dan y ganjil terhadap cermin."""
    n=len(V); it=np.zeros(n,bool); it[tg]=1; o=np.where(~it)[0]; m=np.arange(n); m[o]=n+np.arange(len(o)); G_=np.r_[F,m[F[:,::-1]]]; N_=n+len(o); S=sp.identity(N_).tocsr(); G=G_; H=np.arange(len(G_))<len(F)
    for _ in range(tingkat): s,G=bagi(S.shape[0],G); S=s@S; H=np.tile(H,4)
    G=G[H]; u,iv=np.unique(G,return_inverse=True); S=S[u]; Fh=iv.reshape(-1,4); Mi=sp.csr_matrix((np.ones(len(o)),(np.arange(len(o)),o)),(len(o),n)); Pa=sp.vstack([sp.identity(n),Mi]); Pb=sp.vstack([sp.diags((~it)*1.),-Mi]); return (S@Pa).tocsr(),(S@Pb).tocsr(),Fh
def tepi(F,n):
    E=np.sort(np.stack([F,np.roll(F,-1,1)],-1).reshape(-1,2),1); u,c=np.unique(E,axis=0,return_counts=True); b=np.zeros(n,bool); b[u[c==1].ravel()]=1; return b
def seg3(F): return np.r_[F[:,[0,1,2]],F[:,[0,2,3]]]
def normal(V,T3,tg):
    c=np.cross(V[T3[:,1]]-V[T3[:,0]],V[T3[:,2]]-V[T3[:,0]]); n=np.zeros_like(V)
    for i in range(3): np.add.at(n,T3[:,i],c)
    n[tg,1]=0; return n/(np.linalg.norm(n,axis=1)[:,None]+1e-12)
def laplas(V,T3,n):
    """Laplacian kotangen setengah jala; cermin di y=0 diwakili bobot ganda (Neumann alami)."""
    I=[];J=[];W=[];A=np.zeros(n)
    for a,b,c in ((0,1,2),(1,2,0),(2,0,1)):
        e1=V[T3[:,b]]-V[T3[:,a]]; e2=V[T3[:,c]]-V[T3[:,a]]; cr=np.linalg.norm(np.cross(e1,e2),axis=1)+1e-9; w=np.clip((e1*e2).sum(1)/cr/2,-.2,5); I+=[T3[:,b],T3[:,c]]; J+=[T3[:,c],T3[:,b]]; W+=[w,w]; np.add.at(A,T3[:,a],cr/6)
    W=sp.csr_matrix((np.concatenate(W),(np.concatenate(I),np.concatenate(J))),(n,n)); return sp.diags(np.asarray(W.sum(1)).ravel())-W,A
def dekat(V,T3,P,k=14):
    """Titik terdekat di segitiga: indeks segitiga + barisentrik."""
    ct=cKDTree(V[T3].mean(1)); _,c=ct.query(P,k); a,b,d=(V[T3[c]][:,:,i] for i in range(3)); e0,e1,e2=b-a,d-a,P[:,None]-a
    d00,d01,d11=(e0*e0).sum(-1),(e0*e1).sum(-1),(e1*e1).sum(-1); d20,d21=(e2*e0).sum(-1),(e2*e1).sum(-1); q=d00*d11-d01**2+1e-12; v=(d11*d20-d01*d21)/q; w=(d00*d21-d01*d20)/q; v=np.clip(v,0,1); w=np.clip(w,0,1); s=np.maximum(v+w,1); v,w=v/s,w/s
    m=((a+v[...,None]*e0+w[...,None]*e1-P[:,None])**2).sum(-1).argmin(1); r=np.arange(len(P)); return T3[c[r,m]],np.c_[1-v[r,m]-w[r,m],v[r,m],w[r,m]]
def siluet_ikat(V,N,v,uv,sisi):
    """Tepi bayangan: di tiap titik siluet, verteks yang paling keluar pada jalur sempit tegak lurus siluet. Kembali (idx, normal, target)."""
    c,d=sinark(v,uv); MM=[V*[1,s,1] for s in ((1,-1) if sisi==0 else (sisi,))]; M=np.concatenate(MM); sg=np.concatenate([np.full(len(V),s) for s in ((1,-1) if sisi==0 else (sisi,))])
    u=proyk(v,M); t=cKDTree(u); tg=np.gradient(uv,axis=0); tg/=np.linalg.norm(tg,axis=1)[:,None]; mo=np.c_[-tg[:,1],tg[:,0]]; ps=proyk(v,np.array([[1500.,0,600]]))[0]; mo*=np.sign(((uv-ps)*mo).sum(1))[:,None]
    sk=np.exp(KM[v]['c'][0])/np.linalg.norm(np.array(KM[v]['c'][4:7])-[1400,0,700]); I=[];NN=[];Q=[]
    for i,L in enumerate(t.query_ball_point(uv,90*sk)):
        L=np.array(L,int); e=u[L]-uv[i]; L=L[np.abs(e@tg[i])<14*sk]
        if not len(L): continue
        j=L[((u[L]-uv[i])@mo[i]).argmax()]; q=c+d[i]*((M[j]-c)@d[i]); k=j%len(V); f=np.array([1,sg[j],1]); I.append(k); Q.append(q*f)
    return np.array(I,int),np.array(Q).reshape(-1,3)
# foto -> bagian siluet -> sisi model (+1 = setengah kiri tampak apa adanya, -1 = setengah kanan yang dicerminkan)
SISI={'samping':dict(kap=1,atap=1,ekor=1,bokong=1,bumper_b=1,moncong=1),'depan':dict(atap=0,kiri=1,kiri_b=1,kanan_b=-1),'belakang':dict(atap=0,kanan=-1,kiri=1),
 'depan34a':dict(kap=-1,atap=0,bokong=1),'depan34b':dict(kap=-1,atap=0,bokong=1),'belakang34a':dict(kiri=-1,ekor=-1,atap=0,kap=1),'belakang34b':dict(kiri=-1,ekor=-1,atap=0,kap=1)}
BUANG={'pintu1':.3,'pintu2':.15,'pintu3':.3,'rusuk_bawah':.03,'karakter':0,'bahu':0,'spoiler':.5,'jendela_atas':.6,'intake':.5,'lengkung_depan':.6,'gap_ambang':0,'gap_bumper_dpn':.1,'bagasi_sudut':0}
# garis tempat permukaan boleh menekuk: (garis, bobot kehalusan di garis, lebar mm)
MONCONG=[(-838+2.6e-4*y*y,y,576-.05*y) for y in range(0,700,15)]; BOKONG=[(3937-2.2e-4*y*y,y,585) for y in range(0,700,15)]
LIPAT=[(MONCONG,.03,45),(BOKONG,.05,45),('lampu_dpn',.1,50),('kap_samping',.2,50),('spoiler',.002,35),('lampu_blk_atas',.02,30),('kaca_dpn_bawah',.01,40),('bumper_dpn_bawah',.05,40),('difuser',.05,40),('jendela_atas',.05,60),('kaca_dpn_sisi',.05,60),('rusuk_bawah',.1,40),('kap_depan',.1,50),('kaca_blk_sisi',.1,50)]
def tambahan():
    """Titik bantu: tepi bawah bodi dan bemper yang tertutup trim hitam."""
    b=[];
    for x in np.arange(500,2450,60): b.append((x,-885,215))
    for x,y,z in MONCONG[:36:2]: b+=[(x,-y,z)]*3
    for y in range(0,700,50):   # wajah hitam bawah depan dan difuser, x tengah dari siluet samping
        for x,z in ((-806,400),(-808,320),(-806,210)): b.append((x+2.6e-4*y*y,-y,z))
        for x,z in ((3903,400),(3898,340),(3868,280),(3800,235)): b.append((x-2.2e-4*y*y,-y,z))
    return np.array(b,float)
def kumpul():
    P=[];w=[];nm=[]
    for k,q in G.items():
        b=BUANG.get(k,1.)
        if b: P.append(kiri(q)); w.append(np.full(len(q),b)); nm+=[k]*len(q)
    lm=[k for k in T if k not in('WF','WR','MC','FI','FS','AL','RB','CAM','RCAM')]; P.append(kiri(np.array([T[k] for k in lm]))); w.append(np.full(len(lm),1.)); nm+=['titik']*len(lm); q=tambahan(); P.append(q); w.append(np.full(len(q),.2)); nm+=['bantu']*len(q); return np.concatenate(P),np.concatenate(w),np.array(nm)
def cocok(iters,tingkat=2,C0=None):
    C,F0,bw,tg,L=jala(); nc=len(C); ib=np.zeros(nc,bool); ib[bw]=1; it=np.zeros(nc,bool); it[tg]=1; C=C if C0 is None else C0
    Sa,Sb,F=operator(C,F0,tg,tingkat); V=np.c_[Sa@C[:,0],Sb@C[:,1],Sa@C[:,2]]; n=len(V); T3=seg3(F); P0,w,nm=kumpul(); P=P0; from ukir import _pintu,_kap; dk=_pintu(P0)+_kap(P0); tgf=np.where(np.abs(V[:,1])<1e-9)[0]
    D=[beda(L,nc,i==1) for i in range(3)]
    kaku=np.where((np.abs(C[:,1])>800)&(C[:,0]>300)&(C[:,0]<2700)&(C[:,2]<960),3.,1.); D=[[sp.diags(np.asarray((abs(B)@sp.diags(kaku)).max(1).toarray()/abs(B).max(1).toarray()).ravel())@B for B in d] for d in D]   # panel pintu lebih kaku
    for s2,s3,ank,m in iters:
        for _ in range(m):
            N=normal(V,T3,tgf); K=[[None]*3 for _ in range(3)]; r=[ank*C[:,i] for i in range(3)]
            for i in range(3): K[i][i]=s2*(D[i][0].T@D[i][0])+s3*(D[i][1].T@D[i][1])+sp.identity(nc)*ank
            def data(J,nn,rw,b):   # J: baris -> verteks halus; nn normal; b = n.target
                Ji=[sp.diags(nn[:,0])@J@Sa,sp.diags(nn[:,1])@J@Sb,sp.diags(nn[:,2])@J@Sa]; Wd=sp.diags(rw)
                for i in range(3):
                    r[i]+=Ji[i].T@(rw*b)
                    for j in range(3): X=Ji[i].T@Wd@Ji[j]; K[i][j]=X if K[i][j] is None else K[i][j]+X
            tri,ba=dekat(V,T3,P); q=(V[tri]*ba[...,None]).sum(1); nn=(N[tri]*ba[...,None]).sum(1); nn/=np.linalg.norm(nn,axis=1)[:,None]; P=P0-nn*dk[:,None]; ep=((P-q)*nn).sum(1); jr=np.linalg.norm(P-q,axis=1); rw=w/(1+(ep/15)**2)*(jr<250); J=sp.csr_matrix((ba.ravel(),(np.repeat(np.arange(len(P)),3),tri.ravel())),(len(P),n)); data(J,nn,rw,(nn*P).sum(1))
            sr={}
            for v,d in SISI.items():
                for k,sd in d.items():
                    I,Qs=siluet_ikat(V,N,v,np.array(S[v][k]),sd); ee=((Qs-V[I])*N[I]).sum(1); ww=(2. if v=='samping' else 1. if 'orto' not in KM[v]['file'] else .5)/(1+(ee/20)**2); data(sp.csr_matrix((np.ones(len(I)),(np.arange(len(I)),I)),(len(I),n)),N[I],ww,(N[I]*Qs).sum(1)); sr.setdefault(v,[]).append(np.abs(ee))
            K[2][2]=K[2][2]+sp.diags(ib*50.); r[2]+=ib*50.*np.interp(C[:,0],[2900,3700],[188,225]); K[1][1]=K[1][1]+sp.diags(it*1e6)
            Cl=C; C=np.linalg.solve(sp.bmat(K).toarray(),np.concatenate(r)).reshape(3,nc).T; C[tg,1]=0; dm=np.linalg.norm(C-Cl,axis=1).max(); C=Cl+(C-Cl)*min(1,70/dm); V0=V; V=np.c_[Sa@C[:,0],Sb@C[:,1],Sa@C[:,2]]
        print(f'{s2:g} {s3:g} d={dm:.1f}/{np.abs(V-V0).max():.1f} titik {np.median(np.abs(ep)):.1f}/{np.percentile(np.abs(ep),90):.1f} |',' '.join(f'{v}:{np.median(np.concatenate(x)):.1f}/{np.percentile(np.concatenate(x),90):.1f}' for v,x in sr.items()),flush=True)
    return C,F0,tg,(nm,ep)
if __name__=='__main__':
    t=time.time(); C,F0,tg,(nm,ep)=cocok(((3000,30000,1,8),(300,3000,.1,8),(30,600,.02,10)))
    print(' '.join(f'{k}:{np.median(ep[nm==k]):.1f}/{np.percentile(np.abs(ep[nm==k]),90):.1f}' for k in dict.fromkeys(nm))); Sa,Sb,F=operator(C,F0,tg,3); V=np.c_[Sa@C[:,0],Sb@C[:,1],Sa@C[:,2]]
    m=V[:,2]>300; print(len(C),len(V),round(time.time()-t,1),'s; x',V[:,0].min().round(),V[:,0].max().round(),'lebar',round(-2*V[m,1].min()),'tinggi',V[:,2].max().round()); np.savez('src/bodi.npz',V=V,F=F,C=C,F0=F0,tg=tg)
