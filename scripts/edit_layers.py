"""Delete one whole packaging layer and save a new project JSON."""

import argparse
import json
import re
from pathlib import Path


LAYER_NAMES = {
    "title": ("title", "标题", "开头标题", "片头标题"),
    "steps": ("steps", "步骤", "步骤卡", "步骤卡片"),
}


def requested_layer(instruction):
    # Accept only a complete deletion command, never a matching substring.
    names = "|".join(name for aliases in LAYER_NAMES.values() for name in aliases)
    match = re.fullmatch(
        rf"(?:请\s*)?(?:去掉|删除|移除|delete\b|remove\b)\s*"
        rf"(?P<layer>{names})(?:\s*(?:图层|整层|layer\b))?"
        r"(?:\s*[,，]\s*其他不动)?\s*[。.!！]?",
        instruction.strip(),
        flags=re.IGNORECASE,
    )
    if match is None:
        raise ValueError("请明确指定删除 title 或 steps 整层")
    name = match["layer"].lower()
    return next(key for key, aliases in LAYER_NAMES.items() if name in aliases)


def anchored_path(value, original_dir):
    if isinstance(value, str) and value and not Path(value).is_absolute():
        # Keep '..' intact so symlink traversal follows the original asset path.
        return str(original_dir / value)
    return value


def edit_project(original, instruction, output):
    explicit = re.fullmatch(r"删除图层 #([A-Za-z][A-Za-z0-9_-]{0,63})",instruction.strip())
    layer = explicit[1] if explicit else requested_layer(instruction)
    original = original.resolve(strict=True)
    output_dir = output.parent.resolve(strict=True)
    output = output_dir / output.name
    data = json.loads(original.read_text(encoding="utf-8"))
    layers = data.get("layers") if isinstance(data, dict) else None
    if not isinstance(layers, dict) or layer not in layers:
        raise ValueError(f"项目中没有 {layer} 图层")
    locked = data.get('locked', [])
    if not isinstance(locked,list) or any(k not in layers for k in locked):
        raise ValueError('锁定清单无效')
    if layer in locked:
        raise ValueError('图层已锁定')
    if 'pacing' in data:
        if data['pacing']['subs']==layer:raise ValueError('请先更新节奏审阅所需的字幕')
        data['pacing']['beats']=[b for b in data['pacing']['beats'] if b['layer']!=layer]
    if 'visual_checks' in data:
        remaining=[]
        for v in data['visual_checks']:
            if v.get('layer')!=layer:
                remaining.append(v)
                continue
            if 'absence_max' not in v:continue
            limit=v['absence_max']
            positive=[(t,lo) for t,lo,_ in v['samples'] if lo>0]
            if not positive or type(limit)!=int or not 0<=limit<min(lo for _,lo in positive):
                raise ValueError('删除验收阈值须低于可见阈值')
            remaining.append(dict(id='absent-'+v['id'],absent_layer=layer,
                box=v['box'],rgb=v['rgb'],tolerance=v['tolerance'],
                samples=[[t,0,limit] for t,_ in positive]))
        if remaining:data['visual_checks']=remaining
        else:del data['visual_checks']
    del layers[layer]
    data.get('starts',{}).pop(layer,None)
    if layer in data.get('fullscreen',[]):data['fullscreen'].remove(layer)
    if layer in data.get('split',[]):data['split'].remove(layer)

    if output_dir != original.parent:
        for field in ("source", "font"):
            if field in data:
                data[field] = anchored_path(data[field], original.parent)
        for key, value in layers.items():
            layers[key] = anchored_path(value, original.parent)

    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    with output.open("x", encoding="utf-8") as stream:
        stream.write(payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("instruction")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        edit_project(args.original, args.instruction, args.output)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
