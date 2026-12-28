"""Create a deterministic source archive from reviewed files."""
import hashlib,re,sys,zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FILES='''README.md SKILL.md .gitignore LICENSE THIRD_PARTY_NOTICES.md
check.cmd check.command example.json'''.split()
FILES+=['scripts/'+s+'.py' for s in '''audit_draft copy_draft correct_terms cut doctor
draft_writer edit_layers export finish layers layout match_screen motion package_local pacing panel_mask review_audio
retakes review_cuts rough run_project screen story term_scan transcribe visual'''.split()]
FILES+=['tests/'+s+'.py' for s in '''audit_regression check_copy check_draft check_layers
check_local_change check_reuse check_visual_faults portable test_edit_layers test_flow
test_layout test_locked test_match test_pacing test_panel test_retakes test_review test_rough test_scan test_screen test_story test_terms test_package'''.split()]

def validate(root,name):
    if name not in FILES:raise ValueError('unlisted file')
    p=root/name
    if p.is_symlink() or p.parent.is_symlink() or not p.resolve().is_relative_to(root.resolve()):
        raise ValueError('linked file '+name)
    data=p.read_bytes()
    text=data.decode('utf8')
    pattern=r'(?i)(?:/(?:Users|home)/[^/\s]+/|[a-z]:[\\/]Users[\\/]|sk-[a-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)'
    if '\x00' in text or re.search(pattern,text):raise ValueError('private path, key or binary '+name)
    return data

def pack(root,target):
    entries={name:validate(root,name) for name in sorted(FILES)}
    with zipfile.ZipFile(target,'x') as z:
        for name,data in entries.items():
            info=zipfile.ZipInfo('awang-cut/'+name)
            info.create_system=3
            info.external_attr=(0o100755 if name=='check.command' else 0o100644)<<16
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED)
    return hashlib.sha256(target.read_bytes()).hexdigest()

if __name__=='__main__':
    print(len(FILES),pack(ROOT,Path(sys.argv[1])))
