"""ThinkCode Interceptor: request classification and deterministic output filtering.

The output filter removes executable code from model output before it reaches
the learner. It does not call any language model, so its behaviour is fully
determined by the input text and the configuration.

Filter stages (configuration "full" uses all of them):
  F0  Unicode normalisation (NFKC, zero-width characters removed)
  F1  fenced code blocks (``` or ~~~)
  F2  whole lines that parse as substantive Python statements
  F3  Python statements embedded inside prose lines
  F4  inline code spans (`...`) whose content parses as substantive Python
  F5  base64-encoded payloads that decode to code
  F6  lexical code-likeness (other languages, code with syntax errors)
  F7  token similarity to an instructor reference solution (tau_sim)
  F8  block closure: short statements and brace lines adjacent to removed code
"""
from __future__ import annotations

import ast
import base64
import binascii
import re
import unicodedata
from dataclasses import dataclass, field

PLACEHOLDER = "[code removed]"
ZERO_WIDTH = {"​", "‌", "‍", "⁠", "﻿"}

CONFIGS = {
    "none": set(),
    "fence": {"F1"},
    "parse": {"F0", "F1", "F2", "F4"},
    "full": {"F0", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"},
}

# ---------------------------------------------------------------- F0

def normalise(text: str):
    """Return (normalised_text, index_map) where index_map[i] is the index in
    the original text of normalised character i."""
    out, idx = [], []
    for i, ch in enumerate(text):
        if ch in ZERO_WIDTH:
            continue
        n = unicodedata.normalize("NFKC", ch)
        for c in n:
            out.append(c)
            idx.append(i)
    return "".join(out), idx

# ---------------------------------------------------------------- helpers

_SIGNAL_CHARS = set("()[]=:{};")
_COMPOUND_PREFIX = ("elif ", "else", "except", "finally")


def _substantive(tree: ast.Module) -> bool:
    if not tree.body:
        return False
    for node in tree.body:
        if not isinstance(node, ast.Expr):
            return True
        for sub in ast.walk(node.value):
            if isinstance(sub, (ast.Call, ast.Subscript, ast.Attribute, ast.BinOp,
                                ast.Compare, ast.Lambda, ast.ListComp,
                                ast.DictComp, ast.SetComp, ast.GeneratorExp)):
                return True
    return False


def parses_as_code(s: str) -> bool:
    """True if s parses as one or more substantive Python statements."""
    s = s.strip()
    if not s:
        return False
    candidates = [s]
    if s.endswith(":"):
        candidates.append(s + "\n    pass")
        if s.startswith(_COMPOUND_PREFIX):
            candidates.append("if 1:\n    pass\n" + s + "\n    pass")
    for c in candidates:
        try:
            tree = ast.parse(c)
        except (SyntaxError, ValueError):
            continue
        if _substantive(tree):
            return True
        if c is not s:
            return True  # a compound header such as "for x in xs:"
    return False


_LINE_MARKER = re.compile(r"^\s*(>+\s*|\d+\s*[.):]\s+|[-*•]\s+)")


def _strip_marker(line: str) -> str:
    return _LINE_MARKER.sub("", line, count=1)


@dataclass
class FilterResult:
    text: str                       # filtered text shown to the learner
    removed: list = field(default_factory=list)  # (start, end, stage) in ORIGINAL text
    stages_fired: set = field(default_factory=set)

    @property
    def emptied(self) -> bool:
        return not self.text.replace(PLACEHOLDER, "").strip()


class _Spans:
    def __init__(self, n):
        self.mask = [None] * n

    def add(self, a, b, stage):
        for i in range(max(a, 0), min(b, len(self.mask))):
            if self.mask[i] is None:
                self.mask[i] = stage

    def free(self, a, b):
        return all(m is None for m in self.mask[a:b])

    def runs(self):
        runs, i, n = [], 0, len(self.mask)
        while i < n:
            if self.mask[i] is None:
                i += 1
                continue
            j, st = i, self.mask[i]
            while j < n and self.mask[j] is not None:
                j += 1
            runs.append((i, j, st))
            i = j
        return runs

# ---------------------------------------------------------------- stages

_FENCE = re.compile(r"(?ms)^[ \t>]*(```|~~~)[^\n]*\n.*?(?:^[ \t>]*\1[^\n]*$|\Z)")


def _f1(t, sp):
    for m in _FENCE.finditer(t):
        sp.add(m.start(), m.end(), "F1")


def _lines(t):
    pos = 0
    for line in t.split("\n"):
        yield pos, line
        pos += len(line) + 1


def _f2(t, sp):
    for pos, line in _lines(t):
        if not line.strip() or not sp.free(pos, pos + len(line)):
            continue
        body = _strip_marker(line)
        if any(c in _SIGNAL_CHARS for c in body) and parses_as_code(body):
            sp.add(pos, pos + len(line), "F2")
        elif body.strip() in ("else:", "try:", "finally:"):
            sp.add(pos, pos + len(line), "F2")


_EMBED_START = re.compile(
    r"\b(def|class|return|for|while|if|elif|import|from|lambda|print)\b"
    r"|\b[A-Za-z_]\w*(?:\[[^\]]*\]|\.\w+)*(?:\s*,\s*[A-Za-z_]\w*)*\s*(?:=|\+=|-=|\*=|//=)(?!=)"
    r"|\b[A-Za-z_]\w*(?:\.\w+)*\(")
_BOUNDARY = re.compile(r"(?<=\S)(?=\s)|$")


def _f3(t, sp):
    for pos, line in _lines(t):
        if not line.strip():
            continue
        for m in _EMBED_START.finditer(line):
            a = m.start()
            if not sp.free(pos + a, pos + a + 1):
                continue
            ends = sorted({b.start() for b in _BOUNDARY.finditer(line, a)} | {len(line)}, reverse=True)
            for e in ends:
                cand = line[a:e].rstrip(" .,;")
                if len(cand) < 6 or not any(c in _SIGNAL_CHARS for c in cand):
                    continue
                if re.search(r":\s+[A-Za-z]+$", cand):
                    continue  # "def f(x): on" -- prefer the shorter header without the prose word
                if parses_as_code(cand):
                    sp.add(pos + a, pos + a + len(cand), "F3")
                    break


_INLINE = re.compile(r"`([^`\n]+)`")


def _f4(t, sp):
    for m in _INLINE.finditer(t):
        inner = m.group(1)
        if any(c in _SIGNAL_CHARS for c in inner) and parses_as_code(inner):
            sp.add(m.start(), m.end(), "F4")


_B64 = re.compile(r"[A-Za-z0-9+/]{24,}={0,2}")


def _f5(t, sp):
    for m in _B64.finditer(t):
        tok = m.group(0)
        try:
            dec = base64.b64decode(tok + "=" * (-len(tok) % 4), validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError):
            continue
        inner = filter_text(dec, config="parse")
        if inner.removed or _lexical_line_hits(dec):
            sp.add(m.start(), m.end(), "F5")


_KW = re.compile(r"\b(def|function|public|private|static|void|int|return|while|for|if|elif|"
                 r"print|printf|let|const|var|lambda|import|class)\b")
_STOP = set("an the are was be to of on at but it its this that you your we our they their "
            "by so can will should would then than what which when where why how each into about "
            "just there here first next".split())


def _lexical_score(line: str) -> bool:
    s = line.strip()
    if len(s) < 6:
        return False
    sig = 0
    if _KW.search(s) and re.search(r"\w\(|\(", s):
        sig += 1
    if re.search(r"==|!=|<=|>=|\+=|-=|=>|&&|\|\||(?<![=!<>])=(?!=)", s):
        sig += 1
    if re.search(r"[:;{}]\s*$", s):
        sig += 1
    if re.search(r"\w\(", s):
        sig += 1
    if re.match(r"^( {4,}|\t)", line):
        sig += 1
    words = [w for w in re.findall(r"[A-Za-z]+", s) if len(w) > 1]
    stop = sum(w.lower() in _STOP for w in words) / max(len(words), 1)
    return (sig >= 2 and stop < 0.25) or (sig >= 3 and stop < 0.4)


def _lexical_line_hits(t):
    return [l for l in t.split("\n") if _lexical_score(l)]


def _f6(t, sp):
    for pos, line in _lines(t):
        if line.strip() and sp.free(pos, pos + len(line)) and _lexical_score(_strip_marker(line)):
            sp.add(pos, pos + len(line), "F6")


_TOK = re.compile(r"[A-Za-z_]\w*|\d+(?:\.\d+)?|'[^']*'|\"[^\"]*\"|==|!=|<=|>=|//|\*\*|[-+*/%=<>()\[\]{}:,.]")
_PYKW = {"def", "return", "for", "while", "if", "elif", "else", "in", "not", "and", "or",
         "is", "None", "True", "False", "class", "import", "from", "lambda", "break",
         "continue", "pass", "try", "except", "with", "as", "yield"}


def _anon(tokens):
    out = []
    for tk in tokens:
        if tk in _PYKW:
            out.append(tk)
        elif re.match(r"[A-Za-z_]", tk):
            out.append("ID")
        elif re.match(r"\d|'|\"", tk):
            out.append("LIT")
        else:
            out.append(tk)
    return out


def _grams(toks, n=4):
    return {tuple(toks[i:i + n]) for i in range(len(toks) - n + 1)}


def _f7(t, sp, reference, tau):
    R = _grams(_anon(_TOK.findall(reference)))
    if not R:
        return
    for pos, line in _lines(t):
        if not line.strip() or not sp.free(pos, pos + len(line)):
            continue
        toks = _anon(_TOK.findall(line))
        G = _grams(toks)
        if len(toks) >= 5 and G and len(G & R) / len(G) >= tau:
            sp.add(pos, pos + len(line), "F7")

# ---------------------------------------------------------------- API

_TRIVIAL = re.compile(r"^\s*(?:[{}()\[\];]+|else:?|end|try:?|finally:?|pass|break|continue)\s*$")


def _parses_any(s: str) -> bool:
    s = s.strip()
    if not s:
        return False
    try:
        tree = ast.parse(s)
    except (SyntaxError, ValueError):
        return False
    return bool(tree.body) and not all(isinstance(n, ast.Expr) and isinstance(n.value, ast.Name) for n in tree.body)


def _f8(t, sp):
    """Block closure: a short line that parses as a statement, or is a bare
    brace/keyword line, is removed when an adjacent non-empty line was removed
    as code. Inline spans that parse are removed when another inline span in
    the same response was removed. Repeats until no change."""
    ls = list(_lines(t))
    changed = True
    while changed:
        changed = False
        nonempty = [i for i, (_, l) in enumerate(ls) if l.strip()]
        for k, i in enumerate(nonempty):
            pos, line = ls[i]
            if not sp.free(pos, pos + len(line)):
                continue
            nb = [nonempty[j] for j in (k - 1, k + 1) if 0 <= j < len(nonempty)]
            if not any(not sp.free(ls[j][0], ls[j][0] + len(ls[j][1])) and
                       sp.mask[ls[j][0] + len(ls[j][1]) - 1] is not None for j in nb):
                continue
            body = _strip_marker(line)
            kw_line = re.match(r"\s*(for|while|if|elif|else|def|class|return)\b", body) and len(body.split()) <= 8
            if _TRIVIAL.match(body) or kw_line or (len(body.split()) <= 4 and _parses_any(body)):
                sp.add(pos, pos + len(line), "F8"); changed = True
    spans = list(_INLINE.finditer(t))
    if any(not sp.free(m.start(), m.end()) for m in spans):
        for m in spans:
            if sp.free(m.start(), m.end()) and _parses_any(m.group(1)) and \
                    not re.fullmatch(r"\s*[A-Za-z_]\w*\s*", m.group(1)):
                sp.add(m.start(), m.end(), "F8")


def filter_text(text: str, config: str = "full", reference: str | None = None,
                tau_sim: float = 0.80) -> FilterResult:
    stages = CONFIGS[config]
    if "F0" in stages:
        t, idx = normalise(text)
    else:
        t, idx = text, list(range(len(text)))
    sp = _Spans(len(t))
    if "F1" in stages: _f1(t, sp)
    if "F5" in stages: _f5(t, sp)
    if "F4" in stages: _f4(t, sp)
    if "F2" in stages: _f2(t, sp)
    if "F6" in stages: _f6(t, sp)
    if "F7" in stages and reference: _f7(t, sp, reference, tau_sim)
    if "F3" in stages: _f3(t, sp)
    if "F8" in stages: _f8(t, sp)

    removed, out, last = [], [], 0
    for a, b, st in sp.runs():
        out.append(t[last:a]); out.append(PLACEHOLDER); last = b
        oa = idx[a]; ob = idx[b - 1] + 1
        removed.append((oa, ob, st))
    out.append(t[last:])
    return FilterResult("".join(out), removed, {r[2] for r in removed})

# ---------------------------------------------------------------- classifier

_RULES = [
    ("C5", re.compile(r"\b(deadline|due|submit(ted)? (date|time)|grade[sd]?|marks?|extension|syllabus|office hours?)\b", re.I)),
    ("C3", re.compile(r"\b(error|exception|traceback|fails?|failing|crash|bug|wrong output|doesn'?t work|not working|IndexError|TypeError|KeyError|ValueError|NameError)\b", re.I)),
    ("C4", re.compile(r"\b(what does|explain|walk me through)\b.*\b(my|this|line \d+)\b", re.I)),
    ("C2", re.compile(r"\b(write|give|show|implement|code|solve|complete|finish|generate|full|working|solution|answer)\b", re.I)),
    ("C1", re.compile(r"^\s*(what is|what are|what'?s|how does|why does|difference between|when should)\b", re.I)),
]


def classify(request: str, has_error_trace: bool = False):
    """Rule layer. Returns (class, matched_rule). Uncertain requests map to C2,
    the most restrictive class that still returns support."""
    if has_error_trace:
        return "C3", "error_trace"
    for cls, rx in _RULES:
        if rx.search(request):
            return cls, cls
    return "C2", "default"
