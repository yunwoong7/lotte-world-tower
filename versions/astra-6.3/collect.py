from aws_mcp import files,session
from concurrent.futures import ThreadPoolExecutor
import sys, pathlib, time,json
job,folder=sys.argv[1:3]
root=pathlib.Path('work')/folder
root.mkdir(exist_ok=True)
def download(f):
    p=root/f['name']
    assert p.resolve().is_relative_to(root.resolve())
    if p.exists() and p.stat().st_size==f['bytes']:return
    for i in range(5):
        try:
            files.fetch([f],job,str(root/'.partial'))
            t=root/'.partial'/f['name']
            assert t.stat().st_size==f['bytes']
            p.parent.mkdir(parents=True,exist_ok=True)
            t.replace(p)
            return
        except Exception as e:
            if i==4:raise
            time.sleep(4)
last=-1
with ThreadPoolExecutor(max_workers=8) as pool:
    while True:
        try:
            st=session.call('blender','status',job_id=job)
            print(time.strftime('%T'),json.dumps(st),flush=True)
            end=st['status'] in ['SUCCEEDED','FAILED']
            k=st.get('arrayStatus',{}).get('SUCCEEDED',0)
            if end or k>last and k:
                r=session.call('blender','result',job_id=job,index=None)
                list(pool.map(download,r['files']))
                last=k
            if end:break
        except Exception as e:print(type(e).__name__,str(e)[:120],flush=True)
        time.sleep(52)
