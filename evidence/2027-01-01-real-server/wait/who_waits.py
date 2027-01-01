"""who_waits.py TRACE : when the threads of each killed monitor ended, in ms after its signal"""
import re,sys,json,statistics as st
sig={}; out=[]; cur=None
for l in open(sys.argv[1]):
    m=re.search(r'\s(\d+\.\d+): (\w+): (.*)',l)
    if not m: continue
    t,ev,a=float(m[1])*1e3,m[2],m[3]
    if ev=='signal_generate' and 'comm=virtax-vmm ' in a and 'res=0' in a:
        cur=dict(t=t,pid=re.search(r' pid=(\d+)',a)[1],cpu=[],vhost=[],rest=[],dead=None); out.append(cur)
    elif ev=='sched_process_exit' and cur and cur['dead'] is None:
        c=re.search(r'comm=(\S+)',a)[1]; pid=re.search(r' pid=(\d+)',a)[1]; d=t-cur['t']
        if c.startswith('vhost-'): cur['vhost'].append(d)
        elif c.startswith('virtax-cpu'): cur['cpu'].append(d)
        if 'group_dead=true' in a and cur['vhost'] and (c.startswith('vhost-') or pid==cur['pid']): cur['dead']=d; cur['by']=c.split('-')[0]
k=[x for x in out if x['dead'] is not None and x['cpu']]
f=lambda v:(round(st.median(v),2),round(max(v),2))
print(len(out),'signals,',len(k),'whole deaths; median, longest ms: last cpu thread',f([max(x['cpu']) for x in k]),'last vhost',f([max(x['vhost']) for x in k]),'process dead',f([x['dead'] for x in k]),{b:sum(x['by']==b for x in k) for b in {x['by'] for x in k}})
