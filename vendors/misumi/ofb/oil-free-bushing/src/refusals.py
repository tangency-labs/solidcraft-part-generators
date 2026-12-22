"""US ordering-code exclusions, independently of any future design reader.

This module does not claim that an unprefixed code is sold. A resolved product
URL establishes a counterpart only for the exact code recorded in the lookup.
"""
import csv
from pathlib import Path
import re

DATA = Path(__file__).resolve().parent.parent / 'data'
with (DATA / 'refusals.csv').open(newline='') as stream:
    COUNTERPARTS = {row['code']: row['us_code'] for row in csv.DictReader(stream)}


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


def refuse_economy(code):
    """Reject all Economy prefixes, including codes absent from the lookup.

    Return normally for other inputs: their catalogue validation is a separate
    operation. Never infer US availability by stripping a prefix.
    """
    normal = code.strip().upper()
    if re.match(r'^[EC]-', normal):
        message = 'not sold on MISUMI US (2019 US catalog)'
        counterpart = COUNTERPARTS.get(normal)
        if counterpart:
            message += '; US standard code: ' + counterpart
        raise ValueError(message)
