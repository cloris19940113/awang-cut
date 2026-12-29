"""Opt-in signed engine releases. Never replace the installed bootstrap or user files."""
import sys,os,json,hashlib,tempfile,subprocess,urllib.request,zipfile,io,base64,time
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[1]
HOME=Path.home()/'.awang-cut'/'stable'
REPO='cloris19940113/awang-cut'
URL=f'https://raw.githubusercontent.com/{REPO}/main/stable.json'
KEY='ed6a05bfd575574b05c2b2e4a9243b228a849fcbe9a00593232bd889a9d7373f'

def canonical(doc):return json.dumps(doc,sort_keys=True,separators=(',',':')).encode()
def sha(data):return hashlib.sha256(data).hexdigest()
def save(data):
    HOME.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=HOME,delete=False,mode='wb') as f:
        f.write(canonical(data))
    os.replace(f.name,HOME/'state.json')
def state():
    p=HOME/'state.json'
    return json.loads(p.read_bytes()) if p.exists() else {'mode':'off'}
def fetch(url,limit):
    with urllib.request.urlopen(url,timeout=5) as f:data=f.read(limit+1)
    if len(data)>limit:raise ValueError('更新超过大小限制')
    return data
def verify(doc):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    body=doc['release']
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(KEY)).verify(base64.b64decode(doc['signature']),canonical(body))
    if body['repo']!=REPO or type(body['version'])!=int or body['version']<1:raise ValueError('发布标识错误')
    for name in body['files']:
        path=PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts or '\\' in name or ':' in name or str(path)!=name:raise ValueError('非法路径')
    return body
def checked(folder,doc):
    body=verify(doc)
    for name,expected in body['files'].items():
        p=folder/name
        if not p.resolve().is_relative_to(folder.resolve()) or sha(p.read_bytes())!=expected:raise ValueError('文件不匹配 '+name)
    actual={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}
    if actual!=set(body['files']):raise ValueError('版本目录含未知文件')
    return folder
def activate(s,doc,archive):
    body=verify(doc)
    HOME.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=HOME) as tmp:
        stage=Path(tmp)/'engine';stage.mkdir()
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            prefix=z.namelist()[0].split('/')[0]+'/'
            for name,h in body['files'].items():
                obj=z.getinfo(prefix+name)
                if obj.file_size>2**20:raise ValueError('文件过大')
                data=z.read(obj)
                if sha(data)!=h:raise ValueError(name)
                dst=stage/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
        checked(stage,doc)
        subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','tests'],cwd=stage,check=True,timeout=120,capture_output=True)
        checked(stage,doc)
        target=HOME/sha(canonical(body))
        if target.exists():checked(target,doc)
        else:stage.rename(target)
        save(dict(s,active=doc,previous=s.get('active'),highest=body['version'],checked=time.time()))
        return target
def local(s):
    if not s.get('active'):return ROOT
    doc=s['active']
    return checked(HOME/sha(canonical(doc['release'])),doc)
def select(force=False):
    s=state()
    try:current=local(s)
    except Exception:
        print('当前缓存校验失败，退回内置版本',file=sys.stderr)
        current=ROOT
    if s['mode']!='auto' or (not force and time.time()-s.get('checked',0)<86400):return current
    try:
        doc=json.loads(fetch(URL,256000))
        body=verify(doc)
        baseline=int((ROOT/'VERSION').read_text())
        if body['version']>max(baseline,s.get('highest',0)):
            data=fetch(f'https://codeload.github.com/{REPO}/zip/refs/heads/main',8*1024*1024)
            return activate(s,doc,data)
        save(dict(s,checked=time.time()))
    except Exception as e:print('保留已验证版本，更新失败',type(e).__name__,file=sys.stderr)
    return current
if __name__=='__main__':
    op=sys.argv[1] if len(sys.argv)>1 else 'status'
    s=state()
    if op=='enable':
        import cryptography
        save(dict(s,mode='auto',checked=0))
    elif op=='disable':save(dict(s,mode='off'))
    elif op=='rollback':save(dict(s,active=s.get('previous'),previous=None,mode='off'))
    elif op=='check':print(select(True))
    elif op=='run':
        root=select()
        if root==ROOT:
            doc=json.loads((ROOT/'stable.json').read_bytes())
            files=doc['release']['files']
            def check_run():
                for name,h in files.items():
                    if sha((ROOT/name).read_bytes())!=h:raise ValueError('内置文件已改变 '+name)
        else:
            doc=state()['active']
            def check_run():checked(root,doc)
        check_run()
        code=subprocess.call([sys.executable,'-B',str(root/'scripts/produce.py'),*sys.argv[2:]])
        check_run()
        sys.exit(code)
    elif op!='status':raise ValueError(op)
    s=state()
    print('自动更新',s['mode'],'当前引擎',local(s))
