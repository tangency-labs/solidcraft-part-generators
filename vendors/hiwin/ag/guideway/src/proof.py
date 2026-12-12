"""No verified vector clips yet; refuse rather than compare unlike sections."""
DRAWINGS = {}
def drawing(code):
    raise ValueError('GAP: p.210 vector clips, stroke widths and two-axis scales have not been verified')
def notes(code, section, drawing):
    return ['GAP: no drawing match claimed; x/y scale ratio is unmeasured.',
            'No drawn-only values have been inferred or back-solved.',
            'CONFLICT: p.209 AG30 1640/2040 mm entries exceed printed 1200 mm maximum.',
            'Mass and density are not published in the supplied chapter.']
