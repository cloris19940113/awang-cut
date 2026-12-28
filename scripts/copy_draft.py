"""Create a separate editable test copy without touching the editor's index."""
import json
import shutil
import sys
import time
import uuid
from pathlib import Path
from draft_writer import read, write, verify

def duplicate(src, dst):
    src=Path(src).resolve(strict=True)
    dst=Path(dst).absolute()
    if dst.is_symlink() or dst.exists() or dst.resolve().is_relative_to(src):
        raise ValueError('需要独立且不存在的新目录')
    dst=dst.resolve()
    if any(p.is_symlink() for p in src.rglob('*')):
        raise ValueError('不接受链接素材')
    before=verify(src)
    doc=read(src/'draft_info.json')
    meta=read(src/'draft_meta_info.json')
    manifest=read(src/'media-manifest.json')
    uid=uuid.uuid4().hex.upper()
    def relocate(value):
        p=Path(value).resolve().relative_to(src)
        if p.as_posix() not in manifest['assets']:
            raise ValueError('未登记的素材')
        return str(dst/p)
    for group in doc['materials'].values():
        for item in group:
            if item.get('path'):item['path']=relocate(item['path'])
    for item in doc['materials']['texts']:
        content=json.loads(item['content'])
        for style in content['styles']:
            font=style.get('font',{})
            if font.get('path'):font['path']=relocate(font['path'])
        item['content']=json.dumps(content,ensure_ascii=False)
    doc.update(id=uid,name=dst.name,path=str(dst))
    now=time.time_ns()//1000
    meta.update(draft_id=uid,draft_name=dst.name,draft_fold_path=str(dst),
                draft_root_path=str(dst.parent),tm_draft_create=now,tm_draft_modified=now)
    dst.mkdir()
    for name in [*manifest['assets'],'media-manifest.json','base_edit_receipt.json','plan.lock.json']:
        target=dst/name
        target.parent.mkdir(exist_ok=True,parents=True)
        with (src/name).open('rb') as inp,target.open('xb') as out:
            shutil.copyfileobj(inp,out)
    write(dst/'draft_info.json',doc)
    after=verify(dst)
    if before['main_track_fingerprint']!=after['main_track_fingerprint']:
        raise ValueError('副本主轨不一致')
    write(dst/'verification.json',after)
    write(dst/'draft_meta_info.json',meta)
    return after

if __name__=='__main__':
    print(duplicate(*sys.argv[1:])['draft'])
