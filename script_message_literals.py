"""Translate script pop-ups, choices and notices with variable-length literals.

The older script stages pad UTF-8 text to the English byte length, which cannot
hold short choices such as "No". This stage resizes a literal and updates every
length that covers it: the literal, its statement, the enclosing Begin block and
SCHR's compiled size. If/ElseIf/Else jumps count statements, not bytes, so they
stay valid. Only exact English texts in the reviewed table are replaced, in both
the compiled code (SCDA) and the script source (SCTX).
"""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import struct

from build_obcjk_overlay import records, write
from build_vanilla_overlay import sha256_file

TABLE = Path(__file__).resolve().parent / 'script_messages_v126.json'
REFERENCE, BEGIN, END, MESSAGE_BOX, MESSAGE = 0x1C, 0x10, 0x11, 0x1000, 0x1059
# Longest texts shipped in the original game. Staying within them avoids relying
# on the size of the engine's undocumented text buffers.
MAX_BODY, MAX_BUTTON = 471, 46
PLACEHOLDER = re.compile(r'%(?:%|[-+0-9. ]*[A-Za-z])')
SOURCE_LINE = re.compile(rb'(?im)^[ \t]*message(?:box)?\b[^\r\n]*')
QUOTED = re.compile(rb'"([^"\r\n]*)"')


def u16(data, offset):
    if offset + 2 > len(data):
        raise ValueError('Truncated compiled script')
    return struct.unpack_from('<H', data, offset)[0]


def decode(raw):
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        return raw.decode('cp1252')


def load(path=TABLE):
    table = json.loads(Path(path).read_text(encoding='utf-8'))
    for name, limit in (('bodies', MAX_BODY), ('buttons', MAX_BUTTON)):
        for english, korean in table[name].items():
            if (not english or not korean or korean != korean.strip()
                    or any(c in korean for c in '"\r\n\0')
                    or PLACEHOLDER.findall(english) != PLACEHOLDER.findall(korean)):
                raise ValueError(f'Invalid script message: {english!r}')
            if len(korean.encode('utf-8')) > limit:
                raise ValueError(f'Script message is too long: {english!r}')
    seen = set()
    for row in table['labels']:
        plugin, kind, fid, field, english, korean = row
        key = plugin, kind, fid, field, english
        if key in seen or not korean or (kind, field) not in {
                ('REFR', 'FULL'), ('FACT', 'MNAM'), ('FACT', 'FNAM')}:
            raise ValueError(f'Invalid label row: {row}')
        seen.add(key)
    return table


def statements(code):
    """Return [(opcode, prefix bytes, payload)], rejecting anything unparsed."""
    result, offset = [], 0
    while offset < len(code):
        prefix = b''
        if u16(code, offset) == REFERENCE:
            prefix, offset = code[offset:offset + 4], offset + 4
        opcode, size = u16(code, offset), u16(code, offset + 2)
        offset += 4
        if offset + size > len(code):
            raise ValueError('Compiled statement crosses the script end')
        result.append((opcode, prefix, code[offset:offset + size]))
        offset += size
    return result


def parse_message(payload, opcode):
    """Return (body, variables, buttons, tail) and require an exact round trip."""
    def text(offset):
        if u16(payload, offset) != 1:
            raise ValueError('Unexpected message argument')
        end = offset + 4 + u16(payload, offset + 2)
        if end > len(payload):
            raise ValueError('Message literal crosses its statement')
        return payload[offset + 4:end], end
    body, offset = text(0)
    start = offset
    count, offset = u16(payload, offset), offset + 2
    for _ in range(count):
        if payload[offset:offset + 1] == b'r':
            offset += 3
        if payload[offset:offset + 1] not in (b's', b'f', b'l', b'G'):
            raise ValueError('Unexpected message variable')
        offset += 3
    variables, buttons = payload[start:offset], []
    if opcode == MESSAGE_BOX:
        count, offset = u16(payload, offset), offset + 2
        for _ in range(count):
            button, offset = text(offset)
            buttons.append(button)
    tail = payload[offset:]
    if len(tail) != (0 if opcode == MESSAGE_BOX else 4):
        raise ValueError('Unexpected message tail')
    result = body, variables, buttons, tail
    if build_message(result, opcode) != payload:
        raise ValueError('Message does not round trip')
    return result


def build_message(parts, opcode):
    body, variables, buttons, tail = parts
    text = lambda raw: struct.pack('<HH', 1, len(raw)) + raw
    choices = (struct.pack('<H', len(buttons)) + b''.join(map(text, buttons))
               if opcode == MESSAGE_BOX else b'')
    return text(body) + variables + choices + tail


def encode(items):
    """Serialize statements and recalculate each Begin block length."""
    chunks, blocks = [], []
    for opcode, prefix, payload in items:
        chunks.append(prefix + struct.pack('<HH', opcode, len(payload)) + payload)
    sizes = [len(chunk) for chunk in chunks]
    start = None
    for index, (opcode, prefix, payload) in enumerate(items):
        if opcode == BEGIN:
            if start is not None:
                raise ValueError('Nested Begin block')
            start = index
        elif opcode == END:
            if start is None:
                raise ValueError('End without Begin')
            blocks.append((start, sum(sizes[start + 1:index + 1])))
            start = None
    if start is not None:
        raise ValueError('Begin without End')
    for index, length in blocks:
        opcode, prefix, payload = items[index]
        payload = payload[:2] + struct.pack('<I', length) + payload[6:]
        chunks[index] = prefix + struct.pack('<HH', opcode, len(payload)) + payload
    return b''.join(chunks)


def translate_code(code, table):
    """Return (new code, {English bytes: Korean bytes}, message statement count)."""
    items = statements(code)
    if encode(items) != code:
        raise ValueError('Compiled script does not round trip')
    changed, count = {}, 0

    def swap(raw, texts):
        korean = texts.get(decode(raw))
        if korean is None:
            return raw
        changed[raw] = korean.encode('utf-8')
        return changed[raw]

    for index, (opcode, prefix, payload) in enumerate(items):
        if opcode not in (MESSAGE_BOX, MESSAGE):
            continue
        body, variables, buttons, tail = parse_message(payload, opcode)
        new = (swap(body, table['bodies']), variables,
               [swap(button, table['buttons']) for button in buttons], tail)
        if new[0] != body or new[2] != buttons:
            items[index] = opcode, prefix, build_message(new, opcode)
            count += 1
    return encode(items), changed, count


def translate_source(source, changed):
    """Replace the same literals on Message/MessageBox lines of the script text."""
    def line(match):
        return QUOTED.sub(
            lambda q: b'"' + changed.get(q[1], q[1]) + b'"', match[0])
    return SOURCE_LINE.sub(line, source)


def verify_code(before, after, table):
    """Independently prove that only reviewed literals and lengths differ."""
    old, new = statements(before), statements(after)
    if [x[:2] for x in old] != [x[:2] for x in new]:
        raise ValueError('Compiled statement sequence changed')
    for (opcode, _, left), (_, _, right) in zip(old, new):
        if opcode in (MESSAGE_BOX, MESSAGE):
            a, b = parse_message(left, opcode), parse_message(right, opcode)
            if a[1] != b[1] or a[3] != b[3] or len(a[2]) != len(b[2]):
                raise ValueError('Message arguments changed')
            for texts, pairs in ((table['bodies'], [(a[0], b[0])]), (table['buttons'], zip(a[2], b[2]))):
                for english, korean in pairs:
                    if english != korean and texts.get(decode(english), '').encode('utf-8') != korean:
                        raise ValueError('Unreviewed message text')
        elif opcode == BEGIN:
            if left[:2] + left[6:] != right[:2] + right[6:]:
                raise ValueError('Begin block changed')
        elif left != right:
            raise ValueError('Non-message statement changed')
    if encode(new) != after:
        raise ValueError('Compiled block length mismatch')


def plan(path, table, plugin):
    changes, report = defaultdict(dict), Counter()
    labels = {(kind.encode(), int(fid, 16), field.encode(), english.encode()): korean
              for name, kind, fid, field, english, korean in table['labels'] if name == plugin}
    for key, _, parts, _ in records(path):
        if key in changes:
            raise ValueError(f'Duplicate record {key}')
        edits, header, literals = {}, None, {}
        for index, (field, value, _) in enumerate(parts):
            if field == b'SCHR':
                header, literals = index, {}
            elif field == b'SCDA' and value:
                size = parts[header][1]
                if struct.unpack_from('<I', size, 8)[0] != len(value):
                    raise ValueError(f'SCHR compiled size mismatch: {key}')
                new, literals, count = translate_code(value, table)
                if new != value:
                    verify_code(value, new, table)
                    edits[index] = field, value, new
                    edits[header] = b'SCHR', size, size[:8] + struct.pack('<I', len(new)) + size[12:]
                    report['messages'] += count
                    report['scripts'] += 1
            elif field == b'SCTX' and literals:
                new = translate_source(value, literals)
                if new == value:
                    raise ValueError(f'Script source has no matching literal: {key}')
                edits[index] = field, value, new
            elif value.endswith(b'\0'):
                korean = labels.get((*key, field, value[:-1]))
                if korean:
                    edits[index] = field, value, korean.encode('utf-8') + b'\0'
                    report['labels'] += 1
        if edits:
            changes[key] = edits
    return changes, report


def verify_file(before, after, changes):
    """Every byte outside the planned subrecords must be identical."""
    from itertools import zip_longest
    for left, right in zip_longest(records(before), records(after)):
        if left is None or right is None:
            raise ValueError('Record count changed')
        key, header, parts, groups = left
        key2, header2, parts2, groups2 = right
        if (key != key2 or groups != groups2 or len(parts) != len(parts2)
                or header[:4] + header[8:] != header2[:4] + header2[8:]):
            raise ValueError(f'Record identity changed: {key}')
        for index, (old, new) in enumerate(zip(parts, parts2)):
            edit = changes.get(key, {}).get(index)
            if (edit[2] if edit else old[1]) != new[1] or old[0] != new[0]:
                raise ValueError(f'Unexpected change: {key} {old[0]!r}')


def apply(path, temporary, table=None, plugin=None):
    """Translate one generated plugin in place and return its report."""
    table = table or load()
    changes, report = plan(path, table, plugin or path.name)
    if changes:
        write(path, temporary, changes)
        verify_file(path, temporary, changes)
        temporary.replace(path)
    return {'scripts': report['scripts'], 'messages': report['messages'],
            'labels': report['labels'], 'output_sha256': sha256_file(path)}
