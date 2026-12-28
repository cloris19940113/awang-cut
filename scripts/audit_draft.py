"""Compare an awang-cut draft with its locked plan without opening media."""

import argparse
import json
import math
from pathlib import Path
import sys


def load(folder, name):
    try:
        with (folder / name).open(encoding="utf-8") as stream:
            return json.load(stream)
    except (OSError, ValueError, RecursionError) as exc:
        raise ValueError(f"{name}: {exc}") from None


def entries(obj, key, *, optional=False):
    value = obj.get(key, []) if optional else obj[key]
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"{key} 应为对象数组")
    return value


def number(value, label):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{label} 应为非负有限数字")
    return value


def check_range(segment, key, expected_start, expected_end, tolerance, label):
    timerange = segment[key]
    start = number(timerange["start"], f"{label} {key}.start")
    duration = number(timerange["duration"], f"{label} {key}.duration")
    if duration <= 0:
        raise ValueError(f"{label} {key}.duration 必须大于 0")
    for field, actual, expected in (
        ("start", start, expected_start),
        ("end", start + duration, expected_end),
        ("duration", duration, expected_end - expected_start),
    ):
        if abs(actual - expected) > tolerance:
            raise ValueError(
                f"{label} {key}.{field} 超过一帧容差，"
                f"预期 {expected} µs，实际 {actual} µs"
            )


def audit(plan, draft):
    fps = number(plan["fps"], "plan.lock.json fps")
    if fps == 0 or number(draft["fps"], "draft_info.json fps") != fps:
        raise ValueError("草稿与锁定计划的帧率无效或不一致")
    tolerance = math.ceil(1_000_000 / fps)

    def us(frame):
        return round(frame * 1_000_000 / fps)

    clips = entries(plan, "clips")
    if not clips:
        raise ValueError("锁定计划的主轨没有片段")
    expected = {"main_track": ("video", clips)}
    for key, kind in (("audio", "audio"), ("overlays", "video")):
        for index, item in enumerate(entries(plan, key)):
            expected[f"{key}_{index}"] = (kind, [item])
    presenter = entries(plan, "presenter", optional=True)
    if presenter:
        expected["presenter"] = ("video", presenter)
    captions = entries(plan, "captions")
    if captions:
        expected["captions"] = ("text", captions)

    tracks = {}
    for track in entries(draft, "tracks"):
        name = track["name"]
        if not isinstance(name, str) or name in tracks:
            raise ValueError(f"轨道名称无效或重复：{name!r}")
        tracks[name] = track
    missing = sorted(expected.keys() - tracks.keys())
    extra = sorted(tracks.keys() - expected.keys())
    if missing or extra:
        raise ValueError(f"轨道数量或名称不符，缺少 {missing}，多出 {extra}")

    texts = {}
    if captions:
        for material in entries(draft["materials"], "texts"):
            material_id = material["id"]
            if not isinstance(material_id, str) or material_id in texts:
                raise ValueError("字幕素材 ID 无效或重复")
            texts[material_id] = material["content"]

    media = {}
    for group, media_kind in [('videos','video'),('audios','audio')]:
        for m in entries(draft["materials"], group, optional=True):
            if not m["id"] or m["id"] in media or m["id"] in texts:
                raise ValueError("素材 ID 冲突")
            media[m["id"]] = (media_kind, Path(m["path"]).name)
    total = number(draft["duration"], "duration")
    cursor = 0
    for name, (kind, items) in expected.items():
        track = tracks[name]
        if track["type"] != kind:
            raise ValueError(f"{name} 轨道类型应为 {kind}")
        segments = entries(track, "segments")
        if len(segments) != len(items):
            raise ValueError(f"{name} 片段数不符，预期 {len(items)}，实际 {len(segments)}")
        previous = 0
        for index, (item, segment) in enumerate(zip(items, segments), 1):
            label = f"{name} 第 {index} 段"
            if kind == "text":
                material_id = segment["material_id"]
                if material_id not in texts:
                    raise ValueError(f"{label} 缺少字幕素材")
                content = json.loads(texts[material_id])
                if not isinstance(item["text"], str) or content["text"] != item["text"]:
                    raise ValueError(f"{label} 字幕原文不符")
                start = round(number(item["start"], f"{label} start") * fps)
                end = round(number(item["end"], f"{label} end") * fps)
            else:
                filename = item["sha256"] + Path(item["source"]).suffix.lower()
                if media.get(segment["material_id"]) != (kind, filename):
                    raise ValueError(f"{label} 素材绑定不符")
                if number(segment["speed"], "speed") != item["speed"]:
                    raise ValueError(f"{label} 速度不符")
                source_start = number(item["in"], f"{label} in")
                source_end = number(item["out"], f"{label} out")
                speed = number(item["speed"], f"{label} speed")
                if source_end <= source_start or speed == 0:
                    raise ValueError(f"{label} 源时间范围或速度无效")
                source_us = round(source_start * 1_000_000)
                source_duration = round((source_end - source_start) * 1_000_000)
                check_range(segment, "source_timerange", source_us,
                            source_us + source_duration, tolerance, label)
                start = cursor if name == "main_track" else round(
                    number(item["start"], f"{label} start") * fps
                )
                end = start + round((source_end - source_start) / speed * fps)
                if name == "main_track":
                    cursor = end
            if end <= start:
                raise ValueError(f"{label} 计划时长短于一帧")
            check_range(segment, "target_timerange", us(start), us(end), tolerance, label)
            timer = segment["target_timerange"]
            if timer["start"] < previous or (name == "main_track" and timer["start"] != previous):
                raise ValueError(f"{label} 同轨重叠或主轨断开")
            previous = timer["start"] + timer["duration"]
            if previous > total:
                raise ValueError(f"{label} 超出总时长")
        if name == "main_track" and (total != us(cursor) or previous != total):
            raise ValueError("草稿总时长不符")
    return len(clips), len(expected) - 1 - bool(captions), len(captions)


def main():
    parser = argparse.ArgumentParser(description="只读审计草稿的两个 JSON 文件")
    parser.add_argument("draft_dir", type=Path, metavar="草稿目录")
    args = parser.parse_args()
    try:
        plan = load(args.draft_dir, "plan.lock.json")
        draft = load(args.draft_dir, "draft_info.json")
        clips, secondary, captions = audit(plan, draft)
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError) as exc:
        print(f"审计失败：{exc}", file=sys.stderr)
        return 1
    print(f"审计通过：1 条主轨（{clips} 段），{secondary} 条副轨，{captions} 条字幕")
    return 0


if __name__ == "__main__":
    sys.exit(main())
