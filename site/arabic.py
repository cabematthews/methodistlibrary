#!/usr/bin/env python3
"""Gives the chapters of Scripture references in Arabic numerals: "Rom. viii. 3, 4" becomes "Rom. 8:3, 4".

    python3 site/arabic.py            # changes the texts
    python3 site/arabic.py --check    # changes nothing; lists what is left, and fails if there is any

The same file is in cabematthews/wbpope and cabematthews/methodistlibrary (site/arabic.py).
When one is changed, copy it to the other.

It changes the references that scripture.py finds, and the ones marked with to="...". It leaves alone:
  - a reference by itself in quotation marks in an editor's note: that is a misprint, quoted as printed;
  - references to other books ("Ovid, Metamorphoses i. 141"), and a "chap. iii." that is not marked;
  - anything inside [...]{.as-printed}.
"""
import re, sys
from pathlib import Path
from scripture import BOOKS, EDITOR, FULL, NUMBERS, ONE, matches, roman

ROOT = Path(__file__).resolve().parent.parent
ATTRS = re.compile(r"\{[^{}\n]*\}")
LOOSE_ROMAN = re.compile(r"\b(?P<ch>[ivxlc]+)\b(?P<sep>[.,]?\s*)(?=(?P<v>\d)?)")
OPEN, SHUT = "“\"", "”\""


def spans(md):
    """The markup of a block: {position of "[": (position of "]", end, attributes)} for bracketed spans."""
    found, stack, i = {}, [], 0
    while i < len(md):
        c = md[i]
        if c == "\\":
            i += 2
            continue
        if c == "[":
            stack.append(i)
        elif c == "]" and stack:
            a = stack.pop()
            m = ATTRS.match(md, i + 1)
            if m:
                found[a] = (i, m.end(), m.group())
            elif md[i + 1:i + 2] == "(" and ")" in md[i:]:
                found[a] = (i, md.index(")", i) + 1, "(link)")
        i += 1
    return found


def pieces(md):
    """The words of a block without the markup, as [(kind, attributes, [position of each letter])].
    The main text comes first; margin notes, margin references and spans with to="..." stand apart."""
    marks = spans(md)
    out = []

    def walk(i, end, kind, attrs):
        here = []
        out.append((kind, attrs, here))
        run(i, end, here)

    def run(i, end, here):
        while i < end:
            c = md[i]
            if c == "\\" and i + 1 < end:
                here.append(i + 1)
                i += 2
            elif c == "[" and md.startswith("[^", i) and re.match(r"\[\^[\w-]+\]:?", md[i:]):
                i += re.match(r"\[\^[\w-]+\]:?", md[i:]).end()
            elif c == "[" and i in marks:
                shut, stop, a = marks[i]
                if ".as-printed" in a:
                    here.append(None)
                elif 'to="' in a:
                    here.append(None)
                    walk(i + 1, shut, "to", a)
                elif re.search(r"\.(ref|side)\b", a):
                    walk(i + 1, shut, "ref" if ".ref" in a else "side", a)
                elif ".pb" not in a:
                    run(i + 1, shut, here)
                i = stop
            elif c == "*":
                i += 1
            else:
                here.append(i)
                i += 1

    walk(0, len(md), "main", "")
    return out


def text_of(md, at):
    return "".join("\x00" if i is None else " " if md[i] in "\n\t" else md[i] for i in at)


def full_stop(text, end):
    """Whether the stop after a chapter that has no verse ("Rom. viii.") closes a sentence,
    or only belonged to the Roman numeral. end: the place after the stop."""
    after = text[end:].lstrip(" \x00")
    if not after:
        return True
    if after[0] in SHUT:
        return not after[1:].lstrip() or after[1:].lstrip()[0].isupper()
    return after[0].isupper() or after[0] in "“\"["


def numeral(edits, text, a, b, verse):
    """Change the Roman numeral at a..b. verse: where the verse begins, if there is one."""
    edits.append((a, b, str(roman(text[a:b]))))
    if verse is not None and re.fullmatch(r"[.,:]*\s*", text[b:verse]):
        edits.append((b, verse, ":"))
    elif verse is not None:      # "viii. ver. 3"
        stop = re.match(r"\.,?|,", text[b:])
        if stop:
            edits.append((b, b + stop.end(), "," if text[b + stop.end():].lstrip()[0] != "(" else ""))
    elif text[b:b + 1] == "." and not full_stop(text, b + 1):
        edits.append((b, b + 1, ""))


def change(text, kind, last=None):
    """The changes to one piece of text, [(start, end, new)], and the book it names last."""
    edits = []
    if kind == "to":
        for m in LOOSE_ROMAN.finditer(text):
            before = text[:m.start()].rstrip(" .")
            if m["ch"] in ("c", "l") or re.search(r"[A-Za-z]$", before) and not re.search(r"(?i)\b(c|ch|chap|chaps|chapter|chapters|and|to|or|see|compare|in|from|of|with|also|"
                    r"[A-Z][a-z]+)$", before) and not FULL.search(text):
                continue
            numeral(edits, text, m.start("ch"), m.end("ch"), m.start("v") if m["v"] else None)
        return edits, last
    lead = re.match(r"\W*(?:(?:Compare|Comp\.|See|Cf\.)\s+)?", text).end()
    margin = kind == "ref"
    book = last if margin and not FULL.match(text, lead) and not ONE.match(text, lead) else None
    found = matches(text, book)
    if found:
        last = found[-1][1]
    m = EDITOR.match(text)
    editor = [(0, len(text))] if m else [x.span() for x in re.finditer(r"\[(?:Ed|Tr)\.?:.*?(?:\]|$)", text)]
    misprints = []
    for q in re.finditer(f"[{OPEN}]([^{OPEN}{SHUT}]*)[{SHUT}]", text):
        inside = [x[0] for x in found if q.start(1) <= x[0].start() < q.end(1)]
        rest = "".join(c for i, c in enumerate(text[q.start(1):q.end(1)], q.start(1)) if not any(x.start() <= i < x.end() for x in inside))
        if not re.search(r"\w", rest) and any(a <= q.start() < z for a, z in editor):
            misprints.append(q.span())
    for m, b, _ in found:
        g = m.groupdict()
        if any(a <= m.start() < z for a, z in misprints):
            continue
        if g.get("num") and re.fullmatch("I+", g["num"]):
            a, z = m.span("num")
            edits.append((a, z + (text[z] == "."), NUMBERS[g["num"]]))
        if not g.get("ch"):
            if g.get("ach") and g.get("avs") and text[m.end("ach"):m.start("avs")].strip() == ".":
                edits.append((m.end("ach"), m.start("avs"), ":"))
            continue
        a, z = m.span("ch")
        if BOOKS[b][1] == 1 and not g["vs"]:   # "Jude iv.": a verse
            numeral(edits, text, a, z, None)
            continue
        numeral(edits, text, a, z, m.start("vs") if g["vs"] else None)
        if g["chto"]:
            if text[z] == ".":
                edits[-1:] = [(z, z + 1, "")] if edits[-1][0] == z else [edits[-1], (z, z + 1, "")]
            numeral(edits, text, *m.span("chto"), None)
        if g["ch2"] and g["ch2"].endswith("."):
            numeral(edits, text, m.start("ch2"), m.end("ch2") - 1, m.start("vs2"))
    return edits, last


def value(v):
    """The passage in to="..."."""
    for a, b, new in reversed(change(v, "main")[0]):
        v = v[:a] + new + v[b:]
    return v


def convert(md):
    """The text of a chapter with Arabic numerals."""
    out, last = [], None
    for block in re.split(r"(\n\s*\n|\n(?=\[\^[\w-]+\]:|#|:::|\|))", md):
        edits = []
        for kind, attrs, at in pieces(block):
            text = text_of(block, at)
            if kind == "to" and 'to=""' in attrs:
                continue
            here, last = change(text, kind, last)
            for a, b, new in here:
                for k in range(a, b):   # letter by letter, so that markup in between stays
                    edits.append((at[k], new if k == a else ""))
        for i, new in sorted(edits, key=lambda e: e[0], reverse=True):
            block = block[:i] + new + block[i + 1:]
        out.append(re.sub(r'(?<=\bto=")[^"]*(?=")', lambda m: value(m.group()), block))
    return "".join(out)


def texts():
    """Every chapter of this repository, without the library's copy of Pope and the notes on the edition."""
    for f in sorted(ROOT.rglob("*.md")):
        where = f.relative_to(ROOT)
        if len(where.parts) > 1 and f.name.upper() != f.name.replace(".md", ".MD") and where.parts[0] not in ("site", "logo", "tools") \
                and where.parts[:2] != ("authors", "wbpope"):
            yield f


if __name__ == "__main__":
    check, left = "--check" in sys.argv, 0
    for f in texts():
        old = f.read_text()
        new = convert(old)
        if new == old:
            continue
        if check:
            for n, (a, b) in enumerate(zip(old.split("\n"), new.split("\n")), 1):
                if a != b:
                    left += 1
                    print(f"{f.relative_to(ROOT)}:{n}: a Scripture reference has a Roman numeral")
        else:
            f.write_text(new)
            print("changed", f.relative_to(ROOT))
    if left:
        sys.exit(f"{left} lines to change. Run: python3 site/arabic.py")
