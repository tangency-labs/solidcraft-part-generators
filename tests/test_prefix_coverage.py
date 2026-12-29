"""Every discovery prefix for a drawn type needs a valid checker example."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from runtime import fieldtemplate, model, registry
from runtime.table import read_csv


def normalize(code):
    return ''.join(c for c in code.upper() if c not in fieldtemplate.SEPARATORS)


def missing_prefixes(prefixes, codes):
    valid = [normalize(c.code) for c in codes if c.valid]
    return sorted(p for p in prefixes if not any(c.startswith(normalize(p)) for c in valid))


def drawn_prefixes(generator, prefixes):
    if generator.id == 'skf.hk.needle-bearing':
        # BK is described, but table 7.2 supplies no offered closed-end cup sizes.
        return prefixes - {'BK'}
    if generator.id == 'misumi.se.cable-carrier':
        # SE200F to SZ300F are read only to be refused: two of their bracket holes have no printed places.
        return prefixes - set(generator.module('catalogue').NOT_MADE)
    if generator.id == 'misumi.hfs.extrusion':
        # types.csv lists drawn types; fixed.csv lists their sold K variants; not_sold.csv names the (type, size) pairs refused.
        refused = {(r['type'], r['size']) for r in read_csv(generator.dir / 'data/not_sold.csv')}

        def sold(row):
            return any((row['type'], p) not in refused for p in row['profiles'].split('|'))
        types = {r['type'] for r in read_csv(generator.dir / 'data/types.csv') if sold(r)}
        types |= {'K' + r['type'] for r in read_csv(generator.dir / 'data/fixed.csv') if sold(r)}
        return prefixes & types
    if generator.id == 'hiwin.ag.guideway':
        # AG20C has no dimension row in catalog p.210 and the reader refuses it.
        return prefixes - {'AG20C'}
    if generator.id == 'hiwin.dfsv.ball-screw':
        # R and 1R are read only so that they reach their refusal, which names the 2R code: DFSV screws have two thread starts.
        return prefixes - {'R', '1R'}
    if generator.id == 'misumi.lb.linear-bushing':
        # Economy (E-, C-) and the pending US types are claimed only so that they reach an explicit
        # refusal; the reader rejects them as not modeled, so they have no valid example.
        return {p for p in prefixes if not p.startswith('C-')} - {'E'} - set(generator.module('bushing').UNMODELLED)
    if generator.id == 'misumi.hblbs.bracket':
        # HBLTBBN20 is read only so that it reaches its refusal: the two views of the page disagree about its boss.
        return prefixes - {'HBLTBBN20'}
    if generator.id == 'misumi.hnt.nut':
        # Printed types whose nut or stopper is not drawn: claimed so that they reach their "not modeled" refusal.
        return {p for p in prefixes if not p.removeprefix('PACK').lstrip('-').startswith(('HNTTV', 'HNTTSN', 'SHNST', 'HNST5'))}
    if generator.id == 'misumi.sth.flanged-shaft-support':
        # Economy codes and the printed types that are not modeled are read only so that they reach their refusal.
        return {p for p in prefixes if p in generator.module('support').MODELED}
    if generator.id == 'misumi.ckz.caster':
        # CLTUN and CLTUNS are read only so that they reach their "not modeled" refusal.
        return prefixes - set(generator.module('catalogue').NOT_MODELED)
    if generator.id == 'misumi.afbd.idler':
        # The resin idlers are read only so that they reach their "not modeled" refusal.
        return prefixes - set(generator.module('catalogue').NOT_MODELED)

    if generator.id == 'misumi.bng.bearing-nut':
        # The hexagonal clamping screw nuts of the page are read only so that they reach their "not modeled" refusal.
        return prefixes - set(generator.module('catalogue').NOT_MODELED)

    if generator.id == 'misumi.mts.lead-screw':
        # Types without A or B and types the page does not offer are read only so that they reach their refusal, which names the right type.
        return prefixes - set(generator.module('catalogue').OTHER_TYPES)

    if generator.id in ('misumi.sselb.miniature-guide', 'misumi.sseb.miniature-guide'):
        # The carbon steel and the plated types are read only so that they reach their refusal, which names the stainless steel code.
        return prefixes - set(generator.module('catalogue').NOT_MODELED)
    if generator.id == 'misumi.hptss.sheet-bracket':
        # Part numbers with a size the page does not print, and stainless forms it does not list, are read only so that they reach their refusal.
        return prefixes - set(generator.module('catalogue').REFUSED)

    if generator.id == 'misumi.hblss.bracket':
        # HBLSP5 and the black HBLSTB5, which the page does not print, are read only so that they reach their refusal.
        return prefixes & {row['stem'] for row in generator.module('catalogue').TYPES.values()}

    if generator.id == 'misumi.hblfsn5.tabbed-bracket':
    if generator.id == 'misumi.hblfsr6.tabbed-bracket':
        # The printed types that are not made are read only so that they reach their refusal, which gives the reason.
        return prefixes - set(generator.module('catalogue').NOT_MADE)
    if generator.id == 'misumi.hblts845.extruded-bracket':
        # The other brackets of the same spread are read only so that they reach their "does not make it" refusal.
        return prefixes - {row['stem'] for row in generator.module('catalogue').NOT_MADE.values()}
    if generator.id == 'misumi.hblss6.bracket':
        # Two names the pages print without a bracket, or not at all, are read only so that they reach their refusal, which names the right one.
        return prefixes - set(generator.module('catalogue').NOT_OFFERED)

    if generator.id == 'misumi.hblcs.frame-bracket':
        # The corner bracket sets of the same pages are read only so that they reach their "is not made" refusal.
        return prefixes - {key[:-1] for key in generator.module('catalogue').NOT_MADE}

    if generator.id == 'misumi.cpf.set-screw-coupling':
        # The jaw and spider couplings of the facing page are read only so that they reach their "not modeled" refusal.
        return prefixes - set(generator.module('catalogue').NOT_MODELED)
    if generator.id == 'misumi.mbwac.round-belt-pulley':
        # MBWA and MBXA stand only in an alteration example and are read only so that they reach their refusal, which names the listed type.
        return prefixes - set(generator.module('catalogue').NOT_OFFERED)
    if generator.id == 'misumi.grr.l-gib':
        # The gib with an oil groove is read only so that it reaches its refusal, which names the gib without the groove.
        return prefixes - set(generator.module('catalogue').NOT_MODELED)
    if generator.id == 'misumi.wgh.work-guide':
        # The angle type WGN of the facing page is read only so that it reaches its refusal, which says what the page does not print.
        return prefixes - set(generator.module('catalogue').NOT_MADE)
    if generator.id == 'misumi.jln.lock-nut':
        # The sets with the tooth lock washer are read only so that they reach their refusal, which names the nut alone.
        return prefixes - set(generator.module('catalogue').NOT_MODELED)
    if generator.id == 'misumi.sjk.leveling-screw':
        # LNV and LNVM, the misprinted head of the lock nut table, are read only so that they reach their refusal, which names LVN.
        return prefixes - set(generator.module('catalogue').NOT_OFFERED)
    if generator.id == 'misumi.rorla.bearing-pipe-roller':
        # RORLAH stands in the type table but in no availability table and is read only so that it reaches its refusal, which says so.
        return prefixes - {r['key'] for r in read_csv(generator.dir / 'data/types.csv') if r['sizes'] == 'none'}
    if generator.id == 'misumi.lhbb.bushing-block':
        # The clamp-lever blocks are read only to be refused.
        return prefixes - set(generator.module('catalogue').NOT_MODELED)

    if generator.id == 'misumi.pxa.indexing-plunger':
        # SXYA, which the page prints as a dash, is read only so that it reaches its refusal, which names SXYK.
        return prefixes - set(generator.module('catalogue').NOT_PRINTED)

    if generator.id == 'misumi.mts.lead-screw-nut':
        # The tapped, anti-backlash, renamed and unlisted left-hand types are read only so that they reach their refusal.
        return prefixes - set(generator.module('catalogue').NOT_MODELED)

    if generator.id == 'misumi.mtsfr.flanged-nut':
        # The round flange types and the unlisted left-hand square type are read only so that they reach their refusal.
        return prefixes - set(generator.module('catalogue').NOT_MODELED)

    if generator.id == 'misumi.shsp.bottom-mount-support':
        # A type the page does not print is read only so that it reaches its refusal, which names the nearest type.
        return prefixes - set(generator.module('catalogue').NOT_PRINTED)
    if generator.id == 'misumi.cltbd.stand-bracket':
        # A type the pages do not print is read only so that it reaches its refusal, which names the nearest type.
        return prefixes - set(generator.module('catalogue').NOT_PRINTED)
    if generator.id == 'misumi.shqb.side-mount-support':
        # A type the page does not print is read only so that it reaches its refusal, which names the nearest type.
        return prefixes - set(generator.module('catalogue').NOT_PRINTED)

    if generator.id == 'misumi.tns.chain-tensioner':
        # The idler set THBS (p.1531) is read only so that it reaches its "not modeled" refusal.
        return prefixes - {'THBS'}

    if generator.id == 'misumi.shtbt.shaft-support':
        # The narrow clamp types and the types the page does not print are read only so that they reach their refusal.
        return prefixes & {k.removesuffix('N') for k, t in generator.module('catalogue').TYPES.items() if t['made'] == 'yes'}

    if generator.id == 'misumi.shk.shaft-support':
        # The type without its T and the materials the page has no type for are read only to be refused.
        return prefixes - set(generator.module('catalogue').NOT_PRINTED)

    if generator.id == 'misumi.ajltt.stopper-block':
        # The bottom mounting types (no drawing) and the stainless types the page does not print are read only to be refused.
        return prefixes - set(generator.module('catalogue').UNLISTED)
    if generator.id == 'misumi.sfa.stepped-shaft':
        # The precision types (modeled = 0) are read only to be refused.
        return prefixes - {r['key'] for r in read_csv(generator.dir / 'data/types.csv') if r['modeled'] != '1'}
    if generator.id == 'misumi.fxca.cantilever-shaft':
        # HFXNCA and SLXNC are read only so that they reach their refusal, which names the type that is offered.
        return prefixes - set(generator.module('catalogue').NOT_TYPES)
    if generator.id == 'misumi.sfj.shaft':
        # The same: Economy codes and the types of data/unmodelled.csv are read only to be refused.
        return {p for p in prefixes if not p.startswith('C-')} - {'E'} - set(generator.module('shaft').UNMODELLED)
    if generator.id == 'misumi.slcb.hex-post':
        # Type names the page does not print are read only so that they reach their refusal, which names the right type.
        return prefixes - set(generator.module('catalogue').NOT_PRINTED)

    if generator.id == 'misumi.jba.locating-bushing':
        # The JBHUF types of an older edition of the page are read only to be refused.
        return prefixes - set(generator.module('catalogue').NOT_OFFERED)
    if generator.id == 'misumi.unka.universal-joint':
        # The rubber covers are read only so that they reach their refusal: only their outside diameter is printed.
        return prefixes - {'CSC'}
    if generator.id == 'misumi.hfpal.composite-cover':
        # The perforated covers are routed to explicit refusals.
        return prefixes - set(generator.module('catalogue').REFUSALS)

    if generator.id == 'misumi.hnfjn.compact-mounts':
        # The isometric-only anchors are read only so that they reach their "not modeled" refusal.
        return prefixes - {'HFSANK', 'HFSANKW'}

    if generator.id == 'misumi.hptts8.sheet-bracket':
        # The forms p.2830 does not list are read only so that they reach their refusal, which names the listed part.
        return prefixes - set(generator.module('catalogue').REFUSED)

    if generator.id == 'misumi.hntl.long-nut':
        # The bars without a printed flange height, the 8 types with two printed sections and SHNTALF6 are read only to be refused.
        return prefixes - set(generator.module('catalogue').REFUSED)

    if generator.id == 'misumi.hblss8.bracket':
        # HBLSD8-P, HBLPL8-9090 and the plates without an extrusion number are read only to be refused.
        return prefixes - set(generator.module('catalogue').REFUSED)

    if generator.id in ('misumi.hftank.anchor-stand', 'misumi.hflank.anchor-stand'):
        # The stands without an extrusion number are read only to be refused.
        return prefixes - set(generator.module('catalogue').REFUSED)

    if generator.id == 'misumi.lcsa.post-holder':
        # LCSB is read only to be refused with its present name, LCSBN.
        return prefixes - set(generator.module('catalogue').REFUSED)

    if generator.id == 'misumi.hfafst.slider':
        # The counterbored sliders are read only to be refused.
        return prefixes - set(generator.module('catalogue').REFUSED)

    if generator.id == 'misumi.hcbv.panel-bracket':
        # The brackets with a size pp.2899 and 2900 do not print, and the misprinted HCBAL5, are read only to be refused.
        return prefixes - set(generator.module('catalogue').REFUSED)

    if generator.id in ('misumi.hptss6.sheet-bracket', 'misumi.hptss8.sheet-bracket'):
        # The parts with a size pp.2754 and 2794 do not print and the stainless forms they do not list are read only to be refused.
        return prefixes - set(generator.module('catalogue').REFUSED)

    if generator.id == 'misumi.hsca.slot-cover':
        # The seal and protection covers and the panel clamps of the same pages are read only so that they reach their "not modeled" refusal.
        return prefixes - set(generator.module('catalogue').NOT_MODELED)

    if generator.id == 'misumi.dnr.din-rail':
        # The page prints no thickness for the ETB3 block: it is read only so that it reaches its "not made" refusal.
        return prefixes - {'ETB3'}
    return prefixes


class PrefixCoverage(unittest.TestCase):
    def test_every_drawn_prefix_has_valid_code(self):
        for generator in registry.generators():
            with self.subTest(generator=generator.id):
                prefixes = {p for design in model.package_dirs(generator)
                            for template in fieldtemplate.load(design).templates
                            for p in fieldtemplate.prefixes(template)}
                required = drawn_prefixes(generator, prefixes)
                self.assertTrue(required, 'no drawn discovery prefixes')
                codes = generator.codes()
                self.assertEqual(missing_prefixes(required, codes), [],
                                 'add valid codes.txt examples for the missing prefixes')
                for prefix in sorted(required):
                    witness = next(c for c in codes if c.valid and
                                   normalize(c.code).startswith(normalize(prefix)))
                    with self.subTest(prefix=prefix, code=witness.code):
                        generator.parse(witness.code, **witness.opts)

    def test_case_separators_and_rejections(self):
        codes = [registry.CodeLine('a-b_c /d.e9', True),
                 registry.CodeLine('BAD1', False)]
        self.assertEqual(missing_prefixes({'ABCDE', 'BAD', 'OTHER'}, codes),
                         ['BAD', 'OTHER'])


if __name__ == '__main__':
    unittest.main()
