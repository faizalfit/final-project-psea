import os
import os
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","ltspice")+os.sep
ROT={'R0':lambda x,y:(x,y),'R90':lambda x,y:(-y,x),'R180':lambda x,y:(-x,-y),'R270':lambda x,y:(y,-x),'M0':lambda x,y:(-x,y),'M180':lambda x,y:(x,-y)}
class Sch:
    def __init__(s): s.w=[];s.f=[];s.c=[];s.t=[]
    def wire(s,*p):
        for a,b in zip(p,p[1:]):
            if a!=b: s.w.append(f"WIRE {a[0]} {a[1]} {b[0]} {b[1]}")
    def lab(s,p,n): s.f.append(f"FLAG {p[0]} {p[1]} {n}")
    def gnd(s,p): s.lab(p,'0')
    def sym(s,k,x,y,r,name,val=None,win=(),attrs=()):
        l=[f"SYMBOL {k} {x} {y} {r}"]+[f"WINDOW {w}" for w in win]+[f"SYMATTR InstName {name}"]
        if val: l.append(f"SYMATTR Value {val}")
        l+= [f"SYMATTR {a}" for a in attrs]; s.c+=l
    # horizontal: pin kiri di (x,y)
    def hr(s,x,y,n,v): s.sym('res',x+96,y-16,'R90',n,v,("0 0 56 VBottom 2","3 32 56 VTop 2"))
    def hc(s,x,y,n,v): s.sym('cap',x+64,y-16,'R90',n,v,("0 0 32 VBottom 2","3 32 32 VTop 2"))
    def hd(s,x,y,n,v): s.sym('diode',x,y+16,'R270',n,v,("0 32 32 VTop 2","3 0 32 VBottom 2"))
    def hdl(s,x,y,n,v,k='diode'): s.sym(k,x+64,y-16,'R90',n,v,("0 0 32 VBottom 2","3 32 32 VTop 2"))
    # vertikal: pin atas di (x,y)
    def vr(s,x,y,n,v): s.sym('res',x-16,y-16,'R0',n,v)      # bawah y+80
    def vl(s,x,y,n,v,*a): s.sym('ind',x-16,y-16,'R0',n,v,(),a)
    def vc(s,x,y,n,v,*a): s.sym('cap',x-16,y,'R0',n,v,(),a)  # bawah y+64
    def vs(s,x,y,n,v): s.sym('voltage',x,y-16,'R0',n,v)      # bawah y+80
    def op(s,x,y,n,flip,vp,vn,par):  # flip: In+ di atas
        s.sym('OpAmps\\\\UniversalOpAmp2',x,y,'M180' if flip else 'R0',n,None,("0 24 -48 Left 2",) if not flip else ("0 24 48 Left 2",),par)
        t,b=(vn,vp) if flip else (vp,vn)
        s.lab((x,y-32),t); s.lab((x,y+32),b)
    def text(s,x,y,t,size=2,cmd=False): s.t.append(f"TEXT {x} {y} Left {size} {'!' if cmd else ';'}{t}")
    def save(s,fn,w=3000,h=1800):
        open(OUT+fn,'w',newline='\r\n',encoding='latin1').write('\n'.join(["Version 4",f"SHEET 1 {w} {h}"]+s.w+s.f+s.c+s.t)+'\n')

def ramp(s,par,vp,vn,Rrst,Rrise,Rh1,Rh2,C):
    # U1 Schmitt @(256,192), U2 integrator @(720,192)
    s.op(256,192,'U1',False,vp,vn,par); s.op(720,192,'U2',False,vp,vn,par)
    s.wire((224,176),(144,176),(144,192)); s.gnd((144,192))
    s.wire((224,208),(176,208),(176,320),(208,320)); s.hr(208,320,'R1',Rh1)
    s.wire((288,320),(368,320),(368,192),(288,192)); s.lab((368,320),'sq')
    s.wire((368,192),(432,192),(432,176)); s.wire((432,176),(432,80)); s.hd(432,80,'D1','1N4148')
    s.wire((496,80),(512,80)); s.hr(512,80,'R3',Rrst); s.wire((592,80),(624,80),(624,176))
    s.wire((432,176),(480,176)); s.hr(480,176,'R4',Rrise); s.wire((560,176),(624,176),(688,176))
    s.wire((624,80),(624,0),(688,0)); s.hc(688,0,'C1',C); s.wire((752,0),(832,0),(832,192),(752,192))
    s.wire((688,208),(656,208),(656,240)); s.gnd((656,240))
    s.wire((832,192),(832,416),(400,416)); s.hr(320,416,'R2',Rh2); s.wire((320,416),(176,416),(176,320))
    s.wire((832,192),(912,192)); s.lab((912,192),'ramp')

def ea(s,par,vp,vn,x,y,Rc,Cc,Cp):
    # error amp, In- = sum, In+ = gnd, out = vc
    s.op(x,y,'U3',False,vp,vn,par)
    s.wire((x-32,y+16),(x-64,y+16),(x-64,y+48)); s.gnd((x-64,y+48))
    s.wire((x-32,y-16),(x-128,y-16)); s.wire((x-128,y-16),(x-128,y-112),(x-112,y-112)); s.hr(x-112,y-112,'R5',Rc)
    s.wire((x-32,y-112),(x,y-112)); s.hc(x,y-112,'C2',Cc); s.wire((x+64,y-112),(x+112,y-112))
    s.wire((x-128,y-112),(x-128,y-208),(x-16,y-208)); s.hc(x-16,y-208,'C3',Cp); s.wire((x+48,y-208),(x+112,y-208),(x+112,y),(x+32,y))
    s.wire((x+112,y),(x+176,y)); s.lab((x+176,y),'vc')
    s.wire((x-128,y-16),(x-192,y-16)); s.lab((x-192,y-16),'sum')

# ---------------- 1. replika ideal
s=Sch(); P=("Value2 Avol=1Meg GBW=100Meg Slew=1000Meg","SpiceLine Ilimit=1 Rail=0 Vos=0")
ramp(s,P,'+15V','-15V','470','9.5k','20k','10k','1n')
ea(s,P,'+15V','-15V',560,720,'1k','220n','1n')
s.op(1200,208,'U4',True,'+5V','0',P)
s.wire((1168,192),(1104,192)); s.lab((1104,192),'ramp'); s.wire((1168,224),(1104,224)); s.lab((1104,224),'vc')
s.wire((1232,208),(1328,208)); s.lab((1328,208),'pwm'); s.wire((1328,208),(1328,224)); s.vr(1328,224,'R6','10k'); s.gnd((1328,304))
# daya
s.vs(960,560,'Vin','{Vin}'); s.gnd((960,640)); s.wire((960,560),(960,496),(1040,496)); s.lab((960,496),'vin')
s.sym('sw',1024,496,'R270','S1','SWI',("0 72 56 VTop 2","3 52 56 VTop 2")) # A(1040) B(1120) NC+(1104,544) NC-(1056,544)
s.wire((1104,544),(1104,592)); s.lab((1104,592),'pwm'); s.wire((1056,544),(1056,560)); s.gnd((1056,560))
s.wire((1120,496),(1200,496),(1264,496)); s.lab((1200,496),'sw'); s.wire((1200,496),(1200,544)); s.vl(1200,544,'L1','22µ','SpiceLine Rser=10m'); s.gnd((1200,624))
s.hdl(1264,496,'D2','DI'); s.wire((1328,496),(1424,496),(1552,496),(1680,496)); s.lab((1680,496),'vout')
s.wire((1424,496),(1424,544)); s.vc(1424,544,'C4','1m','SpiceLine Rser=10m'); s.gnd((1424,608))
s.wire((1552,496),(1552,544)); s.vr(1552,544,'Rload','12'); s.gnd((1552,624))
s.wire((1680,496),(1680,544)); s.vr(1680,544,'R7','12k'); s.wire((1680,624),(1680,656)); s.vr(1680,656,'Rpot','{60k*pos+1}')
s.wire((1680,736),(1680,768)); s.lab((1680,752),'sum'); s.vr(1680,768,'R8','10k'); s.wire((1680,848),(1680,880)); s.vs(1680,880,'Vref','2.5'); s.gnd((1680,960))
for i,(n,v,l) in enumerate([('V1','15','+15V'),('V2','-15','-15V'),('V3','5','+5V')]):
    s.vs(960+i*144,800,n,v); s.lab((960+i*144,800),l); s.gnd((960+i*144,880))
s.text(144,-96,'REPLIKA IDEAL CircuitJS - Inverting Buck-Boost, voltage mode, kompensator Type 2',3)
s.text(144,480,'RAMP GENERATOR ~100 kHz'); s.text(368,820,'ERROR AMPLIFIER TYPE 2'); s.text(1104,96,'KOMPARATOR PWM'); s.text(1104,432,'DAYA')
s.text(144,960,'.param Vin=12 pos=1',2,True); s.text(368,960,'pos=0 -> Vout=-3V ; pos=1 -> Vout=-18V')
s.text(144,992,'.tran 0 60m 0 100n startup',2,True)
s.text(144,1024,'.model SWI SW(Ron=50m Roff=1Meg Vt=2.5 Vh=-.5)',2,True); s.text(144,1056,'.model DI D(Ron=20m Roff=1Meg Vfwd=.6 epsilon=.1)',2,True)
s.text(144,1088,'.save V(vout) V(vc) V(vcl) V(ramp) V(pwm) V(sw) I(L1) I(D2)',2,True)
s.text(144,1120,'.meas Vo AVG V(vout) FROM 55m TO 60m\\n.meas Vpp PP V(vout) FROM 59.9m TO 60m\\n.meas Vomin MIN V(vout)\\n.meas ILpk MAX I(L1) FROM 55m TO 60m\\n.meas ILstart MAX I(L1) FROM 0 TO 55m\\n.meas fA FIND time WHEN V(ramp)=0 RISE=3000\\n.meas fB FIND time WHEN V(ramp)=0 RISE=3100\\n.meas fsw PARAM 100/(fB-fA)',2,True)
s.save('01_ideal_circuitjs.asc',1900,1400)

# ---------------- 2. komponen nyata
s=Sch(); P=("Value2 Avol=200k GBW=3Meg Slew=13Meg","SpiceLine Ilimit=20m Rail=1.5 Vos=3m")
ramp(s,P,'+12V','-12V','1.5k','6.8k','47k','10k','2.2n')
ea(s,P,'+12V','-12V',560,720,'1k','220n','1n')
# soft start + pembatas duty (U4)
s.op(560,992,'U4',True,'+12V','-12V',P)
s.wire((528,976),(432,976)); s.lab((432,976),'vc'); s.wire((528,1008),(336,1008)); s.lab((336,1008),'ss')
s.wire((592,992),(640,992)); s.hdl(640,992,'D3','1N4148'); s.wire((704,992),(736,992)); s.hr(736,992,'R9','22k'); s.wire((816,992),(880,992)); s.lab((880,992),'sum')
s.wire((176,912),(176,880)); s.lab((176,880),'+12V'); s.vc(176,912,'C5','2.2µ'); s.wire((176,976),(176,1008),(176,1040)); s.wire((176,1008),(336,1008)); s.vr(176,1040,'R10','39k'); s.lab((176,1120),'-12V')
s.wire((304,1008),(304,1040)); s.vr(304,1040,'R11','{Rlim}'); s.gnd((304,1120))
s.wire((656,1088),(688,1088)); s.lab((656,1088),'ss'); s.hd(688,1088,'D4','1N4148'); s.wire((752,1088),(832,1088),(832,1168),(768,1168)); s.wire((832,1088),(880,1088)); s.lab((880,1088),'vcl')
s.hr(688,1168,'R13','4.7k'); s.wire((656,1168),(688,1168)); s.lab((656,1168),'vc')
# PWM LM311 + totem pole
s.sym('LM311',1200,208,'R0','U5','LM311'); s.lab((1200,160),'+12V'); s.lab((1200,256),'-12V'); s.wire((1224,256),(1256,256)); s.gnd((1256,256))
s.wire((1168,192),(1104,192)); s.lab((1104,192),'ramp'); s.wire((1168,224),(1104,224)); s.lab((1104,224),'vcl')
s.wire((1248,208),(1328,208),(1424,208)); s.lab((1328,208),'cmp'); s.vr(1328,96,'R6','470'); s.wire((1328,176),(1328,208)); s.lab((1328,96),'+12P')
s.sym('npn',1456,112,'R0','Q1','2N2222',("0 72 32 Left 2","3 72 60 Left 2")); s.sym('pnp',1456,304,'M180','Q2','2N2907',("0 72 64 Left 2","3 72 36 Left 2"))
s.wire((1424,208),(1424,160),(1456,160)); s.wire((1424,208),(1424,256),(1456,256)); s.wire((1520,208),(1584,208)); s.lab((1520,112),'+12P'); s.gnd((1520,304))
s.hr(1584,208,'R12','10'); s.wire((1664,208),(1728,208)); s.lab((1728,208),'gate')
# daya
s.vs(960,560,'Vin','PWL(0 0 2m {Vin})'); s.gnd((960,640)); s.wire((960,560),(960,496)); s.hr(960,496,'Rsrc','30m'); s.wire((1040,496),(1088,496),(1168,496)); s.lab((1088,496),'+12P')
s.wire((1088,496),(1088,544)); s.vc(1088,544,'C6','2m','SpiceLine Rser=25m'); s.gnd((1088,608))
# PMOS R90?: gunakan R270 -> D(0,-48) G(80,0) S(96,-48)  ; M90 tak dipakai. R90: D(0,48) G(-80,0) S(-96,48)
s.sym('pmos',1264,448,'R90','M1','IRF9540N',("0 72 48 VBottom 2","3 72 48 VTop 2")) # D(1264,496) G(1184,448) S(1168,496)
s.wire((1184,448),(1184,416)); s.lab((1184,416),'gate')
s.wire((1264,496),(1312,496),(1376,496)); s.lab((1312,496),'sw'); s.wire((1312,496),(1312,544)); s.vl(1312,544,'L1','100µ','SpiceLine Ipk=3 Rser=80m'); s.gnd((1312,624))
s.hdl(1376,496,'D2','MBR20100CT','schottky'); s.wire((1440,496),(1536,496),(1664,496),(1792,496),(1984,496)); s.lab((1984,496),'vout')
s.wire((1536,496),(1536,544)); s.vc(1536,544,'C4','940µ','SpiceLine Rser=30m'); s.gnd((1536,608))
s.wire((1664,496),(1664,544)); s.vr(1664,544,'Rload','{RL}'); s.gnd((1664,624))
s.wire((1792,496),(1792,544)); s.vr(1792,544,'Rstep','{RL}'); s.sym('sw',1792,624,'R0','S1','SWL'); s.gnd((1792,720)); s.wire((1792,624),(1792,640))
s.wire((1744,704),(1712,704)); s.lab((1712,704),'stp'); s.wire((1744,656),(1728,656),(1728,672)); s.gnd((1728,672))
s.wire((1984,496),(1984,544)); s.vr(1984,544,'R7','10k'); s.wire((1984,624),(1984,656)); s.vr(1984,656,'Rpot','{50k*pos+1}')
s.wire((1984,736),(1984,768)); s.lab((1984,752),'sum'); s.vr(1984,768,'R8','8.2k'); s.wire((1984,848),(1984,880)); s.lab((1984,864),'+2V5')
s.vs(1984,880,'Vref_TL431','2.495'); s.gnd((1984,960))
for i,(n,v,l) in enumerate([('V1','PWL(0 0 1m 12)','+12V'),('V2','PWL(0 0 1m -12)','-12V'),('V3','PULSE(0 5 {tstep} 1u 1u 1)','stp')]):
    s.vs(1040+i*240,800,n,v); s.lab((1040+i*240,800),l); s.gnd((1040+i*240,880))
s.text(144,-96,'INVERTING BUCK-BOOST - KOMPONEN NYATA (TL074 + LM311 + IRF9540N + MBR20100CT)',3)
s.text(144,480,'RAMP GENERATOR ~50 kHz (TL074 A,B)'); s.text(720,820,'ERROR AMP TYPE 2 (TL074 C)'); s.text(432,900,'SOFT-START + BATAS DUTY (TL074 D)'); s.text(1104,64,'PWM + DRIVER GATE'); s.text(1380,432,'DAYA')
s.text(144,1216,'.param Vin=12 pos=1 RL=47 Rlim=18k tstep=130m',2,True); s.text(800,1216,'pos=0 -> -3V ; pos=1 -> -18V. Beban 47 ohm, jadi 2 x 47 ohm paralel (23,5 ohm) saat t=tstep')
s.text(144,1248,'.tran 0 180m 0 200n',2,True); s.text(144,1280,'.lib komponen.lib',2,True); s.text(144,1312,'.model SWL SW(Ron=10m Roff=10Meg Vt=2.5 Vh=-.5)',2,True)
s.text(144,1344,'.save V(vout) V(vc) V(vcl) V(ramp) V(gate) V(sw) V(ss) V(cmp) V(+12P) I(L1) I(Vin) I(C4) I(C6) I(D2) I(Rload) I(Rstep) Is(M1) Id(M1) Ig(M1)',2,True)
s.text(144,1376,'.meas Vo_half AVG V(vout) FROM 120m TO 129m\\n.meas Vo AVG V(vout) FROM 170m TO 180m\\n.meas Vpp PP V(vout) FROM 179.9m TO 180m\\n.meas Vomin MIN V(vout)\\n.meas Vdroop MAX V(vout) FROM 130m TO 180m\\n.meas ILpk MAX I(L1) FROM 170m TO 180m\\n.meas ILstart MAX I(L1) FROM 0 TO 129m\\n.meas ILmaxall MAX I(L1)',2,True)
s.text(1104,1376,'.meas Pin AVG -V(+12P)*I(Vin) FROM 170m TO 180m\\n.meas Pout AVG V(vout)*(I(Rload)+I(Rstep)) FROM 170m TO 180m\\n.meas eff PARAM 100*abs(Pout)/abs(Pin)\\n.meas Irms_M RMS Is(M1) FROM 175m TO 180m\\n.meas Irms_Co RMS I(C4) FROM 175m TO 180m\\n.meas Irms_Ci RMS I(C6) FROM 175m TO 180m\\n.meas Pm AVG V(+12P,sw)*Is(M1) FROM 175m TO 180m\\n.meas fA FIND time WHEN V(ramp)=0 RISE=3000\\n.meas fB FIND time WHEN V(ramp)=0 RISE=3100\\n.meas fsw PARAM 100/(fB-fA)\\n.meas rmax MAX V(ramp) FROM 170m TO 180m\\n.meas rmin MIN V(ramp) FROM 170m TO 180m\\n.meas vcav AVG V(vc) FROM 170m TO 180m',2,True)
s.save('02_komponen_nyata.asc',2200,1700)
