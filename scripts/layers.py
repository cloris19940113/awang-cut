"""Render an SRT and individually removable ASS overlays on an existing cut."""
import json,subprocess,tempfile,sys,shutil
from pathlib import Path
p=Path(sys.argv[1]).resolve()
data=json.loads(p.read_text(encoding='utf8'))
target=Path(sys.argv[2]).resolve()
w,h=data.get('layout',{}).get('canvas',[0,0])
style='Fontsize=16,MarginL=114,MarginR=8,MarginV=36' if w>h else 'Fontsize=10,MarginV=54'
with tempfile.TemporaryDirectory() as tmp:
    filters=[]
    movies=[]
    captions=[]
    if data.get("font"):
        Path(tmp,"fonts").mkdir()
        shutil.copy(p.parent/data["font"],Path(tmp,"fonts"))
    for i,(key,file) in enumerate(data['layers'].items()):
        ext=Path(file).suffix.lower()
        if ext=='.mov':
            movies.append((str((p.parent/file).resolve()),float(data.get('starts',{}).get(key,0))))
            continue
        if ext not in ('.ass','.srt'): raise ValueError(key)
        name=str(i)+ext
        shutil.copyfile(p.parent/file,Path(tmp)/name)
        (captions if ext=='.srt' else filters).append('subtitles='+name+(':fontsdir=fonts' if data.get('font') else '')+(":force_style='Fontname=Source Han Sans SC Heavy,"+style+",Outline=0.6,Bold=1'" if ext=='.srt' else ''))
    args=['ffmpeg','-n','-loglevel','error','-i',str(p.parent/data['source'])]
    chain=['[0:v]'+(','.join(filters) or 'null')+'[v0]']
    for i,(file,start) in enumerate(movies,1):
        args+=['-threads','2','-i',file]
        chain.extend([f'[{i}:v]setpts=PTS-STARTPTS+round({start}/TB)[m{i}]',
                      f'[v{i-1}][m{i}]overlay=eof_action=pass:repeatlast=0[v{i}]'])
    chain.append(f'[v{len(movies)}]'+(','.join(captions) or 'null')+'[final]')
    subprocess.run(args+['-t',str(data['duration']),'-filter_complex',';'.join(chain),
        '-map','[final]','-map','0:a?','-c:v','libx264','-preset','veryfast',
        '-crf','17','-c:a','copy',str(target)],cwd=tmp,check=True)
