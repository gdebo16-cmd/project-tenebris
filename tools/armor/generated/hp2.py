# hp2.py : the open-faced helmet cut from the closed one, the crown's middle blade, the mail hood's sheet
import numpy as np,trimesh
from hp import save
from sheetlib import tube
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
from scipy.interpolate import splprep,splev
s01=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
B=np.load('/home/user/w/body.npz');fv,ft=B['face_v'].astype(float),B['face_t']
def join(N,parts):
    V=[];F=[];U=[];M=[];o=0
    for v,f,uv,mat in parts: V.append(v);F.append(np.asarray(f)+o);U.append(uv if uv is not None else np.zeros((len(v),2)));M.append(np.full(len(v),mat) if np.isscalar(mat) else mat);o+=len(v)
    save(N,np.concatenate(V),np.concatenate(F),np.concatenate(U),np.concatenate(M));print(N,o)
# --- open face: the closed helmet without its visor plates
if __name__=='__main__':
    z=np.load('looks/h1b_slit/hh.npz');v,f,mat,uv=z['v'].copy(),z['f'],z['mat'].copy(),z['uv']
    front=np.where(v[:,1]<-.115,-.115-(-.115-v[:,1])*.42,v[:,1]);w=s01((-.05-v[:,1])/.05)*(1-s01((v[:,2]-1.672)/.075));v[:,1]=v[:,1]*(1-w)+front*w
    v[:,1]=np.where(v[:,1]>.10,.10+(v[:,1]-.10)*.6,v[:,1])
    half=np.array([(.0,1.694),(.030,1.694),(.062,1.690),(.0875,1.676),(.0885,1.662),(.080,1.640),(.067,1.600),(.050,1.566),(.028,1.542),(.0,1.533)])
    def smooth(p,n,k=3): t=splprep(p.T,s=0,k=k)[0];return np.stack(splev(np.linspace(0,1,n),t),1)
    c=smooth(half,220,2);poly=np.r_[c,(c*[-1,1])[::-1]];from matplotlib.path import Path
    cen=v[f].mean(1);frontal=cen[:,1]<-.03;cut=frontal&Path(poly).contains_points(cen[:,[0,2]])
    slit=mat[f[:,0]]==99;keep=~cut;out=trimesh.Trimesh(v,f,process=False);R=RR(out)
    def onto(p,az=0): # x,z -> outer surface point and normal, from the front
        o=np.c_[p[:,0],np.full(len(p),-1.),p[:,1]];l,ri,ti=R.intersects_location(o,np.tile([0,1.,0],(len(o),1)),multiple_hits=False);P=np.full((len(p),3),np.nan);P[ri]=l;y=P[:,1];g=np.isnan(y);y[g]=np.interp(np.where(g)[0],np.where(~g)[0],y[~g]);from scipy.ndimage import gaussian_filter1d as g1;return np.c_[p[:,0],g1(y,3),p[:,1]]
    # where the old eye slit still shows beside the new opening, close it with plate: the opening swallows it, the rest is bridged
    loop=np.r_[c,(c*[-1,1])[::-1][1:-1]];q_=loop*1.0;mid=np.array([0,1.62]);L3=onto(mid+(loop-mid)*1.035);L3[:,[0,2]]=loop;N=np.tile([0,-1.,0],(len(L3),1));rope=tube(L3+[0,-.0008,0],N,.0030,.0030,k=10,closed=True)
    top=onto(np.array([[0,1.700],[0,1.712]]))[:,1].min();H=np.linspace(0,1,44);zc=1.716-.128*H;yc=top-.002+np.where(H>.1,-.010*np.sin((H-.1)/.9*np.pi*.75),0);w_=np.interp(H,[0,.25,.75,1],[.017,.0125,.015,.0185]);r=np.stack([np.c_[-w_,yc+.003,zc],np.c_[0*w_,yc-.0065,zc],np.c_[w_,yc+.003,zc],np.c_[0*w_,yc-.0035,zc]],1).reshape(-1,3);i=np.arange(176).reshape(44,4);j=np.roll(i,-1,1);q=np.stack([i[:-1],j[:-1],j[1:],i[1:]],-1).reshape(-1,4);F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]],[[2,1,0],[3,2,0]],[[172,173,174],[172,174,175]]];nb=trimesh.Trimesh(r,F,process=False);nb=nb if nb.volume>0 else trimesh.Trimesh(r,F[:,::-1],process=False);nv,nf=nb.vertices,nb.faces
    for _ in range(3): nv,nf=trimesh.remesh.subdivide(nv,nf)
    k=H>.17;ln=np.c_[w_[k],yc[k]+.002,zc[k]];e_=np.linspace(1,-1,12)[1:-1];ln=np.r_[ln,np.c_[w_[-1]*e_,np.full(10,yc[-1]-.002),np.full(10,zc[-1])],(ln*[-1,1,1])[::-1]];nrope=tube(ln,np.tile([0,-1.,0],(len(ln),1)),.0024,.0026,k=10)
    band_a=np.linspace(-np.pi,np.pi,240,endpoint=False);d=np.c_[np.sin(band_a),-np.cos(band_a),np.zeros(240)];o=np.array([0,-.01,1.706])+d*.6;l,ri,ti=R.intersects_location(o,-d,multiple_hits=False);P=np.zeros((240,3));P[ri]=l;bn=tube(P+d*.0006,d,.0030,.0026,k=10,closed=True)
    Vr,Fr=rope;Vb,Fb=bn;mat2=np.where(mat==3,np.where(v[:,2]>1.60,2,3),mat)
    join('h2b_barbute',[(v,f[keep],uv,mat2),(Vr,Fr,None,3),(Vb,Fb,None,3),(np.array(nv),np.array(nf),None,2),(nrope[0],nrope[1],None,3)])
    # --- crown: its middle blade as a clean pointed blade
    z=np.load('looks/h3_diadem/hh.npz');v,f=z['v'],z['f'];x,y,zz=v.T;bad=(np.abs(x)<.017)&(zz>1.745);k=~bad[f].any(1);fr=v[(np.abs(x)<.004)&(zz<1.742)&(zz>1.728)];y0=fr[:,1].min();print('front of band',y0)
    H=np.linspace(0,1,40);w_=.021*(np.interp(H,[0,.18,.45,1],[.62,.80,1.,0.02]));th=.0085*np.interp(H,[0,.5,1],[1,.9,.05]);zc=1.722+.138*H;yc=y0+.004+.030*H**1.3
    eg=.0013*np.interp(H,[0,.9,1],[1,1,.2]);r=np.stack([np.c_[-w_,yc-eg,zc],np.c_[0*w_,yc-th-eg*.3,zc],np.c_[w_,yc-eg,zc],np.c_[w_,yc+eg,zc],np.c_[0*w_,yc+th*.6+eg*.3,zc],np.c_[-w_,yc+eg,zc]],1);nr=r.reshape(-1,3);i=np.arange(240).reshape(40,6);j=np.roll(i,-1,1);q=np.stack([i[:-1],j[:-1],j[1:],i[1:]],-1).reshape(-1,4);F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]];F=np.r_[F,[[2,1,0],[3,2,0],[4,3,0],[5,4,0]]]
    bl=trimesh.Trimesh(nr,F,process=False);bl=bl if bl.volume>0 else trimesh.Trimesh(nr,F[:,::-1],process=False);v3,f3=bl.vertices,bl.faces
    for _ in range(3): v3,f3=trimesh.remesh.subdivide(v3,f3)
    join('h3_diadem',[(v,f[k],z['uv'],z['mat']),(np.array(v3),np.array(f3),None,2)])


