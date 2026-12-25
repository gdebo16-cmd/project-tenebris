# scraps of the oxblood set that belong to nothing
import numpy as np
H=dict(np.load('h5.npz'));v=H['v'];l=H['lab'];f=H['f'];x,y,z=v.T
k=(l==1)&(y<-.02)&(z<1.177)&(np.abs(x)<.12)
k|=(l==8)&(y<-.02)&(z<1.115)&(x<0)&(x>np.interp(z,[.91,1.0,1.10],[-.174,-.141,-.111]))
k|=(l==8)&(y<-.02)&(z<1.115)&(x>0)&(x<np.interp(z,[.9,1.0,1.06,1.10],[.13,.119,.109,.118]))
k|=(l==8)&(y<-.0)&(((x>.12)&(z<np.interp(x,[.15,.23],[.860,.876])))|((x<-.183)&(x>-.21)&(z<.868)))
k&=~H['brass'];H['f']=f[(~k)[f].all(1)];print('cut',len(f)-len(H['f']));np.savez('h5.npz',**H)
