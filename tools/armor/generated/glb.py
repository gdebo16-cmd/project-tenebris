import json,struct,sys,numpy as np,io
from PIL import Image
b=open(sys.argv[1],'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);B=b[28+n:]
def acc(i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];t={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];o=v.get('byteOffset',0)+a.get('byteOffset',0);return np.frombuffer(B,t,a['count']*k,o).reshape(-1,k)
p=j['meshes'][0]['primitives'];print(len(p),p[0],j['nodes'],j.get('materials'),[ (i.get('mimeType')) for i in j.get('images',[])])
P=p[0]['attributes'];v=acc(P['POSITION']);uv=acc(P['TEXCOORD_0']);f=acc(p[0]['indices']).reshape(-1,3);print(v.shape,f.shape,v.min(0),v.max(0))
np.savez(sys.argv[2],v=v,f=f.astype('i4'),uv=uv)
for i,im in enumerate(j['images']): w=j['bufferViews'][im['bufferView']];o=w.get('byteOffset',0);I=Image.open(io.BytesIO(B[o:o+w['byteLength']]));print(i,I.size,I.mode);I.save(sys.argv[2][:-4]+f'_{i}.png',compress_level=1)
