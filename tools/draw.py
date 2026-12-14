import os,re,sys,math;import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as p
from gen_asc import ROT
L=os.path.expandvars(r'%LOCALAPPDATA%/LTspice/lib/sym/');D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','ltspice')+'/'
def go(fn,out,w,h,ymax):
    f=p.figure(figsize=(w,h));a=f.add_axes([0,0,1,1]);ends={}
    sym=None;names=[];win={};cur=None
    def T(x,y):
        X,Y=ROT[cur[2]](x,y);return X+cur[0],Y+cur[1]
    for l in open(D+fn,encoding='latin1'):
        k=l.split()
        if k[0]=='WIRE':
            x1,y1,x2,y2=map(int,k[1:]);a.plot([x1,x2],[y1,y2],c='#0040c0',lw=1.1)
            for q in((x1,y1),(x2,y2)):ends[q]=ends.get(q,0)+1
        elif k[0]=='FLAG':
            x,y=int(k[1]),int(k[2])
            if k[3]=='0':
                for i,d in enumerate((12,8,3)):a.plot([x-d,x+d],[y+i*5]*2,c='k',lw=1)
            else:a.text(x,y-3,k[3],fontsize=7,color='#b00000',ha='center',va='bottom',bbox=dict(fc='w',ec='none',pad=.3,alpha=.7))
        elif k[0]=='SYMBOL':
            cur=(int(k[2]),int(k[3]),k[4]);q=k[1].replace('\\\\','/');fp=D+q+'.asy' if os.path.exists(D+q+'.asy') else L+q+'.asy';win={}
            for m in open(fp,encoding='latin1'):
                g=m.split()
                if not g:continue
                if g[0]=='LINE':
                    P,Q=T(int(g[2]),int(g[3])),T(int(g[4]),int(g[5]));a.plot([P[0],Q[0]],[P[1],Q[1]],c='k',lw=1.1)
                elif g[0] in('CIRCLE','ARC'):
                    x1,y1,x2,y2=map(int,g[2:6]);cx,cy,rx,ry=(x1+x2)/2,(y1+y2)/2,abs(x2-x1)/2,abs(y2-y1)/2;s,e=0,2*math.pi
                    if g[0]=='ARC':
                        v=list(map(int,g[6:10]));s=math.atan2(-(v[1]-cy),v[0]-cx);e=math.atan2(-(v[3]-cy),v[2]-cx)
                        if e<=s:e+=2*math.pi
                    pts=[T(cx+rx*math.cos(s+(e-s)*i/20),cy-ry*math.sin(s+(e-s)*i/20)) for i in range(21)];a.plot(*zip(*pts),c='k',lw=1.1)
                elif g[0]=='WINDOW':win[g[1]]=(int(g[2]),int(g[3]),g[4])
        elif k[0]=='WINDOW':win[k[1]]=(int(k[2]),int(k[3]),k[4])
        elif k[0]=='SYMATTR' and k[1] in('InstName','Value'):
            w0=win.get('0' if k[1]=='InstName' else '3')
            if w0:
                X,Y=T(w0[0],w0[1]);h={'VB':('center','bottom'),'VT':('center','top'),'Ce':('center','center')}.get(w0[2][:2],('left','center'))
                a.text(X,Y,' '.join(k[2:]),fontsize=7,ha=h[0],va=h[1],color='#205020')
        elif k[0]=='TEXT' and k[5][0]==';':a.text(int(k[1]),int(k[2]),' '.join(k[5:])[1:],fontsize=9 if k[4]=='2' else 13,color='#333')
    for q,n in ends.items():
        if n>=3:a.plot(*q,'s',c='#0040c0',ms=3.5)
    a.set_aspect('equal');a.axis('off');y=a.get_ylim();a.set_xlim(90,w*100+60 if 0 else a.get_xlim()[1]+40);a.set_ylim(ymax,-130);f.savefig(out,dpi=110);p.close(f)
os.makedirs(D+'../gambar',exist_ok=True)
go('01_ideal_circuitjs.asc',D+'../gambar/skematik_ideal.png',18,11,1000);go('02_komponen_nyata.asc',D+'../gambar/skematik_nyata.png',21,13,1240)
