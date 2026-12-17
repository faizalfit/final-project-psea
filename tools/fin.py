from raw import load;import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as p,numpy as np
import os
G=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','gambar')+'/'
p.rcParams.update({'axes.grid':True,'grid.alpha':.3,'axes.spines.top':False,'axes.spines.right':False,'font.size':10})
def s(a,r,k,c,l,m=None,o=0):
    t=(r['t']-o)*(1e3 if o==0 else 1e6);m=slice(None) if m is None else m
    a.plot(t[m],r[k][m],c=c,lw=1,label=l)
C=['#2a78d6','#d1491f','#1b8a5a']
I=[load(f'sim_{x}/01_ideal_circuitjs.raw') for x in('i18','i3')];R=[load(f'sim_{x}/02_komponen_nyata.raw') for x in('r18','r12','r3')]
f,a=p.subplots(2,1,figsize=(9,6),sharex=True)
for r,c,l in zip(I,C[::2],('set -18 V','set -3 V')):s(a[0],r,'V(vout)',c,l);s(a[1],r,'I(L1)',c,l)
a[0].set_ylabel('Vout (V)');a[1].set_ylabel('Arus induktor (A)');a[1].set_xlabel('waktu (ms)');a[0].legend();a[0].set_title('Replika ideal: startup tanpa soft-start');f.tight_layout();f.savefig(G+'hasil_ideal.png',dpi=110)
f,a=p.subplots(2,1,figsize=(9,6),sharex=True)
for r,c,l in zip(R,C,('set -18 V','set -12 V','set -3 V')):s(a[0],r,'V(vout)',c,l);s(a[1],r,'I(L1)',c,l)
a[0].set_ylabel('Vout (V)');a[1].set_ylabel('Arus induktor (A)');a[1].set_xlabel('waktu (ms)');a[0].legend();a[0].set_title('Komponen nyata: soft-start, lalu beban 47 ke 23,5 ohm pada 130 ms');f.tight_layout();f.savefig(G+'hasil_nyata_transien.png',dpi=110)
r=R[0];m=r['t']>.17994;f,a=p.subplots(3,1,figsize=(9,8),sharex=True)
s(a[0],r,'V(ramp)',C[0],'ramp',m,.17994);s(a[0],r,'V(vcl)',C[1],'kontrol (vcl)',m,.17994);s(a[1],r,'V(gate)',C[2],'gate',m,.17994);s(a[1],r,'V(sw)',C[0],'node sw',m,.17994);s(a[2],r,'I(L1)',C[0],'I(L1)',m,.17994)
for x,y in zip(a,('V','V','A')):x.set_ylabel(y);x.legend(loc='upper right')
a[2].set_xlabel('waktu (µs)');a[0].set_title('Komponen nyata: bentuk gelombang switching, Vout = -18 V, 23,5 ohm');f.tight_layout();f.savefig(G+'hasil_nyata_switching.png',dpi=110)
r=I[1]
for t in(.02,.03,.04,.05,.0599):print(t,np.interp(t,r['t'],r['V(vout)']),np.interp(t,r['t'],r['V(vc)']))
r=R[0];print('ID pk',max(-r['Id(M1)']) if 'Id(M1)' in r else list(r)); print('sw min',r['V(sw)'].min(),'t to -17.5',r['t'][np.argmax(r['V(vout)']<-17.5)])
for n,q in zip(('18','12','3'),R):
  m=q['t']>.175;T=q['t'][m];D=q['V(gate)'][m]<6;print(n,'D',np.trapezoid(D*1.,T)/(T[-1]-T[0]),'Idiode avg',np.trapezoid(q['I(D2)'][m],T)/(T[-1]-T[0]))
