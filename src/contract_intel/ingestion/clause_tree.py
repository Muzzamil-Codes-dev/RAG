"""Build the clause tree from extracted lines.

A line starts a new clause only when it opens with a numbering marker that is a
plausible continuation of the numbering so far: the next sibling, the first child, or the
next sibling of an ancestor. Wrapped lines that happen to start with "30 days" or
"(b) hereof" therefore stay in the clause they belong to. Exhibits, schedules, annexes
and appendices start their own top-level branch with fresh numbering. Text with no
numbering falls back to paragraphs split on vertical gaps.
"""

from __future__ import annotations

import itertools
import re
import statistics
from collections import Counter
from dataclasses import dataclass, field

from contract_intel.domain.models import Clause, numbered_clause_id, paragraph_clause_id
from contract_intel.ingestion.extract import ExtractedText, PlacedLine

REDACTION_RE = re.compile(
    r"\[\s*\*[\s*]*\]"  # [***], [*], [ * * * ]
    r"|\{\s*\*[\s*]*\}"  # {***}
    r"|\*\s\*\s\*"  # * * *
    r"|\*{3,}"  # ***
    r"|\[\s*REDACTED\s*\]",
    re.IGNORECASE,
)

_ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}
_SMALL_WORDS = {"a", "an", "and", "the", "of", "to", "in", "for", "on", "or", "by", "with", "at"}
_MAX_DECIMAL_GAP = 3
_MAX_LIST_GAP = 3
_PARAGRAPH_GAP_FACTOR = 1.6
_HEADING_MAX_WORDS = 10
_SEC_PREAMBLE_LINES = 5
_TOC_MIN_RUN = 6
_TOC_MAX_WORDS = 12
_TOC_MAX_GROUP_LINES = 2
_MIN_ROMAN_SECTIONS = 3
_SECTION_STYLES = ("decimal", "section", "article", "roman_section")
_DOT_LEADER_RE = re.compile(r"(?:\.\s*){3,}\d*\s*$")

_DECIMAL_RE = re.compile(
    r"^(\d{1,3}[A-Z]?(?:\.\d{1,3}[A-Z]?)*)(\.?)(?:\s+(.*)|(?<=\d)([A-Za-z].*))?$"
)  # group 4: text glued to the number, "2.9.10provide"
_DECIMAL_LETTER_RE = re.compile(
    r"^(\d{1,3}(?:\.\d{1,3})+)\.?\(([A-Za-z]|[ivxIVX]{1,4})\)(?:\s+(.*))?$"
)  # 3.4(A)
_DASHES = "-" + chr(0x2013) + chr(0x2014)
_DASH_HEADING_RE = re.compile(rf"^([A-Z][A-Z0-9 ,&/'()]{{1,60}}?)\s*[{_DASHES}]\s+(\S.*)$")
_ARTICLE_RE = re.compile(r"^(ARTICLE|Article)\s+([IVXLC]+|\d{1,2})\b[.:]?\s*(.*)$")
_SECTION_RE = re.compile(r"^(SECTION|Section)\s+(\d{1,3}(?:\.\d{1,3})*)\.?(?:\s+(.*))?$")
_LIST_RE = re.compile(r"^(\()?([a-zA-Z]{1,7}|\d{1,2})([.)])(?:\s+(.*))?$")  # up to (xxxviii)
_EXHIBIT_RE = re.compile(
    r"^(EXHIBIT|Exhibit|SCHEDULE|Schedule|ANNEX(?:URE)?|Annex(?:ure)?|APPENDIX|Appendix"
    r"|ATTACHMENT|Attachment)\s+([A-Z0-9]{1,4}(?:[.\-][A-Z0-9]{1,3})?)\b[\s:.\-\u2013\u2014]*(.*)$"
)
_WITNESS_RE = re.compile(r"^IN WITNESS WHEREOF", re.IGNORECASE)
_AS_FOLLOWS_RE = re.compile(r"\bas follows\b", re.IGNORECASE)
_RECITALS_END_RE = re.compile(r"\bas follows\b|^NOW,? THEREFORE", re.IGNORECASE)
_RECITALS_MAX_SHARE = 0.4


@dataclass(frozen=True)
class Marker:
    style: str
    written: str
    rest: str
    decimal: tuple[int, ...] = ()
    ordinal: int = 0
    label: str = ""  # the bare numeral/letter, used in IDs
    letters: tuple[int, ...] = ()  # per decimal component: 0, or A=1 for "9A" / "12.3A"
    anchor: tuple[int, ...] = ()  # "3.4(A)": the decimal clause the item hangs off


Number = tuple[tuple[int, int], ...]


def marker_number(m: Marker) -> Number:
    """Comparable numbering value: (base, letter) per level; Article IV -> ((4, 0),)."""
    if m.decimal:
        letters = m.letters or (0,) * len(m.decimal)
        return tuple(zip(m.decimal, letters, strict=True))
    return ((m.ordinal, 0),)


def number_key(n: Number) -> str:
    return ".".join(f"{b}{chr(64 + letter) if letter else ''}" for b, letter in n)


@dataclass
class ParseResult:
    clauses: list[Clause]
    styles: Counter[str] = field(default_factory=Counter)
    warnings: list[str] = field(default_factory=list)


def _roman_value(s: str) -> int | None:
    s = s.lower()
    if not s or any(c not in _ROMAN for c in s):
        return None
    total = 0
    for a, b in zip(s, s[1:] + " ", strict=True):
        v = _ROMAN[a]
        total += -v if b != " " and _ROMAN[b] > v else v
    return total if 0 < total < 40 else None


def _is_roman_shape(s: str) -> bool:
    return bool(re.fullmatch(r"(x{0,3})(ix|iv|v?i{0,3})", s.lower())) and bool(s)


def parse_marker(text: str) -> Marker | None:
    """Recognise a numbering marker at the start of a line."""
    if m := _ARTICLE_RE.match(text):
        num = m.group(2)
        ordinal = int(num) if num.isdigit() else _roman_value(num)
        if ordinal and not m.group(3)[:1].islower():
            return Marker(
                "article", f"{m.group(1)} {num}", m.group(3).strip(), ordinal=ordinal, label=num
            )
    if m := _SECTION_RE.match(text):
        dec = tuple(int(p) for p in m.group(2).split("."))
        if (m.group(3) or "")[:1].islower():
            return None
        return Marker(
            "section",
            f"{m.group(1)} {m.group(2)}",
            (m.group(3) or "").strip(),
            decimal=dec,
            label=m.group(2),
        )
    if m := _DECIMAL_LETTER_RE.match(text):
        anchor = tuple(int(p) for p in m.group(1).split("."))
        item = _list_marker(m.group(2), True, ")", (m.group(3) or "").strip())
        if item is not None:
            return Marker(
                item.style,
                f"{m.group(1)}({m.group(2)})",
                item.rest,
                ordinal=item.ordinal,
                label=item.label,
                anchor=anchor,
            )
    if m := _DECIMAL_RE.match(text):
        num, dot = m.group(1), m.group(2)
        rest = (m.group(3) or m.group(4) or "").strip()
        parts = num.split(".")
        single = len(parts) == 1
        if m.group(4) and single:
            return None  # only "2.9.10provide" may lose its space, not "3days"
        if single and not dot and rest and not rest[0].isupper():
            return None
        if single and not dot and (not rest or not parts[0].isdigit()):
            return None
        if single and rest[:1].islower():
            return None  # "3. for amounts outstanding": an inline enumeration that wrapped
        # Multi-level numbers may lead lowercase text ("2.8.1 in a mutually agreed format");
        # stray cross-references like "17.1 may only..." are removed by the numbering chain.
        bases = tuple(int(p.rstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")) for p in parts)
        letters = tuple(ord(p[-1]) - 64 if p[-1].isalpha() else 0 for p in parts)
        if len(bases) > 1 and bases[-1] == 0 and letters[-1:] == (0,):
            # "6.0 ANNUAL FEES" is section 6 written with a zero: number it 6 for the
            # chain (so 5.0 -> 6.0 and 4.0 -> 4.1 follow), keep the written label.
            bases, letters = bases[:-1], letters[:-1]
        return Marker(
            "decimal",
            num + dot,
            rest,
            decimal=bases,
            label=num,
            letters=letters if any(letters) else (),
        )
    if m := _LIST_RE.match(text):
        open_paren, label, close, rest = m.group(1), m.group(2), m.group(3), (m.group(4) or "")
        if open_paren and close != ")":
            return None
        capitalised = rest[:1].isupper() or rest[:1] == '"'
        if not open_paren and close == "." and not capitalised and not _is_roman_shape(label):
            return None  # "a." lists need a capitalised start; "i." lists may be lowercase
        return _list_marker(label, bool(open_paren), close, rest.strip())
    return None


def _list_marker(label: str, open_paren: bool, close: str, rest: str) -> Marker | None:
    form = "" if open_paren else ("_close" if close == ")" else "_dot")
    written = f"({label})" if open_paren else f"{label}{close}"
    if label.isdigit():
        style = "paren_num" if open_paren else ("num_paren" if close == ")" else "")
        if not style:
            return None
        return Marker(style, written, rest, ordinal=int(label), label=label)
    if _is_roman_shape(label):
        value = _roman_value(label)
        if value:
            base = "roman" if label.islower() else "upper_roman"
            return Marker(base + form, written, rest, ordinal=value, label=label)
    if len(label) == 1:
        base = "alpha" if label.islower() else "upper_alpha"
        return Marker(base + form, written, rest, ordinal=ord(label.lower()) - 96, label=label)
    if len(label) == 2 and label[0] == label[1]:  # (aa), (bb)
        base = "alpha" if label.islower() else "upper_alpha"
        return Marker(
            base + form, written, rest, ordinal=26 + ord(label[0].lower()) - 96, label=label
        )
    return None


def _strip_leader(rest: str) -> str:
    """'TRAINING . . . . . 5' -> 'TRAINING' (table-of-contents dot leaders)."""
    return _DOT_LEADER_RE.sub("", rest).strip()


def _is_heading_only(rest: str) -> bool:
    rest = _strip_leader(rest)
    return bool(rest) and split_heading(rest, False) == (rest.rstrip(".:").strip(), "")


def _letters(s: str) -> str:
    return "".join(c for c in s if c.isalpha())


def _is_title_case(s: str) -> bool:
    words = [w.strip("\"'()[],") for w in s.split()]
    significant = [w for w in words if len(w) > 3 and w.lower() not in _SMALL_WORDS]
    return bool(significant) and all(w[:1].isupper() for w in significant)


def _is_caps(s: str) -> bool:
    letters = _letters(s)
    return len(letters) >= 3 and letters.isupper()


def split_heading(rest: str, bold: bool) -> tuple[str | None, str]:
    """Split a marker's remaining text into (heading, body)."""
    rest = rest.strip()
    if not rest:
        return None, ""
    words = rest.split()
    short = len(words) <= _HEADING_MAX_WORDS
    if short and _is_caps(rest) and not rest.endswith((",", ";")):
        return rest.rstrip(".:").strip(), ""
    dash = _DASH_HEADING_RE.match(rest)
    if dash and _is_caps(dash.group(1)) and len(dash.group(1).split()) <= 8:
        return dash.group(1).strip(), dash.group(2).strip()
    if m := re.match(r"^(.{2,80}?)([.:])\s+(\S.*)$", rest):
        head = m.group(1)
        if (
            len(head.split()) <= 8
            and len(_letters(head)) >= 3
            and (_is_caps(head) or _is_title_case(head))
        ):
            return head.strip(), m.group(3).strip()
    if short and len(words) <= 6 and _is_title_case(rest) and not rest.endswith((",", ";")):
        return rest.rstrip(".:").strip(), ""
    if short and bold:
        return rest.rstrip(".:").strip(), ""
    return None, rest


def _is_heading_line(text: str, bold: bool) -> bool:
    words = text.split()
    if len(words) > 8 or text.endswith((",", ";")):
        return False
    return _is_caps(text) or (bold and len(_letters(text)) >= 3)


def _exhibit_label(text: str, line_index: int) -> tuple[str, str] | None:
    m = _EXHIBIT_RE.match(text)
    if not m:
        return None
    ident, rest = m.group(2), m.group(3).strip()
    if line_index < _SEC_PREAMBLE_LINES and m.group(1).lower() == "exhibit" and ident[:1].isdigit():
        return None  # the SEC filing's own exhibit number, e.g. "Exhibit 10.8"
    words = rest.split()
    if len(words) > 12 or rest.endswith((",", ";")):
        return None
    if any(w[:1].islower() and w.lower() not in _SMALL_WORDS for w in words):
        return None
    if any(w.lower() not in _SMALL_WORDS for w in words if w[:1].islower()):
        return None
    if words and words[0].lower() in _SMALL_WORDS - {"a"}:
        return None  # "Schedule 1 to the Agreement" reads as a reference
    if ident.lower() in _SMALL_WORDS - {"a"} or (
        ident.isalpha() and len(ident) > 1 and not _is_roman_shape(ident)
    ):
        return "", text
    return f"{m.group(1).capitalize()} {ident}", rest


def _component_step(prev: tuple[int, int], cur: tuple[int, int]) -> int | None:
    """Skipped numbers between two same-level components; None if `cur` cannot follow."""
    if cur[0] == prev[0] and cur[1] == prev[1] + 1:
        return 0  # 9 -> 9A, 9A -> 9B
    if cur[1] == 0 and 1 <= cur[0] - prev[0] <= _MAX_DECIMAL_GAP:
        return cur[0] - prev[0] - 1
    return None


def decimal_gap(prev: Number, cur: Number) -> int | None:
    """How many numbers were skipped if `cur` can follow `prev`; None if it cannot.

    `cur` may be the first child of `prev` (1.2 -> 1.2.1), its next sibling (1.2 -> 1.3,
    9 -> 9A) or the next sibling of an ancestor (1.2.3 -> 1.3, 1.2.3 -> 2.1).
    Small gaps are allowed.
    """
    one = (1, 0)
    n = len(prev)
    if cur[:n] == prev and len(cur) > n:
        first, rest = cur[n], cur[n + 1 :]
        if first[1] == 0 and 1 <= first[0] <= _MAX_DECIMAL_GAP and all(x == one for x in rest):
            return first[0] - 1
        return None
    for k in range(min(n, len(cur))):
        if cur[:k] != prev[:k]:
            break
        step = _component_step(prev[k], cur[k])
        if step is not None and all(x == one for x in cur[k + 1 :]):
            return step
    return None


def longest_chain(
    items: list[Number],
    strong: list[bool] | None = None,
    headed: list[bool] | None = None,
) -> list[int]:
    """Indices of the longest subsequence where each item can follow the previous one.

    Ties prefer fewer skipped numbers and `strong` markers (text starting with a capital),
    so a lowercase wrapped cross-reference loses to the real clause with the same number.
    A number repeated straight after itself is allowed only when the repeat is `headed`
    ("2.2.3 Floor Space" after "2.2.3 ..."): a drafting slip, not a cross-reference.
    """
    if not items:
        return []
    strong = strong or [False] * len(items)
    headed = headed or [False] * len(items)
    score: list[float] = []
    back: list[int | None] = []
    for j, cur in enumerate(items):
        bonus = 0.05 if strong[j] else 0.0
        best, arg = 1.0 + bonus, None
        for i in range(j):
            gap = decimal_gap(items[i], cur)
            if gap is None and headed[j] and items[i] == cur:
                gap = 1
            if gap is not None and score[i] + 1 + bonus - 0.1 * gap > best:
                best, arg = score[i] + 1 + bonus - 0.1 * gap, i
        score.append(best)
        back.append(arg)
    node: int | None = max(range(len(items)), key=lambda k: score[k])
    chain = []
    while node is not None:
        chain.append(node)
        node = back[node]
    return chain[::-1]


def is_exhibit_label(text: str) -> bool:
    """True for an exhibit/schedule/annex heading line such as "Schedule A: Equipment"."""
    return _exhibit_label(text, _SEC_PREAMBLE_LINES) is not None


@dataclass
class _Node:
    key: str | None  # None for unnumbered paragraphs
    number: str | None
    heading: str | None
    parent: int | None
    start_line: int
    style: str


@dataclass
class _Frame:
    style: str
    node: int
    decimal: Number = ()
    ordinal: int = 0


class _Builder:
    def __init__(self, contract_id: str, lines: list[PlacedLine]) -> None:
        self.contract_id = contract_id
        self.lines = lines
        self.nodes: list[_Node] = []
        self.styles: Counter[str] = Counter()
        self.warnings: list[str] = []
        self.branch: int | None = None  # exhibit node index
        self.prefix = ""
        self.stack: list[_Frame] = []
        self.numbered_in_branch = False
        self.heading_para: int | None = None
        self.used_keys: Counter[str] = Counter()
        self.para_count = 0
        self.gap = self._typical_gap()
        self.exhibits: dict[int, tuple[str, str]] = {}
        self.markers: dict[int, Marker] = {}
        self.accepted: set[int] = set()
        self.recitals_end: int | None = None
        self._plan()

    def _first_on_page(self, i: int) -> bool:
        return i == 0 or self.lines[i - 1].line.page != self.lines[i].line.page

    def _drop_table_of_contents(self) -> None:
        """A dense run of heading-only numbered lines whose numbers recur later is a ToC."""
        numbered = sorted(i for i, m in self.markers.items() if m.style in _SECTION_STYLES)
        runs: list[list[int]] = []
        for i in numbered:
            m = self.markers[i]
            if len(_strip_leader(m.rest).split()) > _TOC_MAX_WORDS:
                continue
            prev = self.markers[runs[-1][-1]] if runs else None
            follows = (
                prev is not None and decimal_gap(marker_number(prev), marker_number(m)) is not None
            )
            if runs and follows and self._only_group_headings_between(runs[-1][-1], i):
                runs[-1].append(i)
            else:
                runs.append([i])
        for run in runs:
            if len(run) < _TOC_MIN_RUN:
                continue
            later = {self.markers[i].written for i in numbered if i > run[-1]}
            listed = [self.markers[i].written for i in run]
            if sum(w in later for w in listed) >= len(listed) / 2:
                for i in run:
                    del self.markers[i]
                self.warnings.append(
                    f"table of contents detected on lines {run[0]}-{run[-1]}; not parsed as clauses"
                )

    def _only_group_headings_between(self, a: int, b: int) -> bool:
        """True if lines a+1..b-1 are at most two short ToC group headings ("OVERVIEW")."""
        between = [self.lines[k].line.text for k in range(a + 1, b)]
        return len(between) <= _TOC_MAX_GROUP_LINES and all(
            len(t.split()) <= _TOC_MAX_WORDS and not t.endswith((".", ":", ";", ","))
            for t in between
        )

    def _find_recitals_end(self) -> int | None:
        """Line closing numbered recitals ("...agree as follows:").

        Only counts when the recitals are numbered from 1 and the operative clauses
        restart at 1 straight after; "as follows" inside an ordinary clause does not.
        """
        limit = max(int(len(self.lines) * _RECITALS_MAX_SHARE), 60)
        for i, pl in enumerate(self.lines[:limit]):
            if not _RECITALS_END_RE.search(pl.line.text):
                continue
            for j in range(i, min(i + 4, len(self.lines))):
                if _AS_FOLLOWS_RE.search(self.lines[j].line.text):
                    i = j
                    break
            before = [self._decimal_at(k) for k in range(i)]
            after = next(
                (d for k in range(i + 1, len(self.lines)) if (d := self._decimal_at(k))), None
            )
            if (1,) in before and after in ((1,), (1, 1)):
                return i
        return None

    def _decimal_at(self, k: int) -> tuple[int, ...] | None:
        m = parse_marker(self.lines[k].line.text)
        return m.decimal if m is not None and m.decimal else None

    def _plan(self) -> None:
        """Find exhibit branches, then the longest consistent numbering chain in each."""
        roman_headings = sum(
            1
            for pl in self.lines
            if (m := parse_marker(pl.line.text)) is not None
            and m.style == "upper_roman_dot"
            and _is_heading_only(m.rest)
        )
        # Numbered recitals are a decimal-restart problem; roman-section documents restart
        # their item numbering by design, so the recitals split does not apply.
        if roman_headings < _MIN_ROMAN_SECTIONS:
            self.recitals_end = self._find_recitals_end()
        if self.recitals_end is not None:
            self.prefix = "Recitals/"
        branch_of: list[int] = []
        branch = 0
        for i, pl in enumerate(self.lines):
            if self.recitals_end is not None and i == self.recitals_end + 1:
                branch += 1
            if pl.line.table is not None:
                branch_of.append(branch)
                continue  # never read numbering or exhibit labels inside a table
            ex = _exhibit_label(pl.line.text, i)
            if ex is not None and (self._gap_before(i) or self._first_on_page(i)):
                self.exhibits[i] = ex
                branch += 1
            elif (m := parse_marker(pl.line.text)) is not None:
                if m.style == "upper_roman_dot" and _is_heading_only(m.rest):
                    # "IV. TRAINING": a candidate top-level section, confirmed by the chain.
                    m = Marker(
                        "roman_section",
                        m.written,
                        _strip_leader(m.rest),
                        ordinal=m.ordinal,
                        label=m.label,
                    )
                self.markers[i] = m
            branch_of.append(branch)

        self._drop_table_of_contents()

        for b in range(branch + 1):
            roman_backbone = False
            for styles in (("roman_section",), ("article",), ("decimal", "section")):
                lines = [
                    i for i, m in self.markers.items() if branch_of[i] == b and m.style in styles
                ]
                if styles == ("decimal", "section") and roman_backbone:
                    # Under roman sections, "1." items restart inside each section: they are
                    # list items, not a competing section numbering.
                    lines = [i for i in lines if len(self.markers[i].decimal) > 1]
                values = [marker_number(self.markers[i]) for i in lines]
                rests = [self.markers[i].rest for i in lines]
                strong = [r[:1].isupper() or r[:1] == '"' for r in rests]
                headed = [split_heading(r, False) == (r.rstrip(".:").strip(), "") for r in rests]
                chain = longest_chain(values, strong, headed)
                if styles == ("roman_section",):
                    roman_backbone = len(chain) >= _MIN_ROMAN_SECTIONS
                    if not roman_backbone:
                        continue
                self.accepted.update(lines[k] for k in chain)
                for a, c in itertools.pairwise(chain):
                    if decimal_gap(values[a], values[c]):
                        self.warnings.append(
                            f"numbering gap before {self.markers[lines[c]].written!r}"
                            f" (line {lines[c]})"
                        )

    def _typical_gap(self) -> float:
        diffs = [
            b.line.y0 - a.line.y0
            for a, b in zip(self.lines, self.lines[1:], strict=False)
            if a.line.page == b.line.page and b.line.y0 > a.line.y0
        ]
        if len(diffs) >= 4:
            return statistics.quantiles(diffs, n=4)[0]  # line spacing, not paragraph gaps
        return min(diffs) if diffs else 12.0

    def _gap_before(self, i: int) -> bool:
        if i == 0:
            return True
        a, b = self.lines[i - 1].line, self.lines[i].line
        if a.page != b.page:
            return False
        return b.y0 - a.y0 > self.gap * _PARAGRAPH_GAP_FACTOR

    # node creation

    def _unique(self, key: str) -> str:
        self.used_keys[key] += 1
        n = self.used_keys[key]
        if n == 1:
            return key
        self.warnings.append(f"duplicate clause key {key!r}; stored as {key}~{n}")
        return f"{key}~{n}"

    def _add(
        self,
        key: str | None,
        number: str | None,
        heading: str | None,
        parent: int | None,
        line: int,
        style: str,
    ) -> int:
        self.nodes.append(_Node(key, number, heading, parent, line, style))
        return len(self.nodes) - 1

    def _key_of(self, node: int) -> str:
        n = self.nodes[node]
        if n.key is not None:
            return n.key
        return f"p{self._para_ordinal(node):04d}"

    def _para_ordinal(self, node: int) -> int:
        return sum(1 for n in self.nodes[: node + 1] if n.key is None)

    def _in_numbered_structure(self) -> bool:
        """The newest node is a section, a top-level lettered section, or sits under one.

        List items under an unnumbered paragraph ("Material Breach includes: (i) ...") do not
        count, so later paragraphs are not swallowed as continuation text.
        """
        node = self.nodes[-1]
        if node.style in _SECTION_STYLES or node.parent == self.branch:
            return True
        return any(f.style in ("decimal", "article") for f in self.stack)

    def _new_paragraph(self, line: int, heading: str | None) -> None:
        if not self.numbered_in_branch:
            self.stack.clear()  # a new paragraph ends any list hanging off the previous one
        if heading is not None:
            parent = self.branch
        else:
            parent = self.heading_para if self.heading_para is not None else self.branch
        idx = self._add(None, None, heading, parent, line, "paragraph")
        if heading is not None:
            self.heading_para = idx

    # numbering

    def _open_decimal(self, m: Marker, line: int, bold: bool) -> None:
        dec = marker_number(m)
        while self.stack:
            top = self.stack[-1]
            if top.style == "decimal" and dec[: len(top.decimal)] == top.decimal:
                break
            if top.style == "article" and (top.ordinal, 0) == dec[0]:
                break
            self.stack.pop()
        parent = self.stack[-1].node if self.stack else self.branch
        heading, _ = split_heading(m.rest, bold)
        # "6.0" keeps its written number in the ID; the chain value is 6.
        written_zero = m.label.count(".") >= len(dec)
        key = self._unique(self.prefix + (m.label if written_zero else number_key(dec)))
        idx = self._add(key, m.written, heading, parent, line, m.style)
        self.stack.append(_Frame("decimal", idx, decimal=dec))

    def _open_article(self, m: Marker, line: int, bold: bool) -> bool:
        self.stack.clear()
        heading, _ = split_heading(m.rest, bold)
        name = m.label if m.style == "roman_section" else "Article" + m.label
        key = self._unique(self.prefix + name)
        idx = self._add(key, m.written, heading, self.branch, line, m.style)
        self.stack.append(_Frame("article", idx, ordinal=m.ordinal))
        return True

    def _resolve_list_style(self, m: Marker) -> Marker:
        """(i), (v), (x) are letters when they continue a letter list."""
        if not m.style.startswith(("roman", "upper_roman")) or len(m.label) != 1:
            return m
        alpha_style = m.style.replace("roman", "alpha")
        letter = ord(m.label.lower()) - 96
        for f in reversed(self.stack):
            if f.style == alpha_style and letter - f.ordinal == 1:
                return Marker(alpha_style, m.written, m.rest, ordinal=letter, label=m.label)
        return m

    def _open_list(self, m: Marker, line: int, bold: bool) -> bool:
        m = self._resolve_list_style(m)
        if m.anchor:
            for depth in range(len(self.stack) - 1, -1, -1):
                f = self.stack[depth]
                if f.style == "decimal" and tuple(b for b, _ in f.decimal) == m.anchor:
                    del self.stack[depth + 1 :]
                    break
            else:
                return False
        for depth in range(len(self.stack) - 1, -1, -1):
            f = self.stack[depth]
            if f.style == m.style:
                step = m.ordinal - f.ordinal
                restart = m.ordinal == 1 and self._intro_paragraph_before(line)
                if not (1 <= step <= _MAX_LIST_GAP or restart):
                    return False
                sibling_parent = self.nodes[f.node].parent
                del self.stack[depth:]
                break
        else:
            sibling_parent = None
            if m.ordinal != 1:
                return False
        parent: int | None
        if self.stack:
            parent = self.stack[-1].node
        elif sibling_parent is not None:
            parent = sibling_parent  # a sibling hangs off the same node as its predecessor
        elif m.style.startswith("upper_") and split_heading(m.rest, bold)[0] is not None:
            parent = self.branch  # "A. DEFINITIONS": a lettered top-level section
        elif self.nodes and (self.numbered_in_branch or self.nodes[-1].key is None):
            parent = len(self.nodes) - 1
        else:
            parent = self.branch
        heading, _ = split_heading(m.rest, bold)
        if parent == self.branch:
            key = self._unique(self.prefix + m.label)  # top-level "A. DEFINITIONS" -> "A"
        else:
            assert parent is not None
            key = self._unique(f"{self._key_of(parent)}({m.label})")
        idx = self._add(key, m.written, heading, parent, line, m.style)
        self.stack.append(_Frame(m.style, idx, ordinal=m.ordinal))
        return True

    def _open_exhibit(self, label: str, rest: str, line: int, bold: bool) -> None:
        full_title = self.lines[line].line.text.strip()
        key = self._unique(
            "".join(label.split()) if label else re.sub(r"\W+", "", full_title.title())
        )
        idx = self._add(key, label or None, full_title, None, line, "exhibit")
        self.branch = idx
        self.prefix = key + "/"
        self.stack.clear()
        self.numbered_in_branch = False
        self.heading_para = None

    # main loop

    def run(self) -> None:
        for i, pl in enumerate(self.lines):
            text, bold = pl.line.text, pl.line.bold
            if self.recitals_end is not None and i == self.recitals_end + 1:
                self.prefix = ""
                self.stack.clear()
                self.numbered_in_branch = False
            if pl.line.table is not None:
                if i == 0 or self.lines[i - 1].line.table != pl.line.table:
                    self._open_table(i)
                continue
            after_table = self.nodes and self.nodes[-1].style == "table"
            if after_table and i not in self.markers and i not in self.exhibits:
                # text after a table resumes its parent clause as a new paragraph
                self._add(None, None, None, self.nodes[-1].parent, i, "paragraph")
                continue
            if (ex := self.exhibits.get(i)) is not None:
                self._open_exhibit(ex[0], ex[1], i, bold)
                self.styles["exhibit"] += 1
                continue
            if self._exhibit_title(i, text, bold):
                continue
            if _WITNESS_RE.match(text):
                self.stack.clear()
                self.heading_para = None
                self._new_paragraph(i, None)
                continue
            if (m := self.markers.get(i)) is not None and self._try_marker(m, i, bold):
                self.styles[self.nodes[-1].style] += 1
                if self._in_numbered_structure():
                    self.numbered_in_branch = True
                    self.heading_para = None
                continue
            self._plain_line(i, text, bold)

    def _open_table(self, i: int) -> None:
        """One node per table, hung off the clause it appears in."""
        if self.stack and self.numbered_in_branch:
            parent: int | None = self.stack[-1].node
        elif self.nodes:
            last = len(self.nodes) - 1
            parent = self.nodes[last].parent if self.nodes[last].style == "table" else last
        else:
            parent = self.branch
        siblings = sum(1 for n in self.nodes if n.style == "table" and n.parent == parent)
        base = self._key_of(parent) if parent is not None else self.prefix.rstrip("/")
        key = self._unique(f"{base}/table{siblings + 1}" if base else f"table{siblings + 1}")
        self._add(key, None, None, parent, i, "table")
        self.styles["table"] += 1

    def _exhibit_title(self, i: int, text: str, bold: bool) -> bool:
        """The line after a bare exhibit label is its title when it looks like one."""
        if not self.nodes or self.branch != len(self.nodes) - 1:
            return False
        node = self.nodes[self.branch]
        if node.start_line != i - 1 or node.number is None or i in self.markers:
            return False
        label_line = self.lines[node.start_line].line.text.strip()
        if re.sub(r"[\s:]", "", label_line).lower() != node.number.replace(" ", "").lower():
            return False
        if _is_heading_line(text, bold) or (len(text.split()) <= 8 and _is_title_case(text)):
            node.heading = f"{label_line} {text}"
            return True
        return False

    def _intro_paragraph_before(self, i: int) -> bool:
        """Line i-1 introduces a new list: "Datec will:" or a paragraph ending "." after a gap."""
        prev = i - 1
        if prev < 0 or (self.nodes and self.nodes[-1].start_line == prev):
            return False
        text = self.lines[prev].line.text
        before = self.lines[prev - 1].line.text if prev > 0 else ""
        # The intro must begin its own paragraph; "...information which:" wrapped from the
        # middle of a list item is not an intro (C018 definition (xi)).
        opens_paragraph = self._gap_before(prev) or before.endswith((".", ":", ";"))
        return opens_paragraph and text.endswith((":", "."))

    def _try_marker(self, m: Marker, i: int, bold: bool) -> bool:
        if m.style in ("decimal", "section"):
            if i in self.accepted:
                self._open_decimal(m, i, bold)
                return True
            # "1." / "2." items under a decimal clause (8.5 Rebates) are a list, not sections.
            if m.style == "decimal" and len(m.decimal) == 1 and not m.letters and self.stack:
                item = Marker("num_dot", m.written, m.rest, ordinal=m.decimal[0], label=m.label)
                return self._open_list(item, i, bold)
            return False
        if m.style == "article":
            return i in self.accepted and self._open_article(m, i, bold)
        if m.style == "roman_section":
            if i in self.accepted:
                return self._open_article(m, i, bold)
            m = Marker("upper_roman_dot", m.written, m.rest, ordinal=m.ordinal, label=m.label)
        return self._open_list(m, i, bold)

    def _group_heading(self, i: int, text: str, bold: bool) -> bool:
        """An unnumbered heading ("Dispute Resolution") right before a numbered section."""
        nxt = i + 1
        starts_section = nxt in self.exhibits or (
            nxt in self.accepted and self.markers[nxt].style in _SECTION_STYLES
        )
        return starts_section and self._gap_before(i) and _is_heading_line(text, bold)

    def _plain_line(self, i: int, text: str, bold: bool) -> None:
        if not self.nodes:
            self._new_paragraph(i, text if _is_heading_line(text, bold) else None)
            return
        if self.numbered_in_branch:
            if self._group_heading(i, text, bold):
                self.stack.clear()
                self._new_paragraph(i, text)
            return  # otherwise a continuation of the current numbered clause
        if (
            self.branch is not None
            and self.branch == len(self.nodes) - 1
            and not self._gap_before(i)
        ):
            return  # exhibit preamble text stays with the exhibit node
        if _is_heading_line(text, bold) and self._gap_before(i):
            self._new_paragraph(i, text)
        elif self._gap_before(i):
            self._new_paragraph(i, None)

    # output

    def clauses(self) -> list[Clause]:
        out: list[Clause] = []
        ids: list[str] = []
        levels: list[int] = []
        labels: list[list[str]] = []
        for idx, node in enumerate(self.nodes):
            if node.key is None:
                self.para_count += 1
                cid = paragraph_clause_id(self.contract_id, self.para_count)
            else:
                cid = numbered_clause_id(self.contract_id, node.key)
            ids.append(cid)
            parent = node.parent
            level = levels[parent] + 1 if parent is not None else 1
            levels.append(level)
            label = " ".join(p for p in (node.number, node.heading) if p)
            path = (labels[parent] if parent is not None else []) + ([label] if label else [])
            labels.append(path)

            end_line = (
                self.nodes[idx + 1].start_line - 1
                if idx + 1 < len(self.nodes)
                else len(self.lines) - 1
            )
            first, last = self.lines[node.start_line], self.lines[end_line]
            text = "\n".join(pl.line.text for pl in self.lines[node.start_line : end_line + 1])
            out.append(
                Clause(
                    clause_id=cid,
                    document_id=f"{self.contract_id}:base",
                    contract_id=self.contract_id,
                    number=node.number,
                    heading=node.heading,
                    heading_path=path,
                    parent_id=ids[parent] if parent is not None else None,
                    level=level,
                    text=text,
                    page_start=first.line.page,
                    page_end=last.line.page,
                    char_start=first.char_start,
                    char_end=last.char_end,
                    is_redacted=bool(REDACTION_RE.search(text)),
                    node_type=(
                        "table"
                        if node.style == "table"
                        else "paragraph"
                        if node.key is None
                        else "clause"
                    ),
                )
            )
        return out


def build_clause_tree(contract_id: str, content: ExtractedText) -> ParseResult:
    builder = _Builder(contract_id, content.lines)
    builder.run()
    clauses = builder.clauses()
    for c in clauses:
        if content.text[c.char_start : c.char_end] != c.text:
            raise AssertionError(f"{c.clause_id} text does not match its char span")
    return ParseResult(clauses=clauses, styles=builder.styles, warnings=builder.warnings)
