"""按需索引记忆讲义和 Anki 问答源文件，只返回少量命中片段。"""
import argparse
import csv
import heapq
import html
import json
import sys
import tempfile
from pathlib import Path


def records(path):
    with path.open(encoding='utf-8-sig') as f:
        if path.suffix.lower() == '.json':
            pairs = json.load(f)
            if not isinstance(pairs, list):
                raise ValueError('需要问答数组')
            for i, pair in enumerate(pairs, 1):
                if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(s, str) for s in pair):
                    raise ValueError(f'第 {i} 条不是问答对')
                yield i, pair[0] + ' → ' + pair[1]
        elif path.suffix.lower() == '.tsv':
            for i, row in enumerate(csv.reader(f, delimiter='\t'), 1):
                if len(row) >= 2:
                    yield i, html.unescape(' → '.join(row[:2]).replace('<br>', ' '))
        else:
            for i, line in enumerate(f, 1):
                if line.strip():
                    yield i, line.strip()


def refresh(root):
    index = root / 'index.json'
    previous = {}
    if index.exists():
        data = json.loads(index.read_text(encoding='utf-8'))
        if not isinstance(data, dict) or data.get('format') != 'exam-memory-v1':
            raise ValueError('已有其他 index.json，未覆盖。')
        previous = data['files']
    files = {}
    for folder, suffixes in [('notes', {'.md', '.txt'}), ('cards', {'.json', '.tsv'})]:
        for path in (root / folder).rglob('*'):
            suffix = path.suffix.lower()
            if suffix not in suffixes or not path.is_file() or not path.resolve().is_relative_to(root):
                continue
            if suffix == '.tsv' and path.with_suffix('.json').is_file():
                continue
            name = path.relative_to(root).as_posix()
            stat = path.stat()
            stamp = [stat.st_mtime_ns, stat.st_size]
            if previous.get(name, {}).get('stamp') == stamp:
                files[name] = previous[name]
                continue
            try:
                # 仅保存标题与题面摘要。正文和答案留在源文件里。
                chars, keys = set(), []
                for i, s in records(path):
                    chars.update(s.casefold())
                    if folder == 'cards' or s.startswith('#') or i == 1:
                        keys.append([i, s.split(' → ')[0][:80]])
                files[name] = {'stamp': stamp, 'keys': keys, 'chars': ''.join(sorted(chars))}
            except (OSError, ValueError, csv.Error) as exc:
                print(f'跳过 {name}，{exc}', file=sys.stderr)
    if files != previous:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=root, delete=False) as tmp:
            json.dump({'format': 'exam-memory-v1', 'files': files}, tmp, ensure_ascii=False)
        Path(tmp.name).replace(index)
    return files


def hits(root, files, terms):
    for name, info in files.items():
        topic = Path(name).stem.casefold()
        chars = set(info['chars'])
        if not any(t in topic or chars.issuperset(t) for t in terms):
            continue
        titles = {i for i, key in info['keys'] if any(t in key.casefold() for t in terms)}
        for i, line in records(root / name):
            s = line.casefold()
            matched = [t for t in terms if t in s]
            if not matched and not (any(t in topic for t in terms) and i == 1):
                continue
            start = max(0, min((s.find(t) for t in matched), default=0) - 48)
            score = len(matched) * 2 + (i in titles)
            yield score, name, i, line[start:start + 180]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='学习目录')
    parser.add_argument('terms', nargs='+', help='一个或多个关键词')
    args = parser.parse_args()
    root = args.root.resolve()
    terms = {t.strip().casefold() for t in args.terms if t.strip()}
    if not terms:
        parser.error('需要非空关键词')
    try:
        results = heapq.nlargest(5, hits(root, refresh(root), terms))
        print(json.dumps([{'来源': n, '行或卡序号': i, '片段': s} for _, n, i, s in results], ensure_ascii=False))
    except (ValueError, OSError, csv.Error) as exc:
        raise SystemExit(str(exc))
