import json,math,glob,collections,os
APD=json.loads(open('/home/claude/sim/airports.js').read().split('const APD=')[1].split(';\n')[0]);R='/home/claude/raw/nav/'
def objs(a,rad=4200):
    r=a[5][0];b0=(r[2]+r[4])/2;l0=(r[3]+r[5])/2;k=math.cos(math.radians(b0));o=[];seen=set()
    for root in(R+'ds/',R+'ce/') if a[0]=='EDDF' else (R+'ce/',):
        for f in sorted(glob.glob(root+'Objects/*/*/*.stg')):
            for l in open(f,encoding='latin1'):
                p=l.split()
                if len(p)<6 or p[0] not in('OBJECT_STATIC','OBJECT_STATIC_AGL','OBJECT_SHARED','OBJECT_SHARED_AGL'):continue
                try:lo,la,el,h=map(float,p[2:6])
                except:continue
                if math.hypot((la-b0)*111320,(lo-l0)*111320*k)>rad:continue
                q=(p[1],round(la,5),round(lo,5))
                if q in seen:continue
                seen.add(q);o.append((p[0],p[1],la,lo,el,h,[float(x) for x in p[6:8]] if len(p)>7 else [0,0],os.path.dirname(f)+'/'+p[1]))
    return o
if __name__=='__main__':
    for a in APD:
        o=objs(a);st=[x for x in o if 'STATIC' in x[0]];sh=collections.Counter(x[1].split('/')[-1] for x in o if 'SHARED' in x[0]);print(a[0],len(st),'vorhanden',sum(os.path.exists(x[7]) for x in st),[x[1] for x in st][:70],'| shared',sum(sh.values()),sh.most_common(8))
