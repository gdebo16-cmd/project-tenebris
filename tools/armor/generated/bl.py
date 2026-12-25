# bl.py mesh.npz texprefix out.jpg views [rough_lo,rough_hi] : textured look; view q = the approved picture's own camera
import sys;sys.path.insert(0,'/home/user/w/gsrc');A=sys.argv[1:];sys.argv=['x']
from lib import *
from PIL import Image
sc=reset();studio(sc,back_y=1.6,span=2.4);bpy.context.view_layer.update();LI=[(o,o.matrix_world.copy()) for o in D.objects if o.type=='LIGHT']
z=np.load(A[0]);o=new_obj('a',z['v'],z['f'].tolist());u=o.data.uv_layers.new(name='uv');uv=z['uv'][z['f'].ravel()].copy();uv[:,1]=1-uv[:,1];u.data.foreach_set('uv',uv.astype('f4').ravel())
m=D.materials.new('m');m.use_nodes=True;N=m.node_tree;L=N.links;b=next(n for n in N.nodes if n.type=='BSDF_PRINCIPLED')
def im(i,cs):
    t=N.nodes.new('ShaderNodeTexImage');t.image=D.images.load(f'{A[1]}_{i}.png');t.image.colorspace_settings.name=cs;return t
c,r,n=im(0,'sRGB'),im(1,'Non-Color'),im(2,'Non-Color');L.new(c.outputs[0],b.inputs['Base Color']);s=N.nodes.new('ShaderNodeSeparateColor');L.new(r.outputs[0],s.inputs[0]);L.new(s.outputs[2],b.inputs['Metallic'])
lo,hi=[float(x) for x in A[4].split(',')] if len(A)>4 else (0,1);mr=N.nodes.new('ShaderNodeMapRange');mr.inputs[3].default_value=lo;mr.inputs[4].default_value=hi;L.new(s.outputs[1],mr.inputs[0]);L.new(mr.outputs[0],b.inputs['Roughness'])
nm=N.nodes.new('ShaderNodeNormalMap');L.new(n.outputs[0],nm.inputs[1]);L.new(nm.outputs[0],b.inputs['Normal']);o.data.materials.append(m)
V={'q':((-.35,-1,.10),(0,-.03,.90),1.95,768,1152),'b':((.35,1,.12),(0,-.03,.90),1.95,768,1152),'l':((1,-.35,.1),(0,-.03,.90),1.95,768,1152),'c':((-.35,-1,.10),(0,-.05,1.28),.72,1000,1000),'s':((-.35,-1,.10),(0,-.05,.75),.72,1000,1000),'t':((-.35,-1,.10),(0,-.05,.28),.62,1000,1000)}
ims=[]
for k in A[3]:
    d,t,h,w,H=V[k];d=np.array(d)/np.linalg.norm(d);yaw=math.atan2(d[0],-d[1])
    for x,M in LI:x.matrix_world=Matrix.Translation(Vector(t))@Matrix.Rotation(yaw,4,'Z')@M
    W=D.objects['Wall'];W.location=Vector(t)-Vector(d)*1.6;W.rotation_euler=Vector(d).to_track_quat('Z','Y').to_euler();camera(sc,t,h*4.72,85,d);g=sc.camera.data;g.sensor_fit='VERTICAL';g.sensor_height=18;render(sc,'/tmp/_bl.jpg',w,H,24);ims.append(Image.open('/tmp/_bl.jpg').copy())
R=Image.new('RGB',(sum(i.width for i in ims),ims[0].height));x=0
for i in ims:R.paste(i,(x,0));x+=i.width
R.save(A[2],quality=93)
