# place.py mesh.npz pic_info.txt -> function to_world(v): Pixal3D space to Umbria's metres, through the camera the picture was drawn with
import numpy as np,re
def frame(info,d=(-.35,-1,.10),t=(0,-.03,.90),h=1.95,W=768,H=1152):
    s=open(info).read();S=float(re.search(r'S ([\d.]+)',s)[1]);cx,cy=[float(x) for x in re.search(r'center ([\d.]+) ([\d.]+)',s).groups()]
    d=np.array(d,float);d/=np.linalg.norm(d);D=h*4.72;f=85/18*H
    R=np.cross([0,0,1.],d);R/=np.linalg.norm(R);U=np.cross(d,R);C=np.array(t)+d*D
    a=-d+R*(cx-W/2)/f-U*(cy-H/2)/f;a/=np.linalg.norm(a)          # axis through the middle of the cut-out
    B=-a;R2=np.cross(U,B);R2/=np.linalg.norm(R2);U2=np.cross(B,R2);k=D*S/f*1.0
    return dict(C=C,R=R2,U=U2,B=B,k=k,mid=C-B*D)
def to_world(v,F): return F['mid']+F['k']*(v[:,[0]]*F['R']+v[:,[1]]*F['U']+v[:,[2]]*F['B'])
def project(p,H=1152,W=768,d=(-.35,-1,.10),t=(0,-.03,.90),h=1.95):
    d=np.array(d,float);d/=np.linalg.norm(d);R=np.cross([0,0,1.],d);R/=np.linalg.norm(R);U=np.cross(d,R);q=p-(np.array(t)+d*h*4.72);z=-(q@d);f=85/18*H
    return np.c_[W/2+q@R/z*f,H/2-q@U/z*f],z
