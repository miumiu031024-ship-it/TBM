from pathlib import Path
import gzip,re,numpy as np

def bytes_field(path):
 p=Path(path)
 if not p.exists():p=p.with_name(p.name+'.gz')
 return (gzip.open(p,'rb').read() if p.suffix=='.gz' else p.read_bytes())
def internal_field(path):
 b=bytes_field(path);m=re.search(rb'internalField\s+nonuniform\s+List<(scalar|vector)>\s+(\d+)\s*\(',b)
 if m:
  n=int(m.group(2));c=3 if m.group(1)==b'vector' else 1
  if re.search(rb'format\s+binary;',b[:1400]):
   a=np.frombuffer(b,dtype='<f8',offset=m.end(),count=n*c)
  else:
   tail=b[m.end():];end=re.search(rb'\n\s*\)\s*;',tail);assert end,'cannot find internal list end'
   raw=tail[:end.start()].replace(b'(',b' ').replace(b')',b' ');a=np.fromstring(raw.decode(),sep=' ');assert len(a)==n*c,(path,len(a),n,c)
  return a.reshape(-1,c) if c==3 else a
 m=re.search(rb'internalField\s+uniform\s+(\([^;]*\)|[^;]+);',b);assert m,path
 return np.fromstring(m.group(1).replace(b'(',b' ').replace(b')',b' ').decode(),sep=' ')
def boundary_field(path,name):
 b=bytes_field(path);start=b.find(b'boundaryField');assert start>=0
 m=re.search(rb'\b'+name.encode()+rb'\s*\{([^{}]*?)\}',b[start:],re.S);assert m,(path,name)
 block=m.group(1);v=re.search(rb'\bvalue\s+nonuniform\s+List<(scalar|vector)>\s+(\d+)\s*\(',block)
 if v:
  n=int(v.group(2));c=3 if v.group(1)==b'vector' else 1;tail=block[v.end():];end=re.search(rb'\n\s*\)\s*;',tail);assert end
  a=np.fromstring(tail[:end.start()].replace(b'(',b' ').replace(b')',b' ').decode(),sep=' ');assert len(a)==n*c
  return a.reshape(-1,c) if c==3 else a
 v=re.search(rb'\bvalue\s+uniform\s+(\([^;]*\)|[^;]+);',block);assert v,(path,name)
 return np.fromstring(v.group(1).replace(b'(',b' ').replace(b')',b' ').decode(),sep=' ')
