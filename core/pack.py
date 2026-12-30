import os,sys,shutil,tempfile,resource,time,json,subprocess,hashlib,struct
from pathlib import Path
root=Path(__file__).resolve().parent
def cpu():
 r=resource.getrusage(resource.RUSAGE_SELF);c=resource.getrusage(resource.RUSAGE_CHILDREN)
 return r.ru_utime+r.ru_stime+c.ru_utime+c.ru_stime
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def streams(path,count):
 table=[]
 with open(path,'rb') as f:
  for r in range(count):
   crc=f.read(4);parts=[]
   for _ in range(8):
    offset=f.tell();n,=struct.unpack('<I',f.read(4));f.seek(n,1);parts.append((offset,n+4))
   table.append((crc,parts))
  assert f.tell()==path.stat().st_size
 return table
def assemble(dst,model,kind,n,parts):
 with open(dst,'xb') as f:
  f.write(struct.pack('<4sII',f'FJX{kind}'.encode(),n,model.stat().st_size))
  for part in [model,*parts]:
   with open(part,'rb') as g:shutil.copyfileobj(g,f)
def choose(source,target,folder,tags,rec,run,all_trees=False):
 n=source.stat().st_size
 options={'literal':n+1};plans={}
 flex=options['literal'];mr=None
 for t in tags:
  base=folder/t
  models=[base,base.with_suffix('.ms'),base.with_suffix('.asp')]
  payloads=[base.with_suffix('.base'),base.with_suffix('.dyn')]
  count=(n+67108863)//67108864
  raw,learned=[streams(p,count) for p in payloads]
  masks=[];mixed=0
  for (crc,a),(crc2,b) in zip(raw,learned):
   assert crc==crc2
   masks.append(sum((v[1]<u[1])<<j for j,(u,v) in enumerate(zip(a,b))))
   mixed+=5+sum(min(u[1],v[1]) for u,v in zip(a,b))
  amounts=[p.stat().st_size for p in payloads]+[mixed]
  rec[t+'_models']=[p.stat().st_size for p in models];rec[t+'_streams']=amounts
  for i,m in enumerate(models):
   for j,length in enumerate(amounts):
    key=t+str(i)+str(j)
    options[key]=12+m.stat().st_size+length
    plans[key]=(i,j,m,payloads,masks,raw,learned)
    if i<2 and j==0 and t!='j':flex=min(flex,options[key])
  if t=='r':mr=options['r21']
 key=min(options,key=options.get)
 if tags:
  preferred=key[0] if key!='literal' else min(tags,key=lambda tag:options[tag+'21'])
  rec['joint_size']=options[key]
  winner=None
  for t in (tags if all_trees else [preferred]):
   base=folder/t
   models=[base,base.with_suffix('.ms'),base.with_suffix('.asp')]
   kind=min(range(3),key=lambda j:models[j].stat().st_size)
   tree=models[kind]
   stem='extension_'+t if all_trees else 'extension'
   run(stem,['run',source,base,folder/stem])
   parts=[folder/f'{stem}.{r}' for r in range(count)]
   ext=t+str(kind)+'X'
   options[ext]=12+tree.stat().st_size+sum(part.stat().st_size for part in parts)
   if options[ext]<options[key]:
    key=ext
    winner=tree,kind,parts
  if winner:
   tree,kind,parts=winner
   assemble(target,tree,kind,n,parts)
   rec.update(options=options,flex=flex,mr=mr,choice=key,size=options[key],tree=tree.stat().st_size,magic=f'FJX{kind}')
   assert target.stat().st_size==options[key]
   return
 rec.update(options=options,flex=flex,mr=mr,choice=key,size=options[key])
 with open(target,'xb') as o:
  if key=='literal':
   o.write(bytes(1))
   with open(source,'rb') as f:shutil.copyfileobj(f,o)
  else:
   i,j,m,payloads,masks,raw,learned=plans[key]
   magic={(0,0):'PT02',(1,0):'MS05',(2,1):'MR03'}.get((i,j),f'FJ{i}{j}')
   rec.update(magic=magic,tree=m.stat().st_size,flags=masks if j==2 else [])
   o.write(struct.pack('<4sII',magic.encode(),n,m.stat().st_size))
   with open(m,'rb') as f:shutil.copyfileobj(f,o)
   if j<2:
    with open(payloads[j],'rb') as f:shutil.copyfileobj(f,o)
   else:
    with open(payloads[0],'rb') as a,open(payloads[1],'rb') as b:
     for r,mask in enumerate(masks):
      o.write(bytes([mask])+raw[r][0])
      for k in range(8):
       mode=mask>>k&1
       pos,length=(raw,learned)[mode][r][1][k]
       f=(a,b)[mode];f.seek(pos);o.write(f.read(length))
 assert target.stat().st_size==rec['size']
def pack(source,target,all_trees=False):
 source,target=Path(source).resolve(),Path(target).resolve()
 if target.exists():raise FileExistsError(target)
 for key in ('SAVE_REGIONS','CHECKPOINT'):os.environ.pop(key,None)
 n=source.stat().st_size
 start=cpu();wall=time.monotonic();rec={'input':n};tags=[]
 with tempfile.TemporaryDirectory() as folder:
  folder=Path(folder)
  def run(tag,cmd,inp=None):
   t=cpu()
   with open(inp or os.devnull,'rb') as a:
    subprocess.run([str(root/cmd[0])]+list(map(str,cmd[1:])),stdin=a,check=True)
   rec[tag+'_cpu']=round(cpu()-t,6)
  if 0<n<=1073741824:
   num=den=1
   for k in ('r','f','j'):
    p=folder/k
    if k=='j':
     run('splice',['mix',folder/'r',folder/'f',p])
     if any(digest(p)==digest(folder/t) for t in tags):break
    else:
     try:run(k+'_fit',['fit',source,num,den,p],root/'costs')
     except subprocess.CalledProcessError as exc:
      if exc.returncode!=75:raise
      rec['fit_skipped']='history queue exceeds 125000000 entries'
      break
    run(k+'_tree',['tree',p])
    run(k+'_payload',['payload',source,p])
    tags.append(k)
    den=p.stat().st_size;num=p.with_suffix('.ms').stat().st_size
    if k=='r' and num>=den:break
  choose(source,target,folder,tags,rec,run,all_trees)
 rec['encode_cpu_s']=round(cpu()-start,6);rec['encode_wall_s']=round(time.monotonic()-wall,6)
 rec['encode_peak_process_KiB']=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
 return rec
if __name__=='__main__':
 os.environ.setdefault('OMP_NUM_THREADS','4');os.environ.setdefault('OMP_STACKSIZE','32M')
 print(json.dumps(pack(*sys.argv[1:])))
