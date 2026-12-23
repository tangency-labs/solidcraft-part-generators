"""Conservative offline package-reader guard; CI remains the parser authority.

Derived from the guideway reader_depth guard. The repository budgets (12 at
script scope, 14 in functions) are deliberately stricter than newer SolidCraft
profiles. This is a static budget, not a Rhai compiler or a type checker.
"""
import re



def measure(source):
    return _measure(_strip(source))


def _measure(source):
    """Include control bodies, calls, collections, binary chains and else chains.

    Two levels per delimiter plus a two-level expression allowance. Operators
    accumulate until a statement or sibling argument ends; enclosing expression
    costs are retained. Control bodies start fresh statement chains, while map
    literals retain the enclosing expression cost. This is a budget, not a reimplementation of Rhai's parser.
    """
    stack = []
    chain = 0
    maximum = 0
    for match in re.finditer(r'&&|\|\||==|!=|<=|>=|<<|>>|\*\*|[+*/%&|^-]=|\belse\b|[()\[\]{};, +*/%<>!&|^-]', source):
        token = match.group()
        if token.isspace() or token.endswith('=') and token not in ('==', '!=', '<=', '>='):
            continue
        if token in ('(', '[', '{'):
            is_block = token == '{' and source[max(0, match.start()-1):match.start()] != '#'
            stack.append(0 if is_block else chain)
            chain = 0
        elif token in (')', ']', '}'):
            chain = stack.pop() if stack else 0
            if token == '}':
                chain = 0
        elif token in (';', ','):
            chain = 0
        else:
            chain += 1
        maximum = max(maximum, 2 + 2*len(stack) + sum(stack) + chain)
    return maximum


def report(directory):
    results = []
    for path in sorted(directory.glob('parametric/*/generator.rhai')):
        depth = measure(path.read_text())
        results.append((path.parent.name, depth))
    return results


def budgets(source):
    """Measure function bodies separately from expressions at script scope.

    Scan balanced braces after stripping comments and strings, so map literals
    and braces in error messages cannot prematurely end a function.
    """
    clean = _strip(source)
    top = list(clean)
    functions = []
    for match in re.finditer(r'\bfn\s+(\w+)\s*\([^)]*\)\s*\{', clean):
        start = match.end()-1
        depth = 1
        end = start+1
        while end < len(clean) and depth:
            if clean[end] == '{': depth += 1
            elif clean[end] == '}': depth -= 1
            end += 1
        if depth:
            raise ValueError('Unbalanced function body: '+match[1])
        functions.append((match[1], _measure(clean[start:end])))
        top[match.start():end] = ' '*(end-match.start())
    return [('top level', _measure(''.join(top)), 12)] + [
        (name, depth, 14) for name, depth in functions]


def nesting(source):
    """The deepest parser level of each function, counted as Rhai's parser counts it (SolidCraft's limit in a function is 16).

    Mirrors the level_up() calls of rhai's parser.rs: blocks, `return`, `let`, each `.` of a chain (the arguments of
    a method sit one level under its receiver), call and array arguments, and each further operator of a chain.
    """
    return [(name, depth, NESTING_LIMIT) for name, depth in _Levels(source).functions()]


NESTING_LIMIT = 16

_TOKEN = re.compile(r"""(?P<skip>\s+|//[^\n]*)|(?P<comment>/\*)|(?P<str>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')"""
                    r"""|(?P<tick>`)|(?P<num>\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?)|(?P<name>[A-Za-z_]\w*)"""
                    r"""|(?P<op>\*\*=|<<=|>>=|\?\?|\.\.=|\.\.|\?\.|::|&&|\|\||[=!<>]=|<<|>>|\*\*|=>|#\{|[+*/%&|^-]=|[-+*/%&|^!<>=.,;:(){}\[\]])""")
_PRECEDENCE = {"||": 30, "|": 30, "^": 30, "&&": 60, "&": 60, "==": 90, "!=": 90, "in": 110, "<": 130, "<=": 130,
               ">": 130, ">=": 130, "??": 135, "..": 140, "..=": 140, "+": 150, "-": 150, "*": 180, "/": 180,
               "%": 180, "**": 190, "<<": 210, ">>": 210}
_ASSIGN = {"=", "+=", "-=", "*=", "/=", "%=", "**=", "<<=", ">>=", "&=", "|=", "^="}


def _tokens(source):
    """(kind, text) pairs; a template string is ("tick", [tokens of each ${...} part])."""
    def scan(i, inner):
        out, braces = [], 0
        while i < len(source):
            found = _TOKEN.match(source, i)
            if not found:
                raise ValueError(f"line {source.count(chr(10), 0, i) + 1}: unreadable character {source[i]!r}")
            kind, text, i = found.lastgroup, found.group(), found.end()
            if kind == "comment":
                open_comments = 1
                while i < len(source) and open_comments:
                    step = 2 if source[i:i+2] in ("/*", "*/") else 1
                    open_comments += {"/*": 1, "*/": -1}.get(source[i:i+2], 0)
                    i += step
            elif kind == "tick":
                parts = []
                while i < len(source) and source[i] != "`":
                    if source.startswith("${", i):
                        part, i = scan(i + 2, True)
                        parts.append(part)
                    else:
                        i += 2 if source[i] == "\\" else 1
                out.append(("tick", parts))
                i += 1
            elif kind != "skip":
                if inner and text == "}" and not braces:
                    return out, i
                braces += 1 if text in ("{", "#{") else -1 if text == "}" else 0
                out.append((kind, text))
        return out, i

    return scan(0, False)[0]


class _Levels:
    def __init__(self, source):
        self.tokens, self.at, self.deepest, self.found = _tokens(source), 0, 0, []

    def peek(self):
        return self.tokens[self.at][1] if self.at < len(self.tokens) else None

    def take(self, *expected):
        if self.at >= len(self.tokens):
            raise ValueError("Unbalanced script: it ends inside a statement")
        kind, text = self.tokens[self.at]
        self.at += 1
        if expected and text not in expected:
            raise ValueError(f"expected {' or '.join(expected)}, found {text!r}")
        return kind, text

    def skip(self, text):
        if self.peek() == text:
            self.at += 1
            return True
        return False

    def up(self, level):
        self.deepest = max(self.deepest, level + 1)
        return level + 1

    def functions(self):
        while self.at < len(self.tokens):
            self.statement(0)
        return self.found

    def block(self, level):
        level = self.up(level)
        self.take("{")
        while not self.skip("}"):
            self.statement(level)

    def condition_block(self, level):
        level = self.up(level)
        self.expression(level)
        self.block(level)
        return level

    def statement(self, level):
        word = self.peek()
        if self.skip(";"):
            return
        if word in ("fn", "private"):
            self.skip("private")
            self.take("fn")
            name = self.take()[1]
            while self.take()[1] != "{":
                pass
            self.at -= 1
            outer, self.deepest = self.deepest, 0
            self.block(self.up(0))
            self.found.append((name, self.deepest))
            self.deepest = outer
            return
        if word == "{":
            self.block(self.up(level))
        elif word == "if":
            self.take()
            self.if_rest(self.up(level))
        elif word == "while":
            self.take()
            self.condition_block(self.up(level))
        elif word == "loop":
            self.take()
            self.block(self.up(self.up(level)))
        elif word == "for":
            self.take()
            level = self.up(self.up(level))
            while self.take()[1] != "in":
                pass
            self.expression(level)
            self.block(level)
        elif word == "switch":
            self.take()
            self.switch_rest(self.up(level))
        elif word in ("let", "const"):
            self.take()
            level = self.up(level)
            self.take()
            if self.skip("="):
                self.expression(self.up(level))
        elif word in ("return", "throw", "break", "continue"):
            self.take()
            if self.peek() not in (";", "}", None):
                self.expression(self.up(level))
        else:
            level = self.up(level)
            self.expression(level)
            if self.peek() in _ASSIGN:
                self.take()
                self.expression(level)
        self.skip(";")

    def if_rest(self, level):
        level = self.condition_block(level)
        if self.skip("else"):
            if self.skip("if"):
                self.if_rest(level)
            else:
                self.block(level)

    def switch_rest(self, level):
        level = self.up(level)
        self.expression(level)
        self.take("{")
        while not self.skip("}"):
            while True:
                self.expression(self.up(level))
                if not self.skip("|"):
                    break
            if self.skip("if"):
                self.expression(self.up(level))
            self.take("=>")
            self.statement(self.up(level))
            self.skip(",")

    def expression(self, level):
        level = self.up(level)
        self.unary(level)
        self.binary(level, 0)

    def binary(self, level, parent):
        while True:
            word = self.peek()
            precedence = _PRECEDENCE.get(word, 0)
            if not precedence or precedence < parent or (precedence == parent and word != "**"):
                return
            self.take()
            self.unary(level)
            following = _PRECEDENCE.get(self.peek(), 0)
            if following > precedence or (following == precedence and word == "**"):
                self.binary(self.up(level), precedence)
            level = self.up(level)

    def unary(self, level):
        if self.peek() in ("-", "+", "!"):
            self.take()
            self.unary(self.up(level))
        else:
            self.primary(level)

    def items(self, level, closer):
        while not self.skip(closer):
            self.expression(level)
            self.skip(",")

    def primary(self, level):
        kind, word = self.take()
        if word == "(":
            if not self.skip(")"):
                self.expression(self.up(level))
                self.take(")")
        elif word == "[":
            inner = self.up(level)
            while not self.skip("]"):
                self.expression(self.up(inner))
                self.skip(",")
        elif word == "#{":
            inner = self.up(level)
            while not self.skip("}"):
                self.take()
                self.take(":")
                self.expression(self.up(inner))
                self.skip(",")
        elif word == "if":
            self.if_rest(self.up(level))
        elif word == "switch":
            self.switch_rest(self.up(level))
        elif word == "|":
            while self.take()[1] != "|":
                pass
            self.statement(self.up(level))
        elif word == "||":
            self.statement(self.up(level))
        elif word == "{":
            self.at -= 1
            self.block(self.up(level))
        elif kind == "tick":
            inner = self.up(level)
            for part in word:
                outer = self.tokens, self.at
                self.tokens, self.at = part, 0
                block = self.up(inner)
                while self.at < len(self.tokens):
                    self.statement(block)
                self.tokens, self.at = outer
        self.postfix(level)

    def postfix(self, level):
        while True:
            word = self.peek()
            if word == "!" and self.at + 1 < len(self.tokens) and self.tokens[self.at+1][1] == "(":
                self.take()
            elif word == "(":
                self.take()
                if not self.skip(")"):
                    inner = self.up(level)
                    self.items(inner, ")")
            elif word == "[":
                self.take()
                self.expression(self.up(self.up(level)))
                self.take("]")
            elif word in (".", "?."):
                self.take()
                self.primary(self.up(level))
            elif word == "::":
                self.take()
                self.take()
            else:
                return


MUTATORS = {"trim", "make_upper", "pad", "truncate", "crop", "remove", "clear", "replace"}


def _strip(source):
    """Blank comments and literals without moving source positions.

    Interpolated template expressions remain visible to both rules. Nested block
    comments and escaped quotes must not introduce fake delimiters or methods.
    """
    out = list(source)

    def blank(a, b):
        for j in range(a, b):
            if source[j] != "\n":
                out[j] = " "

    def scan(i, interpolation=False):
        braces = 0
        while i < len(source):
            start = i
            if source.startswith("//", i):
                i = source.find("\n", i)
                if i < 0:
                    i = len(source)
                blank(start, i)
            elif source.startswith("/*", i):
                i += 2
                nesting = 1
                while i < len(source) and nesting:
                    if source.startswith("/*", i):
                        nesting += 1
                        i += 2
                    elif source.startswith("*/", i):
                        nesting -= 1
                        i += 2
                    else:
                        i += 1
                blank(start, i)
            elif source[i] in ('"', "'", "`"):
                quote = source[i]
                i += 1
                blank(start, i)
                while i < len(source):
                    start = i
                    if source[i] == "\\":
                        i = min(i + 2, len(source))
                    elif source[i] == quote:
                        blank(i, i + 1)
                        i += 1
                        break
                    elif quote == "`" and source.startswith("${", i):
                        blank(i, i + 1)  # retain braces around the expression
                        i = scan(i + 2, True)
                        continue
                    else:
                        i += 1
                    blank(start, i)
            elif interpolation and source[i] == "}" and braces == 0:
                return i + 1
            else:
                if source[i] == "{":
                    braces += 1
                elif source[i] == "}":
                    braces -= 1
                i += 1
        return i

    scan(0)
    return "".join(out)


def mutation_errors(source):
    """In-place string methods return unit; allow only a standalone statement.

    This intentionally checks method names conservatively, without inferring
    receiver types (clear/remove/replace also exist on other Rhai values).
    """
    clean = _strip(source)
    tokens = list(re.finditer(r"[A-Za-z_][A-Za-z_0-9]*|[^\s]", clean))
    errors = []
    for i, token in enumerate(tokens):
        name = token.group()
        if name not in MUTATORS or i < 2 or tokens[i-1].group() != ".":
            continue
        if i + 1 == len(tokens) or tokens[i+1].group() != "(":
            continue
        end, depth = i + 2, 1
        while end < len(tokens) and depth:
            depth += (tokens[end].group() == "(") - (tokens[end].group() == ")")
            end += 1
        # Only a simple variable/property receiver at a statement boundary is
        # accepted. A call, operator, assignment or enclosing argument uses unit.
        start = i - 2
        while start >= 2 and tokens[start-1].group() == ".":
            start -= 2
        receiver = tokens[start].group()
        before = tokens[start-1].group() if start else ";"
        after = tokens[end].group() if end < len(tokens) else "EOF"
        if (depth or not re.fullmatch(r"[A-Za-z_]\w*", receiver)
                or before not in (";", "{", "}") or after != ";"):
            line = source.count("\n", 0, token.start()) + 1
            errors.append(f"line {line}: {name} returns (); use a standalone mutation statement")
    return errors


REFUSAL_KINDS = ("invalid", "not_modelled")     # SolidCraft's two kinds for refuse(kind, message)


def refusal_errors(source):
    """Literal refuse() kinds that SolidCraft does not know: the script would fail in place of refusing the code."""
    clean = re.sub(r"//[^\n]*", lambda m: " " * len(m[0]), source)
    return [f"line {source.count(chr(10), 0, m.start()) + 1}: refuse() takes {' or '.join(REFUSAL_KINDS)}, not {m[1]!r}"
            for m in re.finditer(r'\brefuse\(\s*"([^"]*)"', clean) if m[1] not in REFUSAL_KINDS]


def check(source):
    """Return lint diagnostics; the SolidCraft compiler remains authoritative."""
    try:
        errors = [f"{name}: expression depth {depth} exceeds {limit}"
                  for name, depth, limit in budgets(source) if depth > limit]
        errors += [f"{name}: nesting {depth} exceeds the parser's {limit}; flatten the blocks"
                   for name, depth, limit in nesting(source) if depth > limit]
    except ValueError as error:
        errors = [str(error)]
    return errors + mutation_errors(source) + refusal_errors(source)
