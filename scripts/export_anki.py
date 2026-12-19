"""将 UTF-8 问答数组导出到文件，或按要求添加到本机 Anki。"""
import argparse
import hashlib
import html
import json
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request, HTTPRedirectHandler


def field(s):
    return '<br>'.join(html.escape(s.strip().replace('\t', ' ')).splitlines())


def package(deck, rows):
    try:
        import genanki
    except ImportError as exc:
        raise SystemExit('APKG 需要 genanki，请切换到带有该依赖的环境或导出 TSV。') from exc
    model = genanki.Model(1826014269, 'Exam Recall v1', fields=[{'name': 'Front'}, {'name': 'Back'}],
        templates=[{'name': 'Recall', 'qfmt': '{{Front}}', 'afmt': '{{FrontSide}}<hr id="answer">{{Back}}'}],
        css='.card {font: 22px/1.6 sans-serif; text-align: left; padding: 1em;}')
    did = int(hashlib.sha256(deck.encode()).hexdigest()[:8], 16) % 1000000000 + 1000000000
    group = genanki.Deck(did, deck)
    for front, back in rows:
        group.add_note(genanki.Note(model=model, fields=[front, back], guid=genanki.guid_for('exam-v1', deck, front)))
    return genanki.Package(group)


class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError('已拒绝 AnkiConnect 重定向')


def call(action, **params):
    data = json.dumps(dict(action=action, version=6, params=params)).encode()
    req = Request('http://127.0.0.1:8765', data, {'Content-Type': 'application/json'})
    with build_opener(ProxyHandler({}), LocalOnly()).open(req, timeout=15) as response:
        reply = json.load(response)
    if reply['error']:
        raise ValueError(reply['error'])
    return reply['result']


def connect(deck, rows):
    if deck not in call('deckNames'):
        raise ValueError('请指定已存在的牌组全名。')
    names = call('modelNames')
    model = next((m for m in ('Basic', '问答题', '基本', '基础') if m in names and len(call('modelFieldNames', modelName=m)) == 2), None)
    if not model:
        raise ValueError('没有支持的双字段基础笔记类型，可改为导出文件。')
    fields = call('modelFieldNames', modelName=model)
    notes = [dict(deckName=deck, modelName=model, fields=dict(zip(fields, row)), options={'allowDuplicate': False}) for row in rows]
    try:
        ids = call('addNotes', notes=notes)
        if not isinstance(ids, list) or len(ids) != len(rows):
            raise ValueError('返回的笔记数量异常')
    except Exception as exc:
        raise SystemExit(f'写入状态不明，请先检查 Anki 再决定是否重试。 {exc}')
    failed = [i for i, uid in enumerate(ids, 1) if not uid]
    print(f'已添加 {len(rows)-len(failed)}/{len(rows)}，跳过或失败的行号为 {failed}')
    if failed:
        raise SystemExit(2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('cards', type=Path)
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument('--out', type=Path)
    dest.add_argument('--connect', metavar='EXISTING_DECK')
    parser.add_argument('--deck')
    args = parser.parse_args()
    pairs = json.loads(args.cards.read_text(encoding='utf-8-sig'))
    if not isinstance(pairs, list) or not pairs:
        parser.error('需要非空的问答数组')
    rows = []
    seen = set()
    for i, pair in enumerate(pairs, 1):
        if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(s, str) and s.strip() for s in pair):
            parser.error(f'第 {i} 行的问答格式有误或内容为空')
        front, back = map(field, pair)
        if front in seen:
            parser.error(f'第 {i} 行的题面重复')
        seen.add(front)
        rows.append([front, back])
    if args.connect is not None:
        return connect(args.connect, rows)
    path = args.out
    if path.suffix.lower() == '.tsv':
        text = '#separator:Tab\n#html:true\n' + ''.join(f'{a}\t{b}\n' for a, b in rows)
        with path.open('x', encoding='utf-8') as fh:
            fh.write(text)
    elif path.suffix.lower() == '.apkg':
        pkg = package(args.deck or path.stem, rows)
        with path.open('xb') as fh:
            pkg.write_to_file(fh)
    else:
        parser.error('请使用 .tsv 或 .apkg')
    print(f'已导出 {len(rows)} 张卡片到 {path}')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError) as exc:
        raise SystemExit(str(exc))
