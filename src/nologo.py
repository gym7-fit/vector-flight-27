# Firmenzeichen und Werbung aus den Flughafentexturen entfernen (Angaben in Anteilen der Textur)
import struct,json,io,numpy as np
from PIL import Image
import sys
R='/home/claude/raw/airp/%s.raw'
W={'EDDC':{'t79':0,'t83':[(.0,.6,.36,.72)]},'EDDF':{'t27':0,'t35':0,'t46':[(.02,.72,.22,1),(.3,.05,.4,.18),(.5,.74,1,1)],'t47':[(.21,.55,.33,.78)],'t39':[(.18,.75,.27,.86)]},
'EDDH':{'t11':0,'t16':0},'EDDM':{'t55':0},'EDDP':{'t12':0},'EDDW':{'t0':0,'t13':[(.62,.2,.86,.47)]},
'EDDK':{'t4':0,'t27':[(.43,.13,1,.46),(0,.28,.45,.46),(.1,.95,.95,1),(.15,.78,.7,.88),(.3,.03,.75,.11)],'t28':[(.43,.13,1,.46),(0,.28,.45,.46),(.1,.95,.95,1),(.15,.78,.7,.88),(.3,.03,.75,.11)],'t32':[(0,.0,1,.5)],'t35':[(.38,.15,.5,.28),(0,.64,.12,.72),(.38,.5,.5,.62)]},
'EDDL':{'t4':[(.38,.15,.5,.28),(0,.64,.12,.72),(.38,.5,.5,.62)]},'EDDS':{'t2':[(0,0,.52,.09)],'t3':[(0,0,.7,.1)],'t10':[(.38,.15,.5,.28),(0,.64,.12,.72),(.38,.5,.5,.62)],'t27':[(0,.8,.5,1)]},
'EDDV':{'t7':[(.02,.75,.22,.94),(.5,.75,.72,.94)],'t10':[(0,.25,1,.55)]}}
CT={'c_berlin':{'t0':[(.3,0,1,.28)],'t4':[(0,0,1,.36)]},'c_duesseldorf':{'t3':[(0,0,1,.24),(0,.38,.5,.6)]},'c_frankfurt':{'t3':0,'t26':0,'t33':0,'t36':0,'t39':0},'c_hamburg':{'t9':0},'c_hannover':{'t1':0},'c_leipzig':{'t3':[(.48,.05,.7,.2)]},'c_muenchen':{'t0':0},'c_stuttgart':{'t4':0}}
W={'ap_'+k:v for k,v in W.items()} if 'ap' in sys.argv else {}
if 'ap2' in sys.argv:W={'ap_EDDF':{'t8':0},'ap_EDDM':{'t31':0,'t35':0,'t54':0}} # Nachtrag V21
if 'city' in sys.argv:W.update(CT)
for ap,D in W.items():
    b=open(R%ap,'rb').read();l=struct.unpack('<I',b[:4])[0];h=json.loads(b[4:4+l]);base=4+l;blob=bytearray(b[base:]);n=0
    for t,rs in D.items():
        k=t+'.webp'
        if k not in h['tex']:print(ap,k,'fehlt');continue
        a,m=h['tex'][k];im=Image.open(io.BytesIO(bytes(blob[a:a+m])));al=im.mode=='RGBA';A=np.array(im);H,Wd=A.shape[:2]
        for x0,y0,x1,y1 in(rs or[(0,0,1,1)]):
            s=(slice(int(y0*H),int(np.ceil(y1*H))),slice(int(x0*Wd),int(np.ceil(x1*Wd))))
            if al and (rs==0):A[s]=0
            else:
                q=A[s];med=np.median(q[...,:3].reshape(-1,3)[(q[...,3].reshape(-1)>128)] if al and (q[...,3]>128).any() else q[...,:3].reshape(-1,3),axis=0);q[...,:3]=(med*.9+np.array([150,152,155])*.1 if rs else np.array([205,208,210])).astype('u1');A[s]=q
                if al:A[s][...,3]=np.where(A[s][...,3]>0,A[s][...,3],0)
        o=io.BytesIO();Image.fromarray(A).save(o,'WEBP',quality=80,lossless=False);d=o.getvalue();blob+=b'\0'*(-len(blob)%4);h['tex'][k]=[len(blob),len(d)];blob+=d;n+=1
    j=json.dumps(h,separators=(',',':')).encode();j+=b' '*(-(len(j)+4)%4);open(R%ap,'wb').write(struct.pack('<I',len(j))+j+bytes(blob));print(ap,n)
