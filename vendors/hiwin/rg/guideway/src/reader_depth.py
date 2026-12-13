"""Conservative offline package-reader guard; CI remains the parser authority."""
import re
from runtime.rhai_depth import _strip


def measure(source):
    """Include control bodies, calls, collections, binary chains and else chains.

    Two levels per delimiter plus a two-level expression allowance. Operators
    accumulate until a statement or sibling argument ends; enclosing costs are
    retained. This is a budget, not a reimplementation of Rhai's parser.
    """
    stack = []
    chain = 0
    maximum = 0
    for match in re.finditer(r'&&|\|\||==|!=|<=|>=|\+=|-=|\belse\b|[()\[\]{};, +*/%<>!-]', _strip(source)):
        token = match.group()
        if token.isspace() or token in ('+=', '-='):
            continue
        if token in ('(', '[', '{'):
            stack.append(chain)
            chain = 0
        elif token in (')', ']', '}'):
            chain = stack.pop() if stack else 0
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
