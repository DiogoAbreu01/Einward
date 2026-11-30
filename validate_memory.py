"""Live synthetic memory reuse test. Uses a temporary database and mission folder."""
import tempfile,json
from pathlib import Path
from unittest.mock import patch
import einward as e
from team_memory import Memory
def main():
    with tempfile.TemporaryDirectory() as t:
        p=Path(t);(p/'missions').mkdir();(p/'deliveries').mkdir()
        with patch.object(e,'ROOT',p),patch.object(e,'DATA',p/'missions'),patch.object(e,'ART',p/'deliveries'):
            m=Memory(p/'team-memory.sqlite3');ident=m.add('universal','Project label','The approved project label is ORBIT-LIME.')
            n='qwen3.5:2b-q4_K_M';e.allowed_model(n,e.models(),'eco')
            j=e.make_job('universal','Return the approved project label from the selected memory note, nothing else.',n,'eco',memory_ids=[ident])
            e.execute(j);r={'status':j['status'],'output':j['steps'][-1]['text'] if j['steps'] else '', 'note_sha256':j['memory_notes'][0]['sha256'],'error':j.get('error')}
            r['passed']=r['status']=='completed' and r['output'].strip().strip('"')=='ORBIT-LIME'
            print(json.dumps(r),flush=True)
if __name__=='__main__':main()
