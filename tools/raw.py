import numpy as np,re
def load(fn):
    b=open(fn,'rb').read(); m=b.find('Binary:\n'.encode('utf-16-le')); h=b[:m].decode('utf-16-le'); d=b[m+16:]
    n=int(re.search(r'No\. Variables:\s*(\d+)',h)[1]); p=int(re.search(r'No\. Points:\s*(\d+)',h)[1])
    v=[l.split('\t')[2] for l in h.split('Variables:\n')[1].splitlines() if l.startswith('\t')][:n]
    a=np.frombuffer(d,dtype=np.dtype([('t','<f8'),('x','<f4',(n-1,))]),count=p)
    r={v[i+1]:a['x'][:,i] for i in range(n-1)}; r['t']=abs(a['t']); return r
