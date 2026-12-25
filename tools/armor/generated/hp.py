# hp.py : helmets, halved, mirrored and laid on her head. writes looks/<name>/hh.npz (v f uv lab mat)
import numpy as np,cv2,trimesh,scipy.sparse as sp,scipy.sparse.csgraph as cg
B=np.load('/home/user/w/body.npz');fv=B['face_v'];ft=B['face_t']
#        scale x y z, place x y z (c-space zero -> metres), pitch degrees
SET={'h1b_slit':dict(s=(.425,.365,.40),p=(0,-.006,1.650),r=-4),
     'h2b_barbute':dict(s=(.415,.37,.385),p=(0,-.022,1.668),r=0),
     'h3_diadem':dict(s=(.305,.305,.33),p=(0,-.045,1.700),r=0)}
def save(N,v,f,uv,mat): np.savez(f'/tmp/cf/looks/{N}/hh.npz',v=v,f=f,uv=uv,lab=np.full(len(v),14),mat=mat)
def comps(f,n):
    g=sp.coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(n,n));return cg.connected_components(g,False)[1]
if __name__=='__main__':
    for N,K in SET.items():
        L=f'/tmp/cf/looks/{N}/';z=np.load(L+'c.npz');v,f,uv=z['v'].copy(),z['f'].astype('i8'),z['uv'];_,ix,inv=np.unique(np.round(v*2e4).astype('i8'),axis=0,return_index=True,return_inverse=True);inv=inv.ravel()
        I=cv2.imread(L+'color.jpg');h,w=I.shape[:2];C=cv2.cvtColor(cv2.GaussianBlur(I,(0,0),2),cv2.COLOR_BGR2LAB).astype('f4')[(uv[:,1]*h).astype(int).clip(0,h-1),(uv[:,0]*w).astype(int).clip(0,w-1)];gold=(C[:,2]-128>12)&(C[:,0]>45);x,y,zz=v.T
        gm=np.zeros(len(ix));cnt=np.bincount(inv);gm=np.bincount(inv,gold.astype(float))/cnt;E=np.r_[inv[f][:,:2],inv[f][:,1:]];W=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(len(ix),)*2).tocsr();W=sp.diags(1/np.maximum(np.asarray(W.sum(1)).ravel(),1))@W
        for _ in range(8): gm=.5*gm+.5*(W@gm)
        mat=np.where(gm[inv]>.42,3,2);cut=np.zeros(len(v),bool)
        if N=='h2b_barbute': # the generator leaned the cheeks to one side and made fins of her ears: straighten, press flat
            v[:,0]+=.105*np.clip(-zz/.45,0,1);x=v[:,0]
            c=np.array([0,-.005]);q=np.c_[x,y]-c;rr=np.hypot(q[:,0]/.262,q[:,1]/.36);lim=1.0;out=(rr>lim)&(y>.0)&(zz<.24)&(zz>-.02);v[out,:2]=c+q[out]/rr[out,None]*(lim+.004*np.clip((zz[out]-.05)/.1,-1,1)[:,None]);x,y=v[:,0],v[:,1]
            fr=np.clip((-.26-y)/.12,0,1);v[:,1]=np.where((y<-.26)&(zz<.12),-.26-(-.26-y)*.45,y);y=v[:,1];cut|=(zz<-.12)&(y>.24)
        if N=='h3_diadem':
            # dome = what lies on the ellipsoid fitted to its bare back
            p_=v[(y>.0)&(zz>.10)&(np.abs(x)<.24)];M=np.c_[p_**2,2*p_[:,1:]];
            for _ in range(6):
                q_=np.linalg.lstsq(M,np.ones(len(M)),rcond=None)[0];e_=np.abs(M@q_-1);M=M[e_<max(.02,2.0*np.median(e_))]
            val=np.c_[v**2,2*v[:,1:]]@q_;print('dome fit',np.median(e_).round(4),np.percentile(val[(y<-.1)&(zz>.14)&(np.abs(x)>.06)&(np.abs(x)<.2)],[5,50,95]).round(3))
            zt=np.interp(y,[-.33,-.2,-.1,.0,.05,.2],[.128,.098,.066,.035,.028,.02]);front=(np.abs(x)<.05)&(y<-.10)&(zz>zt)
            cut|=(zz>zt)&((val<1.11)|(np.abs(x)<.215)&(y<-.02))&~front;cut|=front&(val<.99);cut|=(y>.10)|((zz<-.085)&(y>-.045))
        k=(x>=0)&~cut;ff=f[(k[f]).all(1)]
        cr=((x[f]>=0).any(1)&(x[f]<0).any(1)&~cut[f].any(1));v2=v.copy();v2[:,0]=np.maximum(v2[:,0],0);ff=np.r_[ff,f[cr]]
        co=comps(inv[ff],len(ix));cn=np.bincount(co[inv[ff[:,0]]]);ff=ff[cn[co[inv[ff[:,0]]]]>1500]
        a=np.radians(K['r']);v2=v2*np.array(K['s']);v2=np.c_[v2[:,0],v2[:,1]*np.cos(a)-v2[:,2]*np.sin(a),v2[:,1]*np.sin(a)+v2[:,2]*np.cos(a)]+np.array(K['p'])
        n=len(v2);V=np.r_[v2,v2*[-1,1,1]];F=np.r_[ff,ff[:,::-1]+n];u=np.unique(F);m=np.full(2*n,-1);m[u]=np.arange(len(u));save(N,V[u],m[F],np.r_[uv,uv][u],np.r_[mat,mat][u]);print(N,V[u].min(0).round(3),V[u].max(0).round(3),len(F))
