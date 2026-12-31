from package import *
def name(p):return 'd%02db%dr%d'%tuple(p)
def trial(p):
    n=name(p)
    encode((n,p))
    r=pack(n)
    if p==(8,5,0):require(P('out.run').read_bytes()==(ROOT/'control.run').read_bytes())
    return r
def search():
    start=clock()
    deadline=time.time()+int(os.environ.get('BUDGET','1500'))
    rows={};history=[]
    def descend(parent,depth):
        if depth==4 or time.time()>deadline-165:return
        d,b,r=parent
        choices=([(v,b,r) for v in [6,8,12,16,24]] if depth==0 else
                 [(d,v,r) for v in [2,3,4,5,6] if v<=d] if depth==1 else
                 [(d,b,v) for v in range(7)] if depth==2 else
                 [(v,b,r) for v in [b,7,9,10,14,20] if b<=v])
        todo=sorted(set(choices)-rows.keys())
        if todo:
            for res in batch(trial,todo,5):rows[tuple(res['plan'])]=res
        best=min(rows,key=lambda p:(rows[p]['total'],p))
        history.append(dict(parent=parent,depth=depth,children=todo,winner=best))
        j=dict(rows=list(rows.values()),history=history,best=rows[best],time=elapsed(start))
        (ROOT/'temp.json').write_text(json.dumps(j,indent=2))
        (ROOT/'temp.json').replace(ROOT/'search.json')
        print('best',best,rows[best]['total'],elapsed(start),flush=True)
        descend(best,depth+1)
    descend((8,5,0),0)
if __name__=='__main__':search()
