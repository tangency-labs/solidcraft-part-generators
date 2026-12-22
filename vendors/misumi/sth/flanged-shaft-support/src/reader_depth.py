"""Conservative offline nesting audit; actual parser acceptance requires CI."""
import re

TOKEN = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\bfn\b|[\w]+|==|!=|<=|>=|&&|\|\||[{}()[\],;:+*/%<>-]')


def violations(source):
    """Count enclosing blocks, calls, literals and binary chains per expression.

    Function bodies allow 14 levels, top-level expressions 12. Each open
    delimiter preserves the outer chain; arguments start a fresh chain.
    Strings and comments cannot add nesting. This intentionally overcounts
    precedence chains rather than accepting a reader near the parser limit.
    """
    stack = []
    chain = 0
    pending_fn = False
    function_depth = None
    errors = []
    for match in TOKEN.finditer(source):
        token = match.group()
        if token.startswith(('//', '/*', '"')):
            continue
        if token == 'fn':
            pending_fn = True
        elif token in ('(', '[', '{'):
            stack.append(chain)
            chain = 0
            if token == '{' and pending_fn:
                function_depth = len(stack)
                pending_fn = False
        elif token in (')', ']', '}'):
            chain = stack.pop() if stack else 0
            if function_depth is not None and len(stack) < function_depth:
                function_depth = None
        elif token in (',', ';', ':'):
            chain = 0
        elif token in ('+', '-', '*', '/', '%', '==', '!=', '<=', '>=', '&&', '||', '<', '>'):
            chain += 1
        depth = len(stack) + sum(stack) + chain
        limit = 14 if function_depth is not None else 12
        if depth > limit:
            errors.append((source.count('\n', 0, match.start()) + 1, depth, limit))
    return sorted(set(errors))
