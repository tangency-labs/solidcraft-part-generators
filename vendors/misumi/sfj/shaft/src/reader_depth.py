"""Conservative offline package-reader guard; CI remains the parser authority."""
import re
from runtime.rhai_depth import _strip


def measure(source):
    """Include control bodies, calls, collections, binary chains and else chains.

    Two levels per delimiter plus a two-level expression allowance. Operators
    accumulate until a statement or sibling argument ends; enclosing costs are
    retained. This is a budget, not a reimplementation of Rhai's parser.
    """
    clean = _strip(source)
    stack = []
    chain = 0
    maximum = 0
    for match in re.finditer(r'&&|\|\||==|!=|<=|>=|\+=|-=|\belse\b|[()\[\]{};, +*/%<>!-]', clean):
        token = match.group()
        if token.isspace() or token in ('+=', '-='):
            continue
        if token in ('(', '[', '{'):
            stack.append(chain)
            chain = 0
        elif token in (')', ']', '}'):
            chain = stack.pop() if stack else 0
            if token == "}":
                chain = 0
        elif token in (';', ','):
            chain = 0
        else:
            chain += 1
        maximum = max(maximum, 2 + 2*len(stack) + sum(stack) + chain)
    # A completed call followed by a method call still encloses the receiver
    # expression in Rhai. Delimiters alone treat these as sibling calls and
    # miss arbitrarily long chains. Charge every link in a statement, including
    # links separated by newlines; semicolons end the expression.
    receiver_cost = max((2 * len(re.findall(r"[)\]]\s*\.", statement))
                         for statement in clean.split(';')), default=0)
    return maximum + receiver_cost + 2 * len(re.findall(r"\belse\s+if\b", clean))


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
        functions.append((match[1], measure(clean[start:end])))
        top[match.start():end] = ' '*(end-match.start())
    return [('top level', measure(''.join(top)), 12)] + [
        (name, depth, 14) for name, depth in functions]


if __name__ == '__main__':
    from pathlib import Path
    import sys
    directory = Path(__file__).resolve().parents[1]
    failed = False
    for path in sorted(directory.glob('parametric/*/generator.rhai')):
        results = budgets(path.read_text())
        print(path.parent.name, 'max', max(depth for _, depth, _ in results))
        for name, depth, limit in results:
            if depth > 10:
                print(f'  {name}: {depth} exceeds 10')
                failed = True
    sys.exit(int(failed))
