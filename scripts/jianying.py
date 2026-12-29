"""Verify full sources, show trim handles, and install only on explicit invocation."""
from pathlib import Path
import sys,shlex,datetime,shutil
from draft_writer import read,verify,probe,write,digest
from copy_draft import duplicate
from audit_draft import audit

def original_path(folder):
    recorded=Path(read(folder/'draft_info.json')['path'])
    return recorded if recorded.is_absolute() and recorded.is_dir() and recorded.samefile(folder) else folder

def handles(folder):
    folder=original_path(Path(folder).resolve())
    verify(folder)
    plan=read(folder/'plan.lock.json')
    draft=read(folder/'draft_info.json')
    audit(plan,draft)
    main=next(t for t in draft['tracks'] if t['name']=='main_track')['segments']
    videos={v['id']:v for v in draft['materials']['videos']}
    cache={};rows=[]
    for i,(s,c) in enumerate(zip(main,plan['clips']),1):
        m=videos[s['material_id']]
        src=Path(m['path'])
        if not src.is_file():raise ValueError('请在原交付位置运行，草稿素材路径已变化')
        if src not in cache:
            if digest(src)!=c['sha256']:raise ValueError('主轨没有使用原始文件')
            cache[src]=probe(src)['duration']
        r=s['source_timerange']
        a=r['start']/1e6;b=a+r['duration']/1e6
        if abs(m['duration']/1e6-cache[src])>.001 or a<0 or b>cache[src]+.001:raise ValueError('主轨时间范围有误')
        rows.append(dict(clip=i,source=m['name'],in_s=round(a,4),out_s=round(b,4),before_s=round(a,4),after_s=round(max(0,cache[src]-b),4)))
    return rows

def guide(folder,out):
    rows=handles(folder)
    out.mkdir(parents=True,exist_ok=True)
    write(out/'handles.json',rows)
    guide=out/'剪映导入说明.md'
    with guide.open('x',encoding='utf8') as f:
        f.write('''# 导入剪映专业版（Mac）

1. 在剪映设置中确认本地草稿位置。退出剪映，保留整个交付文件夹。
2. 双击同目录的 Import-Jianying.command。检查终端显示的草稿根目录，自定义位置可粘贴完整路径。只在确认路径正确后按回车。程序会新建独立副本，保留原草稿和原片。
3. 重新启动剪映，到本地草稿列表找「阿汪剪辑-日期时间」。如果没有显示，核实当前账户、草稿目录和剪映版本，保留终端输出。不要用导入成片代替打开草稿。
4. 在主轨选中片段，将鼠标移到左边缘向左拖可还原前文，右边缘向右拖可还原后文。相邻片段挡住时先在副本里关闭主轨磁吸、挪出空位。首段左侧没有空间时先右移。调整后检查独立字幕、画面和音效的同步。
5. 表中单位为原片秒数，表示到原始文件首尾的理论余量，包含重录及相邻片段。变速后时间线可展开的长度还需除以倍速。已经在源文件外的内容无法恢复。结构验证不代表当前剪映版本已实机打开。

|段|入点|出点|前余量|后余量|
|---|---|---|---|---|
''')
        for r in rows:f.write('|{clip}|{in_s}|{out_s}|{before_s}|{after_s}|\n'.format(**r))
    runner=out/'Import-Jianying.command'
    with runner.open('x') as f:
        f.write('#!/bin/zsh\nset -eu\nexport PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"\n')
        f.write('echo "请先退出剪映，核对本地草稿目录。按 Ctrl+C 取消。"\n')
        f.write('root="$HOME/Movies/JianyingPro/User Data/Projects/com.lveditor.draft"\necho "默认目录 $root"\nread "custom?直接回车使用默认目录，或输入已有草稿目录绝对路径："\n')
        f.write(shlex.join([sys.executable,str(Path(__file__).resolve()),'install',str(folder.resolve())])+' "${custom:-$root}"\n')
    runner.chmod(0o755)
    print('剪映导入说明',guide,'双击导入',runner,'主轨原片余量',len(rows),'段')
if __name__=='__main__':
    op,src,out=sys.argv[1:]
    folder=Path(src).resolve(strict=True);dst=Path(out).expanduser().resolve()
    folder=original_path(folder)
    if op=='guide':guide(folder,dst)
    elif op=='install':
        if not dst.is_dir() or dst==folder or folder in dst.parents:raise ValueError('请核对剪映草稿根目录')
        handles(folder)
        target=dst/('阿汪剪辑-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
        duplicate(folder,target)
        handles(target)
        print('已写入新副本，重启剪映后在本地草稿中打开',target)
    else:raise ValueError(op)
