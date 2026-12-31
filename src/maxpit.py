# Cockpits der 737 MAX 8 und 737-800 aus dem FlightGear-Projekt 737-MAX (GPL 2): gemeinsame Zelle, eigene Haupttafeln.
# var 1 = nur MAX, var 2 = nur 800
import sys,re,math,numpy as np
import maxrepo as MR,pit as PT,export as X
from build import *
from max8 import part,loft
from PIL import Image,ImageDraw,ImageFont
R=MR.R
open(R+'Models/pit8.xml','w').write('<?xml version="1.0"?><PropertyList><model><name>Cockpit</name><path>Aircraft/737-MAX/Models/Cockpit/cockpit.xml</path><offsets><x-m>-15.53823</x-m><z-m>0.81421</z-m></offsets></model></PropertyList>')
PT.C['b38m']='max/REXO-77_737-MAX/Models/pit8.xml';PT.SKP='Effects|Autopush|Services';PT.QF=1
PT.INC['b38m']=r'cockpit\.ac|OH-Panel'
PT.EXC=r'^light\.(?!base)|^MSG_|fail$|^caution|^warn|windshield|^screen|bypass|overheat|engage$|^ap\.(spd|course[12]|heading|altitude|vspeed)$|valve|^door$|^Plane\.(136|137|153)$|^Sphere'
OFF=np.array([-15.53823,0,.81421]);WH=[1,1,1]
SW={'texture1.png':(.455,.445,.42),'texture2.png':(.115,.115,.115),'texture3.png':(.60,.59,.56),'texture4.png':(.24,.02,.02),'texture6.png':(.52,.5,.46),'lever.png':(.70,.69,.66),'body.png':(.27,.265,.25),'Knob2.png':(.5,.49,.47),'fwd-pedestal.png':(.455,.445,.42),'Black.png':(.03,.03,.03),'socket.png':(.5,.5,.5),'switch.png':(.72,.72,.70)}
LIT={'annunciator-lit.png','mcp-enabled.png','forwardpanel-state-on.png','overhead-state-on-test.png','aft-overhead-state-on.png','pd-light-on.png'}
Y0,Y1,Z0,Z1=-.752,.772,-.217,.066
def ngtex():
    W,H_=4096,int(4096*(Z1-Z0)/(Y1-Y0));S=W/(Y1-Y0);im=Image.new('RGB',(W,H_),(118,115,108));d=ImageDraw.Draw(im);F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
    X_=lambda y:(y-Y0)*S;Z_=lambda z:(Z1-z)*S
    rs=np.random.RandomState(1);a=np.array(im).astype(float)+rs.normal(0,2.2,(H_,W,1));im=Image.fromarray(a.clip(0,255).astype(np.uint8));d=ImageDraw.Draw(im)
    for y in(-.515,-.275,-.165,.055,.275,.505):pass
    for y in(-.728,-.278,-.166,.052,.262,.748):d.line([X_(y),0,X_(y),H_],fill=(84,80,73),width=4)
    def screw(y,z):x,q=X_(y),Z_(z);d.ellipse([x-9,q-9,x+9,q+9],fill=(66,63,58));d.line([x-6,q-4,x+6,q+4],fill=(150,146,136),width=3)
    for y in(-.74,-.29,-.264,-.178,-.153,.04,.064,.25,.274,.76):
        for z in(.054,-.205):screw(y,z)
    def tx(y,z,t,s=22,c=(236,234,226),an='mm'):d.text((X_(y),Z_(z)),t,font=F(s),fill=c,anchor=an,align='center')
    def dial(y,z,r,marks,name,hand,sub=''):
        x,q,r=X_(y),Z_(z),r*S;d.ellipse([x-r*1.13,q-r*1.13,x+r*1.13,q+r*1.13],fill=(40,39,37));d.ellipse([x-r,q-r,x+r,q+r],fill=(8,8,9))
        for i,(an,t) in enumerate(marks):
            A=math.radians(an);d.line([x+r*.8*math.sin(A),q-r*.8*math.cos(A),x+r*.95*math.sin(A),q-r*.95*math.cos(A)],fill=(240,240,235),width=4)
            if t:d.text((x+r*.62*math.sin(A),q-r*.62*math.cos(A)),t,font=F(int(r*.22)),fill=(240,240,235),anchor='mm')
        A=math.radians(hand);d.line([x-r*.15*math.sin(A),q+r*.15*math.cos(A),x+r*.72*math.sin(A),q-r*.72*math.cos(A)],fill=(250,250,245),width=8);d.text((x,q+r*.32),name,font=F(int(r*.17)),fill=(225,225,220),anchor='mm')
    dial(-.222,-.135,.034,[(i*30,str(i*5) if i%2==0 else '') for i in range(12)],'RMI',298)
    dial(-.222,-.05,.0,[],'',0) if 0 else None
    # Mitte: Autobrake, Klappenanzeige, Fahrwerk
    fl=[('UP',0),('1',32),('2',62),('5',95),('10',128),('15',160),('25',195),('30',228),('40',262)]
    dial(.094,.008,.034,[(a,t) for t,a in fl],'FLAPS',0);tx(.094,.054,'FLAPS',20)
    dial(.094,-.165,.028,[(-120+i*60,str(i)) for i in range(5)],'BRAKE\nPSI',95);tx(.094,-.123,'HYD BRAKE PRESS',15)
    tx(.18,.056,'LANDING GEAR',22)
    for y,z,t in((.18,.032,'NOSE\nGEAR'),(.158,.006,'LEFT\nGEAR'),(.202,.006,'RIGHT\nGEAR')):
        x,q=X_(y),Z_(z);d.rectangle([x-48,q-30,x+48,q+30],fill=(16,17,16),outline=(60,58,54),width=4);d.text((x,q),t,font=F(20),fill=(60,235,110),anchor='mm',align='center')
    d.rounded_rectangle([X_(.171),Z_(-.03),X_(.189),Z_(-.15)],14,fill=(24,23,22));tx(.215,-.035,'UP',24);tx(.217,-.09,'OFF',24);tx(.215,-.146,'DN',24)
    tx(.18,-.183,'EXTEND 270K-.82M\nRETRACT 235K',15)
    for y in(-.62,.60):tx(y,.052,'',20)
    im.save('/tmp/ngpanel.png');return X_
def go():
    k='b38m';PT.SCR=lambda k,p:None;orig=X.main;X.p_['mx']=4096;ngtex();ot=X.tex
    def tx(k,ps,t,d):
        if t.startswith('ngpanel'):
            Image.open('/tmp/ngpanel.png').save(X.OUT+'air/b38mp_ngpanel.webp',quality=90,method=5);return'b38mp_ngpanel.webp'
        return ot(k,ps,t,d)
    X.tex=tx
    def cap(k_,o,out,rad):
        P=[];q=[]
        def quad(n,pts,rgb,scr=None,var=0,tex=None,uv=None):
            v=np.array(pts,float)+OFF;p=part(n,v,[[0,1,2,3]],rgb,two=1);p['scr']=scr;p['var']=var
            if tex:p['tex']=tex;p['s']=[(f,m,[(i,*uv[i]) for i,_,_ in r]) for f,m,r in p['s']]
            P.append(p)
        def face(n,y0,y1,z0,z1,x,rgb,scr=None,var=0):quad(n,[(x,y0,z0),(x,y1,z0),(x,y1,z1),(x,y0,z1)],rgb,scr,var)
        def box(n,y0,y1,z0,z1,x0,x1,rgb,var):
            v=np.array([(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)])+OFF;p=part(n,v,[[4,6,7,5],[0,1,5,4],[2,6,7,3],[1,3,7,5],[0,4,6,2]],rgb,two=1,crease=20);p['scr']=None;p['var']=var;P.append(p)
        # MAX: vier 15-Zoll-Schirme mit schwarzem Rahmen
        for (a,b),(l,r) in zip([(-.72,-.42),(-.38,-.08),(.06,.36),(.40,.70)],[('mfd','pfd'),('nd','eng'),('sys','nd'),('pfd','mfd')]):
            z0,z1=-.18,.05;face('dunkel',a,b,z0,z1,-.7225,(.006,.006,.008),var=1);m=(a+b)/2;w=.146;h=.205;c=(z0+z1)/2
            face('sl',m-.002-w,m-.002,c-h/2,c+h/2,-.7195,WH,l,1);face('sr',m+.002,m+.002+w,c-h/2,c+h/2,-.7195,WH,r,1)
        face('dunkel2',-.738,-.062,-.196,.062,-.7292,(.02,.02,.022),var=1);face('dunkel3',.044,.718,-.196,.062,-.7292,(.02,.02,.022),var=1)
        # Fahrwerkhebel der MAX rechts neben dem Reserveinstrument
        face('schlitz',-.013,-.004,-.165,-.055,-.7265,(.02,.02,.02),var=1)
        # Anzeigen im Autopilot-Bedienfeld, Tastenlichter, FMC-Bildschirme
        for n,a,b in(('mcr',-.261,-.225),('mspd',-.185,-.12),('mhdg',-.077,-.041),('malt',.004,.07),('mvs',.086,.15),('mcr',.23,.267)):face('mw',a,b,.171,.1905,-.6172,WH,n)
        for n,a,b,z in(('lcmd',.166,.18,.173),('lhdg',-.065,-.051,.122),('lvs',.063,.077,.122),('llvl',-.105,-.092,.122),('lalt',.029,.043,.122),('lspd',-.182,-.168,.122),('lspd',-.21,-.2,.181)):face('ml',a,b,z,z+.0042,-.6158,WH,n)
        for a,b in((-.2385,-.1335),(.1195,.2245)):
            o_=np.array([.37,.93])*.0022;quad('fmc',[(-.640+o_[0],a,-.277+o_[1]),(-.640+o_[0],b,-.277+o_[1]),(-.718+o_[0],b,-.246+o_[1]),(-.718+o_[0],a,-.246+o_[1])],WH,'fmc')
        # 800: Tafel mit sechs 8-Zoll-Schirmen, Reserveinstrument, Fahrwerkhebel
        x=-.7215;quad('ng',[(x,Y0,Z0),(x,Y1,Z0),(x,Y1,Z1),(x,Y0,Z1)],WH,None,2,'ngpanel.png',[(0,0),(1,0),(1,1),(0,1)])
        for c,s in((-.612,'pfd'),(-.392,'nd'),(-.056,'eng'),(.378,'nd'),(.624,'pfd')):
            zc=-.07;b=.104;box('du',c-b,c+b,zc-b,zc+b,x,x+.007,(.085,.085,.09),2);face('g',c-.092,c+.092,zc-.092,zc+.092,x+.010,(.006,.006,.008),var=2);face('s',c-.087,c+.087,zc-.087,zc+.087,x+.013,WH,s,2)
        box('isfd',-.258,-.186,-.055,.022,x,x+.007,(.085,.085,.09),2);face('s',-.25,-.194,-.046,.013,x+.011,WH,'pfd',2)
        box('hebel',.1765,.1835,-.146,-.136,x,x+.05,(.7,.69,.66),2);GH=len(P)-1;v,f=loft([[(x+.05+.012*math.cos(a)+.012,s_,-.141+.014*math.sin(a)) for a in np.linspace(0,2*math.pi,20,endpoint=False)] for s_ in(.170,.190)],cap0=True,cap1=True);p=part('rad',np.array(v)+OFF,f,(.72,.71,.69),two=1);p['scr']=None;p['var']=2;P.append(p);box('hebel',-.0115,-.0055,-.158,-.149,-.727,-.68,(.7,.69,.66),1);v,f=loft([[(-.668+.012*math.cos(a),s_,-.1535+.013*math.sin(a)) for a in np.linspace(0,2*math.pi,20,endpoint=False)] for s_ in(-.018,.001)],cap0=True,cap1=True);p=part('rad',np.array(v)+OFF,f,(.72,.71,.69),two=1);p['scr']=None;p['var']=1;P.append(p)
        for p in P:
            if p['name'] in('hebel','rad'):p['A']=[dict(mn=None,mx=None,t='translate',s='gear',k=1,f=1,o=0,ax=np.array([0,0,1.]),c=np.zeros(3),i=[[0,.095],[1,0]])]
        A,Bq=np.array([-.722,-.232]),np.array([-.545,-.318]);n=np.array([.437,.9]);
        def sl(n_,h,m,l,rgb,scr=None):# geneigter unterer Schirm zwischen den Eingabegeräten
            a=A+(Bq-A)*m+n*l;b=Bq-(Bq-A)*m+n*l;quad(n_,[(b[0],-h,b[1]),(b[0],h,b[1]),(a[0],h,a[1]),(a[0],-h,a[1])],rgb,scr,2)
        sl('lb',.1,0,.010,(.085,.085,.09));sl('lg',.09,.05,.0135,(.006,.006,.008));sl('ls',.086,.07,.017,WH,'sys')
        for p in o:
            n=p['name'];t=os.path.basename(p['tex']) if p['tex'] else None
            if t in LIT:continue
            m=p['v'].mean(0)-OFF
            if n.startswith('frame') or re.match(r'Cube\.(088|09[5-9])$|Cylinder\.019$',n):p['var']=1
            if abs(m[1])<.1 and m[0]<-.53 and -.36<m[2]<-.2 and not re.match(r'pedestal|cdu|pd\.tex',n):p['var']=1
            if m[0]<-.70 and -.21<m[2]<.066 and not p.get('var') and not n.startswith('ap'):p['var']=1
            def col(c):p['tex']=None;p['mats']=[dict(name='m',rgb=list(c),emis=[0]*3,spec=[.3]*3,shi=[20],trans=[0.])];p['s']=[(f,0,r) for f,_,r in p['s']]
            if n.startswith('frame'):col((.055,.055,.058))
            elif t=='shell-tex.png':
                g=(.43,.42,.40);w=(.60,.59,.565);fl=(.13,.13,.135);S=[]
                for f,_,r in p['s']:
                    z=np.mean([p['v'][a[0]][2] for a in r])-OFF[2];S.append((f,2 if z<-.86 else 0 if np.mean([a[1] for a in r])<.5 else 1,r))
                p['tex']=None;p['mats']=[dict(name='m',rgb=list(c),emis=[0]*3,spec=[.3]*3,shi=[20],trans=[0.]) for c in(g,w,fl)];p['s']=S
            elif t in SW:col(SW[t])
            elif t is None:col((.17,.18,.205) if n.startswith('seat') else (.09,.09,.09) if re.match('tiller|handle|speaker',n) else (.66,.65,.62))
            # bewegliche Teile: Säule, Steuerhorn, Schub, Klappen, Störklappen, Pedale
            def an(sg,f,ax,c,t='rotate'):return dict(mn=None,mx=None,t=t,s=sg,k=1,f=f,o=0,ax=np.array(ax,float),c=np.array(c,float)+OFF)
            col_=an('cy',7,(0,1,0),(-.38,0,-.9));side=-1 if m[1]<0 else 1
            if n.startswith(('column',)):p['A']=[col_]
            if n.startswith(('yoke.','h-trim','ap.disc')) and m[0]>-.45:p['A']=[col_,an('cx',58,(-.96,0,-.28),(-.335,side*.4775,-.165))]
            if re.match(r'pd\.n[12]|at\.disc',n):p['A']=[an('thr',-46,(0,1,0),(-.30,0,-.33))]
            if n=='pd.flaps':p['A']=[an('flap',62,(0,1,0),(-.36,0,-.33))]
            if n=='pd.speedbrake':p['A']=[an('spoil',52,(0,1,0),(-.40,0,-.36))]
            q.append(p)
        for p in q:p.setdefault('scr',None)
        orig(k_,q+P,'b737_pit',rad)
    PT.X.main=cap;PT.run(k)
if __name__=='__main__':go()
