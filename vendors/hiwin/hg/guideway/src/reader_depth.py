"""Conservative nesting budget for the HG reader, without a Rhai dependency.

This is a guardrail, not a replacement for the SolidCraft parser. Charge four
levels per control-flow body (control expression, statement block, expression),
four per call/group, array literal or index expression, two per function body,
one per map, and reject else-if chains: Rhai nests their implicit
else bodies even when the source looks flat. Strings and comments are opaque.
"""
import re

TOKENS = re.compile(r'&&|\|\||==|!=|<=|>=|\+=|-=|//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\b\w+\b|[^\s]')


def depths(source):
    """Return (line, conservative depth) per token; functions start fresh."""
    stack = []
    result = []
    control = False
    function = False
    previous = ''
    chain = 0
    pairs = {')': '(', ']': '[', '}': '{'}
    for match in TOKENS.finditer(source):
        token = match.group()
        if token.startswith(('//', '/*')):
            continue
        line = source.count('\n', 0, match.start()) + 1
        if previous == 'else' and token == 'if':
            raise ValueError(f'line {line}: flatten else-if chains into early returns or helpers')
        if token == 'fn':
            function = True
        if token in ('if', 'else', 'for', 'while', 'loop', 'switch'):
            control = True
        if token in ('(', '[', '{'):
            weight = 4 if token in ('(', '[') else 1
            if token == '{':
                if control:
                    weight = 4
                elif function:
                    weight = 2
                    function = False
            stack.append((token, weight))
            if token == '{':
                control = False
        if token in (';', ',', '=', '{', '}'):
            chain = 0
        if token in ('+', '-', '*', '/', '%', '&&', '||', '==', '!=', '<', '>', '<=', '>='):
            chain += 1
        result.append((line, sum(weight for _, weight in stack) + chain))
        if token in pairs:
            if not stack or stack[-1][0] != pairs[token]:
                raise ValueError(f'line {line}: unbalanced delimiter {token}')
            stack.pop()
        previous = token
    if stack:
        raise ValueError('unclosed delimiters')
    return result
