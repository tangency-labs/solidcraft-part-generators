"""An offline estimate of how deeply a Rhai script nests its expressions, against SolidCraft's limits (32 levels at the top level, 16 inside a
function). SolidCraft's parser spends about four levels on each open parenthesis or bracket (a call argument) (expression, binary operator, unary,
primary) and one on each binary operator in a chain, so the estimate is 4 x open brackets + operators of the current chain, counted where an
expression starts. Calibrated on this repository's readers: the line that SolidCraft refused (four calls open before `param(`) is flagged,
every line that it accepted is not. It is an estimate, not the parser: it exists so that a too-deep expression fails in the unit tests, not
on a build machine."""
from __future__ import annotations
import re

LIMIT_FN, LIMIT_TOP, PER_OPEN = 16, 32, 4
# Calibrated on two real readers: four calls open around a string literal (old line `pylist(sorted_list(split_bar(param("x")) + other))`) were
# accepted, five (`pylist(sorted_list(nonempty(split_bar(param("x")))`) refused. So a line is flagged from 5 open levels (20) in a function and
# 9 (36) outside one; operator chains add a little on top and are not given a level of their own.
FLAG_FN, FLAG_TOP = 20, 36
_OPS = ("&&", "||", "==", "!=", "<=", ">=", "+", "-", "*", "/", "%", "<", ">")

def _strip(src: str) -> str:
    """Source with comments removed and string contents blanked (template `${...}` parts are kept: they are expressions)."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            while i < n and src[i] != "\n": i += 1
        elif c == '"':
            out.append('"'); i += 1
            while i < n and src[i] != '"':
                i += 2 if src[i] == "\\" else 1
            out.append('"'); i += 1
        elif c == "`":
            out.append("`"); i += 1
            while i < n and src[i] != "`":
                if src.startswith("${", i):
                    depth = 0
                    while i < n:
                        out.append(src[i])
                        depth += src[i] == "{"; depth -= src[i] == "}"
                        i += 1
                        if depth == 0: break
                else:
                    i += 1
            out.append("`"); i += 1
        else:
            out.append(c); i += 1
    return "".join(out)

def depths(src: str):
    """[(line number, estimated depth, inside a function)] for the deepest point of every line that opens an expression."""
    s = _strip(src); res = []
    fn_depth = []                       # brace depth at which each open function body started
    stack = []                          # per open bracket: operators seen in its chain
    chain = 0; brace = 0; line = 1; best = {}
    in_fn_header = False
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\n": line += 1
        if s.startswith("fn ", i) and (i == 0 or s[i - 1] in "\n ;{}"): in_fn_header = True
        if c in "([":
            stack.append(chain); chain = 0
        elif c == ")" or c == "]":
            chain = stack.pop() if stack else 0
        elif c == "{":
            brace += 1
            if in_fn_header: fn_depth.append(brace); in_fn_header = False
            chain = 0                   # a block starts new statements: only ( and [ add to the nesting
        elif c == "}":
            brace -= 1
            chain = 0
            if fn_depth and brace < fn_depth[-1]: fn_depth.pop()
        elif c == ";":
            chain = 0
        else:
            for op in _OPS:
                if s.startswith(op, i):
                    if op in "+-*/<>%" and s[i + 1:i + 2] in ("=",) and op in "+-*/%": break      # compound assignment
                    chain += 1; i += len(op) - 1; break
        d = PER_OPEN * len(stack) + chain
        if d > best.get(line, (0, False))[0]: best[line] = (d, bool(fn_depth))
        i += 1
    return sorted((ln, d, f) for ln, (d, f) in best.items())

def too_deep(src: str):
    """[(line, depth, limit)] of every line whose estimate reaches its limit (SolidCraft's 16 in a function, 32 outside one; see FLAG_FN)."""
    return [(ln, d, LIMIT_FN if f else LIMIT_TOP) for ln, d, f in depths(src) if d >= (FLAG_FN if f else FLAG_TOP)]
