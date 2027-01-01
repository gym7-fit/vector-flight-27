# Wahrzeichen der Städte: freie FlightGear-Modelle (GPL, D-ECHO/CentralEuropeCustomScenery, D-Sven/Frankfurt) und eigene Modelle aus Grundkörpern, je Stadt ein Paket
import sys,re,os,glob,math,numpy as np
sys.argv=sys.argv[:1]+[a for a in sys.argv[1:]];import airp as A
K={'berlin':(52.5180,13.3700),'hamburg':(53.5480,9.9860),'muenchen':(48.1640,11.5850),'koeln':(50.9410,6.9560),'frankfurt':(50.1120,8.6700),'stuttgart':(48.7780,9.1900),'duesseldorf':(51.2280,6.7700),'leipzig':(51.3350,12.3850),'dresden':(51.0500,13.7800),'hannover':(52.3730,9.7600),'nuernberg':(49.4450,11.0650),'bremen':(53.0770,8.8250),'luebeck':(53.8660,10.6840),'erfurt':(50.9770,11.0260),'rostock':(54.0900,12.1380),'neuschwanstein':(47.5575,10.7497),'brocken':(51.7991,10.6156)}
W=re.compile(r'(?i)dom\b|dom[._]|colonius|hohenz|koeln_arena|fernsehturm|reichstag|hauptbahnhof|charite|debis|europacenter|ihz|kudamm|paul_loebe|postbank|pyramide|kreisel|FunkturmB|Teufels|parkinn|rathaus|treptower|Gasometer|ffm_|goetheturm|Eiserner|HeinrichHertz|Koehlbrand|AOLArena|StMich|Dammtorwall|Radisson|Augustinum|Faultuerme|Elbphil|Kattwyk|Moorburg|Norderelbbr|Mundsburg|berlinertor|Deichtor|NeueElb|ChannelT|planetarium|Telemax|Telemoritz|Fallturm|Weserstadion|Messeturm|Wintergarten|Gondwana|leipzig_|CityHochhaus|wasserturm|frauenkirche|tvtower|fernmeldeturm|funkturm|gaskessel|mercedesbenzarena|gaisburg|kw_muenster|stadtbib|heilands|herzjesu|landtag|konzernz|neues_schloss|jubil|bmw|olympiaturm|flughafenbr|messe_d|ltu_arena|360bridge|Victoria|rheinturm|stadtwerketurm|neuschwanstein|Brocken|HighFlyer')
NO=re.compile(r'(?i)EDD|star_10m|solar|tf_kw|Ueberseering')
# ---- eigene Grundkörper: x Süd, y Ost, z hoch ----
class B:
    def __init__(s):s.v=[];s.f=[];s.m=[]
    def mat(s,c):
        c=tuple(c)
        if c not in s.m:s.m.append(c)
        return s.m.index(c)
    def q(s,P,c):
        a=len(s.v);s.v+=[list(p) for p in P];s.f.append((32,s.mat(c),[(a+i,0,0) for i in range(len(P))]))
    def box(s,x,y,z0,z1,dx,dy,c,ct=None):s.pr([(x-dx/2,y-dy/2),(x+dx/2,y-dy/2),(x+dx/2,y+dy/2),(x-dx/2,y+dy/2)],z0,z1,c,ct)
    def pr(s,P,z0,z1,c,ct=None,sc=1):
        cx=sum(p[0] for p in P)/len(P);cy=sum(p[1] for p in P)/len(P);T=[(cx+(x-cx)*sc,cy+(y-cy)*sc,z1) for x,y in P];n=len(P)
        for i in range(n):j=(i+1)%n;s.q([(*P[i],z0),(*P[j],z0),T[j],T[i]],c)
        if sc>.01:s.q(T,ct or c)
    def rd(s,x,y,pf,c,n=16,ex=1):   # Drehkörper, Profil [(r,z)], Farbe einzeln oder je Ring
        for i in range(len(pf)-1):
            (r0,z0),(r1,z1)=pf[i],pf[i+1];k=c[i] if isinstance(c,list) else c
            for j in range(n):
                a,b=2*math.pi*j/n,2*math.pi*(j+1)/n;P=[(x+r0*math.cos(a)*ex,y+r0*math.sin(a),z0),(x+r0*math.cos(b)*ex,y+r0*math.sin(b),z0),(x+r1*math.cos(b)*ex,y+r1*math.sin(b),z1),(x+r1*math.cos(a)*ex,y+r1*math.sin(a),z1)]
                if r1<.02:P=P[:3]
                if r0<.02:P=[P[0],P[2],P[3]]
                s.q(P,k)
    def gable(s,x0,x1,y0,y1,z0,z1,c,ax='y'):
        if ax=='y':
            m=(x0+x1)/2;s.q([(x0,y0,z0),(x0,y1,z0),(m,y1,z1),(m,y0,z1)],c);s.q([(x1,y1,z0),(x1,y0,z0),(m,y0,z1),(m,y1,z1)],c)
            for y in(y0,y1):s.q([(x0,y,z0),(x1,y,z0),(m,y,z1)],c)
        else:
            m=(y0+y1)/2;s.q([(x0,y0,z0),(x1,y0,z0),(x1,m,z1),(x0,m,z1)],c);s.q([(x1,y1,z0),(x0,y1,z0),(x0,m,z1),(x1,m,z1)],c)
            for x in(x0,x1):s.q([(x,y0,z0),(x,y1,z0),(x,m,z1)],c)
    def out(s):return[dict(name='eigen',v=np.array(s.v,float),s=s.f,tex=None,dir='',mats=[dict(rgb=m,emis=(0,0,0),trans=[0]) for m in s.m],crease=35,rep=(1,1),off=(0,0),an=[],par=[],file='eigen')]
BR=(.50,.27,.20);ST=(.62,.57,.48);SD=(.70,.64,.52);CU=(.36,.55,.47);RT=(.58,.27,.18);GR=(.46,.47,.48);WH=(.82,.82,.80);DK=(.14,.16,.18);GO=(.72,.55,.2);GL=(.16,.22,.27);SL=(.28,.30,.32)
def wins(b,x,y,w,z0,z1,c=DK,n=2):
    for s in(1,-1):
        for i in range(n):
            o=(i-(n-1)/2)*w/n*.95;k=w/n*.38;e=w/2+.06
            b.q([(x+o-k/1,y+s*e,z0),(x+o+k,y+s*e,z0),(x+o+k,y+s*e,z1),(x+o-k,y+s*e,z1)],c);b.q([(x+s*e,y+o-k,z0),(x+s*e,y+o+k,z0),(x+s*e,y+o+k,z1),(x+s*e,y+o-k,z1)],c)
def tower(b,x,y,w,h,sp,c,cs,n=2):      # Kirchturm mit Spitzhelm
    b.box(x,y,0,h,w,w,c);wins(b,x,y,w,h*.82,h*.95,n=n);wins(b,x,y,w,h*.55,h*.7,n=n);p=[(x+w/2*q*1.02,y+w/2*r*1.02) for q,r in((1,1),(-1,1),(-1,-1),(1,-1))];b.pr(p,h,h+sp,cs,sc=.01)
def church(b,L,Wd,hw,hr,c,cr,y0=0):  # Schiff in Ost-West-Richtung
    b.box(0,y0+L/2,0,hw,Wd,L,c);b.gable(-Wd/2-.5,Wd/2+.5,y0,y0+L,hw,hr,cr)
    for i in range(int(L/7)):
        for s in(1,-1):y=y0+4+i*7;b.q([(s*(Wd/2+.08),y-1,hw*.25),(s*(Wd/2+.08),y+1,hw*.25),(s*(Wd/2+.08),y+1,hw*.85),(s*(Wd/2+.08),y-1,hw*.85)],DK)
def m_frauen():
    b=B();church(b,92,39,30,52,BR,RT,8)
    for x in(-14.5,14.5):
        b.box(x,5,0,80,12.5,12.5,BR);wins(b,x,5,12.5,66,76);wins(b,x,5,12.5,40,50);b.rd(x,5,[(6,80),(5.6,86),(6.6,89),(6.2,93),(3.6,97),(1,99),(.3,101)],CU,14)
    return b
def m_arena(r1,r2,h,c,seat=(.5,.52,.55),field=(.16,.33,.12),n=48):
    b=B();pf=[(.93,0),(1,h*.28),(1.0,h*.6),(.95,h*.88),(.86,h),(.62,h*.95)]
    for i in range(len(pf)-1):
        for j in range(n):
            a,d=2*math.pi*j/n,2*math.pi*(j+1)/n;P=[(p[0]*r1*math.cos(t),p[0]*r2*math.sin(t),p[1]) for p,t in((pf[i],a),(pf[i],d),(pf[i+1],d),(pf[i+1],a))];k=c if i<4 else tuple(x*.92 for x in c);k=k if (i+j)%2 else tuple(x*.95 for x in k);b.q(P,k)
    for j in range(n):a,d=2*math.pi*j/n,2*math.pi*(j+1)/n;b.q([(.64*r1*math.cos(a),.64*r2*math.sin(a),h*.7),(.64*r1*math.cos(d),.64*r2*math.sin(d),h*.7),(.42*r1*math.cos(d),.42*r2*math.sin(d),1),(.42*r1*math.cos(a),.42*r2*math.sin(a),1)],seat)
    b.q([(.43*r1*math.cos(2*math.pi*j/n),.43*r2*math.sin(2*math.pi*j/n),1.) for j in range(n)],field);return b
def m_btor():
    b=B();w=62.5
    for i in range(6):
        x=-28+i*11.2
        if i in(0,5):x+=0
        b.box(x,0,0,14.5,1.6,10,SD)
        for y in(-5,5):b.rd(x,y,[(1.15,0),(.95,1),(.85,13.4),(1.15,14.5)],SD,12)
    b.box(0,0,14.5,17.5,w-5,13,SD);b.box(0,0,17.5,18.3,w-3.5,14,ST);b.box(0,0,18.3,21.2,30,10,SD)
    for x in(-2.4,-.8,.8,2.4):b.box(x,2.6,21.2,23.6,.7,3.2,CU);b.box(x,4.3,22.8,24.6,.5,1,CU)
    b.box(0,-.4,21.2,23,3.6,2.4,CU);b.rd(0,-.6,[(.8,23),(.6,25),(.1,26)],CU,8);b.box(0,-.6,25,28.3,.16,.16,CU)
    for s in(1,-1):
        b.box(s*37,-1,0,9.5,9,18,SD);b.gable(s*37-5,s*37+5,-10.5,8.5,9.5,12.5,ST)
    return b
def m_sieg():
    b=B();b.box(0,0,0,7.5,18.8,18.8,(.45,.3,.28));b.rd(0,0,[(7.5,7.5),(7.5,14)],(.45,.3,.28),20);b.rd(0,0,[(3.6,14),(3.4,48),(4.2,49),(4.2,51)],[SD,ST,ST],18)
    for z in(20,29,38):b.rd(0,0,[(3.7,z),(3.72,z+6)],GO,18)
    b.rd(0,0,[(2,51),(1.2,54),(1.6,59),(.9,64),(.2,67)],GO,10);b.q([(0,-4.5,63),(0,0,60),(0,4.5,63),(0,0,56.5)],GO);return b
def m_ged():
    b=B();tower(b,0,0,14,53,1,ST,CU);b.pr([(7,7),(-7,7),(-7,-7),(7,-7)],53,71,(.42,.4,.36),sc=.25);b.pr([(28+10*math.cos(a*math.pi/4+.39),10*math.sin(a*math.pi/4+.39)) for a in range(8)],0,20,(.12,.17,.3));b.pr([(-24+5*math.cos(a*math.pi/3),5*math.sin(a*math.pi/3)) for a in range(6)],0,53,(.13,.18,.32));return b
def m_voelk():
    b=B();c=(.33,.31,.28);b.box(0,0,0,16,70,60,c);b.box(0,0,16,34,46,46,c);b.rd(0,0,[(21,34),(20,58),(18,62),(18,68),(13,69),(13,80),(9,86),(4,90),(.1,91)],c,24)
    for i in range(12):a=i*math.pi/6;b.box(18.5*math.cos(a),18.5*math.sin(a),62,74,2.6,2.6,c)
    b.q([(30,-36,0.3),(30,-120,.3),(-30,-120,.3),(-30,-36,.3)],(.2,.27,.3));return b
def m_holst():
    b=B();b.box(0,0,0,20,11,12,BR);b.pr([(-6,-6),(6,-6),(6,6),(-6,6)],20,27,BR,sc=.5)
    for x in(-11,11):b.rd(x,0,[(6.2,0),(6.2,20.5),(6.7,21)],BR,18);b.rd(x,0,[(6.9,21),(.05,39)],SL,18);[b.rd(x,0,[(6.24,z),(6.26,z+1.1)],DK,18) for z in(7,14)]
    return b
def m_twin(h,sp,L,Wd,hw,hr,c=BR,cr=RT,cs=CU,w=11,d=13):
    b=B();church(b,L,Wd,hw,hr,c,cr,w*.5)
    for x in(-d,d):tower(b,x,0,w,h,sp,c,cs)
    return b
def m_single(h,sp,L,Wd,hw,hr,c=BR,cr=RT,cs=CU,w=12):b=B();church(b,L,Wd,hw,hr,c,cr,w*.5);tower(b,0,0,w,h,sp,c,cs);return b
def m_rathaus_h():
    b=B();b.box(0,0,0,22,75,120,SD);b.gable(-38,38,-60,60,22,31,RT);b.box(0,0,22,48,26,26,SD);wins(b,0,0,26,32,44,n=4);b.rd(0,0,[(14,48),(13.5,58),(10.5,68),(6,75),(3.4,77),(3.2,85),(2,90),(.3,97)],[CU]*7,20);return b
def m_rathaus_hh():
    b=B();b.box(0,0,0,24,70,111,(.52,.5,.44));b.gable(-16,16,-55,55,24,38,CU);b.gable(-35,-10,-55,55,24,33,CU);b.gable(10,35,-55,55,24,33,CU);b.box(-20,0,0,62,13,13,(.52,.5,.44));wins(b,-20,0,13,46,58);b.pr([(-26.5,-6.5),(-13.5,-6.5),(-13.5,6.5),(-26.5,6.5)],62,112,CU,sc=.02);return b
def m_burg():
    b=B();b.rd(0,0,[(6.2,0),(6,30)],ST,18);b.rd(0,0,[(7,30),(7,32),(.1,41)],RT,18);b.box(4,-55,0,16,14,60,ST);b.gable(-3.5,11.5,-86,-24,16,27,RT);b.box(-10,40,0,20,16,46,ST);b.gable(-18.5,-1.5,16,64,20,33,RT);tower(b,-4,62,9,38,14,ST,RT);return b
def m_tv(h,zk,rk,c=(.66,.66,.65)):
    b=B();b.rd(0,0,[(8,0),(5,h*.12),(3.4,zk-8)],c,16);b.rd(0,0,[(3.5,zk-8),(rk,zk-3),(rk*1.04,zk+4),(rk*.8,zk+9),(2.6,zk+13)],[c,DK,c,c],20);b.rd(0,0,[(1.7,zk+13),(1.3,zk+(h-zk)*.5),(.4,h)],[WH,(.7,.15,.12)],8);return b
def m_domerf():
    b=B();church(b,70,26,28,48,ST,SL,8)
    for x,h,s in((-9,46,30),(0,52,30),(9,46,30)):tower(b,x,4,8,h,s,ST,SL,1)
    for x in(-62,-53,-44):tower(b,x,30,7,40,34,ST,SL,1)
    b.box(-53,55,0,20,30,45,ST);b.gable(-69,-37,32,78,20,40,RT);return b
def m_ezb():
    b=B();g=(.33,.42,.47);b.pr([(-10,-38),(18,-34),(8,-8),(-16,-12)],0,185,g,GR);b.pr([(-4,-2),(24,2),(16,28),(-12,24)],0,165,g,GR)
    for z in range(8,160,8):b.pr([(-10.1,-38.1),(18.1,-34.1),(8.1,-7.9),(-16.1,-11.9)],z,z+.7,(.6,.65,.68))
    b.box(0,90,0,23,27,220,BR);return b
def m_olyst():b=m_arena(152,115,21,(.66,.62,.55));return b
OWN={'muenchen':[('Frauenkirche',48.13865,11.57280,0,m_frauen),('Arena_Froettmaning',48.21878,11.62472,0,lambda:m_arena(129,113,50,(.86,.87,.89)))],
'berlin':[('Brandenburger_Tor',52.51628,13.37771,0,m_btor),('Siegessaeule',52.51451,13.35012,0,m_sieg),('Gedaechtniskirche',52.50485,13.33503,0,m_ged),('Olympiastadion',52.51472,13.23946,0,m_olyst)],
'leipzig':[('Voelkerschlachtdenkmal',51.31237,12.41320,0,m_voelk),('Nikolaikirche',51.34045,12.37850,0,lambda:m_single(50,25,55,30,17,32,ST,RT,CU))],
'nuernberg':[('Kaiserburg',49.45795,11.07640,0,m_burg),('Lorenzkirche',49.45095,11.07760,0,lambda:m_twin(56,25,70,28,26,46,ST,RT,CU,10,11)),('Sebalduskirche',49.45515,11.07560,0,lambda:m_twin(55,26,62,26,24,42,ST,RT,CU,9,10)),('Fernmeldeturm',49.42590,11.03860,0,lambda:m_tv(292,185,15))],
'luebeck':[('Holstentor',53.86620,10.67965,90,m_holst),('Marienkirche',53.86765,10.68440,0,lambda:m_twin(62,63,86,34,36,52,BR,CU,CU,13,14)),('Dom',53.86050,10.68520,0,lambda:m_twin(58,57,110,34,20,36,BR,CU,CU,12,13)),('Petrikirche',53.86560,10.68210,0,lambda:m_single(50,58,40,30,20,34,BR,CU,CU)),('Jakobikirche',53.87110,10.68800,0,lambda:m_single(46,52,45,24,18,32,BR,CU,CU,10))],
'bremen':[('Dom',53.07530,8.80830,0,lambda:m_twin(56,36,80,30,26,42,ST,CU,CU,12,13)),('Rathaus',53.07590,8.80760,0,lambda:(lambda b:(b.box(0,0,0,16,20,42,(.5,.33,.25)),b.gable(-11,11,-22,22,16,29,CU),b)[2])(B()))],
'hannover':[('Neues_Rathaus',52.36735,9.73730,0,m_rathaus_h),('Marktkirche',52.37185,9.73530,0,lambda:m_single(66,31,45,26,20,36,BR,RT,CU,13))],
'dresden':[('Hofkirche',51.05385,13.73770,40,lambda:m_single(58,25,80,30,24,30,SD,GR,SD,12)),('Semperoper',51.05435,13.73520,0,lambda:(lambda b:(b.box(0,0,0,20,70,80,SD),b.box(0,8,20,34,34,48,SD,CU),b.gable(-18,18,-16,32,34,42,CU),b.rd(0,-40,[(34,0),(34,18),(31,20)],SD,28),b)[4])(B())),('Fernsehturm',51.04060,13.84110,0,lambda:m_tv(252,145,13))],
'erfurt':[('Dom_Severi',50.97580,11.02300,0,m_domerf)],'rostock':[('Petrikirche',54.09235,12.14230,0,lambda:m_single(53,64,55,26,24,36,BR,RT,CU,13)),('Marienkirche',54.08925,12.13900,0,lambda:m_single(54,32,70,34,30,44,BR,CU,CU,18))],
'hamburg':[('Rathaus',53.55035,9.99265,20,m_rathaus_hh),('Nikolai',53.54750,9.99060,0,lambda:(lambda b:(tower(b,0,0,13,75,72,(.2,.19,.18),(.2,.19,.18)),b)[1])(B())),('Petrikirche',53.55025,9.99640,0,lambda:m_single(60,72,45,30,20,34,BR,CU,CU,13)),('Katharinen',53.54600,9.99450,0,lambda:m_single(58,57,50,28,20,34,BR,CU,CU,12))],
'frankfurt':[('Kaiserdom',50.11066,8.68540,0,lambda:(lambda b:(church(b,60,24,22,38,(.48,.27,.2),SL,7),b.box(0,0,0,68,16,16,(.48,.27,.2)),wins(b,0,0,16,48,64),b.rd(0,0,[(7,68),(5.5,80),(2.5,88),(.2,95)],(.48,.27,.2),12),b)[4])(B())),('EZB',50.10945,8.70330,0,m_ezb)],
'stuttgart':[('Stiftskirche',48.77660,9.17750,0,lambda:m_twin(45,16,45,26,18,30,SD,RT,SL,10,10))],
'duesseldorf':[('St_Lambertus',51.22905,6.77250,0,lambda:m_single(34,38,45,24,18,30,BR,SL,SL,10))]}
def objs(a,rad=0):
    k=a[0][2:];la0,lo0=K[k];o=[];seen=set()
    for root in(('ds/','ce/') if k=='frankfurt' else ('ce/',)):
        for f in sorted(glob.glob('/home/claude/raw/nav/'+root+'Objects/*/*/*.stg')):
            for l in open(f,encoding='latin1'):
                p=l.split()
                if len(p)<6 or not p[0].startswith('OBJECT_STATIC'):continue
                try:lo,la,el,h=map(float,p[2:6])
                except:continue
                if math.hypot((la-la0)*111.3,(lo-lo0)*111.3*math.cos(math.radians(la0)))>10.6 or not W.search(p[1]) or NO.search(p[1]):continue
                q=(p[1],round(la,4),round(lo,4));fp=os.path.dirname(f)+'/'+p[1]
                if q in seen or not os.path.exists(fp) or any(os.path.basename(x[1])==os.path.basename(p[1]) and abs(x[2]-la)<.0006 and abs(x[3]-lo)<.0009 for x in o):continue
                seen.add(q);o.append(('OBJECT_STATIC_AGL',p[1],la,lo,0.,h,[0,0],fp))
    for n,la,lo,h,fn in OWN.get(k,[]):A.cache['eigen/'+n]=fn().out();o.append(('OBJECT_STATIC_AGL','eigen/'+n,la,lo,0.,h,[0,0],'eigen/'+n))
    return o
if __name__=='__main__':
    src=open(A.__file__).read().replace('(Q[:,:,[0,2]]+4400)/4*16','(Q[:,:,[0,2]]+11000)/10*16').replace('mask=[mo,2200,4]','mask=[mo,2200,10]').replace("OUT+'ap_'+a[0]+'.raw'","OUT+a[0].lower()+'.raw'").replace('|bridge|glass','|glass');src=src[:src.index("if __name__=='__main__'")]
    import re as r_;src=r_.sub(r"SKIP=re\.compile\(.*?\)\n","SKIP=re.compile(r'^$')\n",src,count=1,flags=re.S) if 0 else src
    exec(compile(src,'airp','exec'),A.__dict__);A.objs=objs;A.SKIP=re.compile(r'(?i)^nichts$');A.LAMP=re.compile('^nichts$')
    for k,(la,lo) in K.items():
        if len(sys.argv)<2 or k in sys.argv:
            try:A.build(['c_'+k,k,'','','',[['','',la,lo,la,lo]]],512)
            except Exception as e:import traceback;traceback.print_exc()
