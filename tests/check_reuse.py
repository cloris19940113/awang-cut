"""Compare the original, removed and reworded drafts for the WorkBuddy case."""
import json,sys
from pathlib import Path
def load(folder):
    root=Path(folder)
    index=json.loads((root/'render-index.json').read_text())
    plan=json.loads((root/'draft/plan.lock.json').read_text())
    assert len(index['labels'])==len(set(index['labels']))==len(plan['overlays'])
    layers=dict(zip(index['labels'],plan.pop('overlays')))
    for layer in layers.values():layer.pop('source')
    return (plan['clips'],plan['captions'],plan['canvas'],plan['fps']),layers,set(index['reused'])
base,removed,changed=map(load,sys.argv[1:])
assert base[0]==removed[0]==changed[0]
keep=base[1].copy()
prior=keep.pop('design-1')
assert keep==removed[1]
next_design=changed[1].pop('design-1')
assert keep==changed[1]
assert next_design.pop('sha256')!=prior.pop('sha256') and next_design==prior
assert removed[2]==changed[2]==set(keep)-{'title'}
print('PASS 6 cached layers, title, main, captions, timing, changed asset')
