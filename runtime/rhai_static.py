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
    """Levels per function as SolidCraft's parser counts them: three per control block, two per call or collection, one per operator.

    Calibrated on readers it built (15 at most) and one it refused (17, in misumi.sfa.stepped-shaft); its own limit is 16.
    """
    clean = _strip(source)
    results = []
    for match in re.finditer(r'\bfn\s+(\w+)\s*\([^)]*\)\s*\{', clean):
        stack, chain, deepest, at = [], 0, 0, match.end()-1
        for token in re.finditer(r'&&|\|\||[=!<>]=|<<|>>|\*\*|[+*/%&|^-]=|=|\belse\b|[()\[\]{};,+*/%<>!&|^-]', clean[at:]):
            text = token.group()
            if text in '([{':
                block = text == '{' and clean[at+token.start()-1] != '#'
                stack.append((0, 3) if block else (chain, 2))
                chain = 0
            elif text in ')]}':
                chain = stack.pop()[0]
                if text == '}': chain = 0
                if not stack: break
            elif text in ';,': chain = 0
            else: chain += 1
            deepest = max(deepest, sum(kept+cost for kept, cost in stack) + chain)
        results.append((match[1], deepest, NESTING_LIMIT))
    return results


NESTING_LIMIT = 16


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
