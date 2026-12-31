import sys;sys.path.insert(0,'/home/claude/conv');import export as X;from build import *;from pitls import C,SKP
import fast_simplification as fs;from scipy.spatial import cKDTree
INC={'a320':r'fd_complete|PFD1|PFD2|ND\.ac|ND_R|Upper-ECAM|Lower-ECAM|IESI','b738':r'cockpit\.ac|flightdesk|warning-unit|autopilot-panel|efis-control|EFIS|nd_l|nd_r|clock|standby|vor\.ac|Overhead|cockpitseat|yoke|pedals|pedestal|boeing','b744':r'^cockpit\.ac|overhead|forward|brake-pressure|stby|chronometer|seats|yokes','a388':r'^fd_(?!hud|brk)'}
EXC=r'(?i)(?<!no_)hud|hotspot|_on$|_on\.|illumin|glare\.|reflect|\.lit|axis|clickspot|pick|uecam.screen2|inop|light_cone|curtain|^shadow|dome.*light|_light_on|checklist|qrh|efb|\.canvas'
def SCR(k,p):
    n=p['name'];y=p['v'].mean(0)[1]
    if k=='a320':
        return {'pfd1.screen':'pfd','pfd2.screen':'pfd','ND.screen':'nd','ND_R.screen':'nd','uecam.screen':'eng','lecam.screen':'sys'}.get(n)
    if k=='a388':return {'nd.l':'x','nd.r':'x','ewd':'x','vsd.l':'x','vsd.r':'x','sd':'x','mfd.l':'x','mfd.r':'x','Cube.237':'pfd','Cube.236':'nd','Cube.229':'eng','Cube.232':'nd','Cube.233':'pfd','Cube.224':'mfd','Cube.038':'sys','Cube.221':'mfd'}.get(n) if (p['tex'] and re.search('screen|canvas',p['tex'])) else None
    return {'pfdScreen':'pfd','ndScreenL':'nd','ndScreenR':'nd','upperEICASScreen':'eng','lowerEICASScreen':'sys','Upper-EICAS-Screen':'eng','Lower-EICAS-Screen':'sys'}.get(n)
def psig(p):
    s=p.lstrip('/')
    if re.search(r'controls/flight/aileron|yoke.*aileron',s) and 'trim' not in s:return('cx',1)
    if re.search(r'controls/flight/elevator$|yoke.*elevator',s):return('cy',1)
    if re.search(r'throttle',s) and 'rev' not in s:return('thr',1)
    if re.search(r'controls/flight/flaps|flap.*lever',s):return('flap',1)
    if re.search(r'controls/gear/gear-down|gear-lever',s):return('gear',1)
    if re.search(r'controls/flight/rudder$',s):return('cr',1)
QF=0
def mkuv(cp,cu,ar):
    def at(j,x,fb):
        if ar[j]<1e-9:return fb
        a,b,c=cp[3*j:3*j+3];e1,e2=b-a,c-a;d=np.asarray(x)-a;G=np.array([[e1@e1,e1@e2],[e1@e2,e2@e2]])
        if np.linalg.cond(G)>4e3:return fb
        u,v=np.linalg.solve(G,[d@e1,d@e2]);A,B,C_=[np.array(q) for q in cu[3*j:3*j+3]];return tuple((A+u*(B-A)+v*(C_-A)).tolist()) if abs(u)<3 and abs(v)<3 else fb
    return at
def run(k):
    ps=model(H+C[k],H+CF[k]['root'],[lambda q:any(s in q[len(H):] for s in SKP.split('|'))]);o=[];n0=n1=0
    qs=[]
    for p in ps:
        # große Einzelobjekte in zusammenhängende Teile zerlegen
        if p['s'] and re.search(INC[k],p['file']) and sum(len(s[2])-2 for s in p['s'])>15000 and not re.search(EXC,p['name']):
            from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
            _,inv=np.unique(np.round(p['v'],5),axis=0,return_inverse=True);inv=inv.reshape(-1);a=[inv[s[2][0][0]] for s in p['s'] for q in s[2][1:]];b=[inv[q[0]] for s in p['s'] for q in s[2][1:]];n=inv.max()+1
            _,lb=connected_components(coo_matrix((np.ones(len(a)),(a,b)),shape=(n,n)),directed=False);g=collections.defaultdict(list)
            for s in p['s']:g[lb[inv[s[2][0][0]]]].append(s)
            for c in g.values():
                ids=sorted({q[0] for s in c for q in s[2]});mp={x:i for i,x in enumerate(ids)};d=dict(p);d['v']=p['v'][ids];d['s']=[(f,m,[(mp[q[0]],q[1],q[2]) for q in R]) for f,m,R in c];d['cc']=1;qs.append(d)
        else:qs.append(p)
    ps=qs
    for p in ps:
        shell=(k=='b744' and re.search('cockpitshell',p['name']+' '.join(p['par'])))or(k=='b738' and p['name']=='windows.frame')
        if not(re.search(INC[k],p['file']) or shell) or not p['s']:continue
        p['scr']=SCR(k,p)
        if p['scr']=='x' or (not p['scr'] and re.search(EXC,p['name'])):continue
        d=p['v'].max(0)-p['v'].min(0);D=float(np.linalg.norm(d));t=sum(len(s[2])-2 for s in p['s']);n0+=t
        if not p['scr'] and D<(.012 if t<40 else .016):continue
        lim=int(max(60,min(t,1400+D*9000)*(.35 if D<.05 else .5 if D<.15 else 1))) if not QF else int(max(36,min(t,500+D*5500)*(.16 if D<.05 else .4 if D<.15 else 1)))
        if p.get('cc'):lim=int(min(t,60+D*3500)) if D>.04 else max(12,t//6)
        if t>lim*1.15 and (t>90 or p.get('cc') and t>24) and not p['scr']:
            ti=[];co={}
            for f,m,R in p['s']:
                for i in range(1,len(R)-1):ti.append((R[0],R[i],R[i+1],f,m))
            F=np.array([[a[0],b[0],c[0]] for a,b,c,_,_ in ti]);_,ui,inv=np.unique(np.round(p['v'],5),axis=0,return_index=True,return_inverse=True);inv=inv.reshape(-1);V=p['v'][ui]
            try:
                v2,f2=fs.simplify(V.astype(np.float32),inv[F].astype(np.int32),target_reduction=min(.92,1-lim/t))
                cp=np.array([p['v'][q[0]] for a in ti for q in a[:3]]);cu=[q[1:] for a in ti for q in a[:3]];ar=np.linalg.norm(np.cross(cp[1::3]-cp[0::3],cp[2::3]-cp[0::3]),axis=1);uvat=mkuv(cp,cu,ar);cm=[(a[3],a[4]) for a in ti for q in a[:3]];ct=cp.reshape(-1,3,3).mean(1);kd=cKDTree(cp);kt=cKDTree(ct);s=[]
                _,near=kd.query(v2);_,nt=kt.query(v2[f2].mean(1))
                for g,j in zip(f2,nt):fm=(ti[j][3],ti[j][4]);s.append((fm[0],fm[1],[(int(i),*uvat(j,v2[i],cu[near[i]])) for i in g]))
                p['v']=v2.astype(float);p['s']=s
            except Exception as e:pass
        n1+=sum(len(s[2])-2 for s in p['s']);A=[]
        for a in p['an']:
            if a['t'] not in('rotate','translate'):continue
            g=psig(a['p'])
            if a.get('i')==[]:a.pop('i')
            if g:A.append(dict(mn=a.get('min'),mx=a.get('max'),t=a['t'],s=g[0],k=g[1],f=a['f'],o=a['o'],ax=a['ax'],c=a['c'],**({'i':a['i']} if a.get('i') else {})))
        p['A']=A;p['gearpart']=False;o.append(p)
    print(k,'Teile',len(o),'Dreiecke',n0,'->',n1,'Bildschirme',[p['scr'] for p in o if p['scr']],'bewegt',collections.Counter(a['s'] for p in o for a in p['A']));X.p_['pit']=1;X.CF[k]['swap']={};X.main(k,o,k+'_pit',1.6)
if __name__=='__main__':run(sys.argv[1])
