import json,struct,os
D='/tmp/cf/ComfyUI/models/diffusion_models/'; f=open(D+'pixal3d_bf16.safetensors','rb'); n=struct.unpack('<Q',f.read(8))[0]; h=json.loads(f.read(n)); m=h.pop('__metadata__',None); base=8+n
for out,pre in (('p_struct','model.structure_model'),('p_512','model.img2shape_512'),('p_1024','model.img2shape'),('p_tex','model.shape2txt')):
    ks=[k for k in h if k.startswith(pre+'.') or not k.startswith('model.')]; nh={};o=0
    for k in ks: a,b=h[k]['data_offsets']; nh[k]=dict(h[k],data_offsets=[o,o+b-a]); o+=b-a
    j=json.dumps(nh).encode(); j+=b' '*(-len(j)%8)
    with open(D+out+'.safetensors','wb') as g:
        g.write(struct.pack('<Q',len(j))); g.write(j)
        for k in ks: a,b=h[k]['data_offsets']; f.seek(base+a); g.write(f.read(b-a))
    print(out,len(ks),o/1e9,flush=True)
os.remove(D+'pixal3d_bf16.safetensors')
