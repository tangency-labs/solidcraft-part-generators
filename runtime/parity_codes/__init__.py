"""Per-generator code makers for tools/parity: runtime/parity_codes/<generator id, dots and dashes as underscores>.py with

    codes(gen, n) -> [(code, kind)]   kind is "valid" (valid by construction from the generator's data/*.csv) or "candidate" (boundary/alteration probes that may be refused), or "invalid"
                                      (a targeted refusal: say which rule it breaks, e.g. "invalid: bad step")
    expected(part) -> {"configuration": row, "parameters": {name: value}, "properties": {name: value}}
                                      the checker's reading of a code, in the shape SolidCraft's generator.parse returns
                                      (only the keys given are compared)

A generator without a module here cannot be checked for parity yet: add one (it reads the generator's own data/*.csv, never
its design's tables, as the checker does).
"""
