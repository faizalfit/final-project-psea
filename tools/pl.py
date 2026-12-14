import sys;from raw import load;import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as p
k=sys.argv[1:];f,a=p.subplots(4,len(k),figsize=(7*len(k),11),squeeze=False)
for j,x in enumerate(k):
    r=load(f'sim_{x}/02_komponen_nyata.raw');t=r['t']*1e3
    a[0][j].plot(t,r['V(vout)']);a[0][j].set_title(x);a[1][j].plot(t,r['I(L1)']);a[2][j].plot(t,r['V(vc)'],t,r['V(ss)']);m=t>t[-1]-.06
    for n in('V(ramp)','V(vc)','V(gate)','V(sw)'):a[3][j].plot(t[m],r[n][m],label=n)
    a[3][j].legend()
p.savefig('pl.png',dpi=60)
