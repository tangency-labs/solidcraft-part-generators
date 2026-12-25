"""Every listed valid code belongs to one generator's template namespace."""
from pathlib import Path
import unittest
import tomllib

from runtime import fieldtemplate, registry

ROOT = Path(__file__).resolve().parent.parent

# (owner generator id, code, foreign design path relative to ROOT): reason.
# Exceptions must describe an unavoidable overlap in valid ordering codes.
EXPECTED_CLASHES = {
    ("misumi.afbd.idler", "SFBD9-25", "vendors/misumi/cb/cap-screw/parametric/flat-screw"):
        "SFB is a cap screw type and a text field also takes letters, so the template reads size D9; its reader always refuses that size.",
    **{("misumi.nmm.plastic-knob", code, "vendors/misumi/sntrc/nut/parametric/tall-nut"):
       "NT is a tall nut type and a text field also takes letters, so the template reads this knob code; its reader always refuses it."
       for code in ("NTM5-10", "NTM6-20", "NTM8-30", "NTM10-20", "NTLF5", "NTLF6", "NTLF8", "NTLF10")},

    **{("misumi.cbd.fulcrum-pin", code, "vendors/misumi/cb/cap-screw/parametric/cb-screw"):
       "CB is a cap screw type and its size field also takes letters, so the template reads size D4 to D8; its reader refuses those sizes."
       for code in ("CBD4-1", "CBD6-10")},

    **{("misumi.scsbr.bearing-fixing-collar", code, "vendors/misumi/scs/collar/parametric/scs-slit"):
       "SCS is a collar type and a text field also takes letters, so the template reads bore BR3; its reader always refuses that bore."
       for code in ("SCSBR3-5", "SCSBS3-5", "SSCSBR3-6", "SSCSBS3-6", "SSCSBR4-6", "SSCSBS4-6", "PSCSBR5-7", "PSCSBS5-7", "PSCSBR5-8",
                    "PSCSBS5-8", "SCSBR6-8", "SCSBS6-8", "SSCSBR8-11", "SSCSBS8-11", "PSCSBR8-12", "PSCSBS8-12")},
    **{("misumi.hbkts.extruded-bracket", code, "vendors/misumi/hok/knurled-knob/parametric/hok-handwheel"):
       "HBK is a handwheel type and a text field also takes letters, so the template reads size TS5; its reader always refuses that size."
       for code in ("HBKTS5", "HBKTS5-C", "HBKTSB5-SEU", "HBKTST5", "HBKUS5", "HBKUSB5")},
    **{("misumi.hxn.round-magnet", code, "vendors/misumi/hxf/magnet-with-holder/parametric/thin-magnet"):
       "HX is a thin magnet type and a text field also takes letters, so the template reads size NJ3; its reader always refuses that size."
       for code in ("HXNJ3", "HXNJ4", "HXNJ5", "HXNJ6", "HXNJ8", "HXNJ10")},
    **{("misumi.shtbt.shaft-support", type_ + size, "vendors/misumi/shtb/set-screw-support/parametric/set-screw"):
       "SHTB is a set screw type and its field for a missing hyphen also takes letters; its reader refuses every size that has letters."
       for type_ in ("SHTBT", "SHTBM", "SHTBS", "SHTBA")
       for size in ("815", "1020", "1220", "1320", "1625", "2025", "2030", "2530", "3030")},

    **{("misumi.sfrhp.stepped-rotary-shaft", code, "vendors/misumi/sfr/rotary-shaft/parametric/flat-shaft"):
       "SFR is a straight shaft type and the field for a code without a hyphen also takes letters, so the template reads SFR + HP25-200-F25-P15; "
       "its reader always refuses such a code."
       for code in ("NSFRMHP6-15-F2-P3", "SFRMHP8-498-F2-P7", "SSFRMHP12-898-F2-P3", "SFRMGP20-24-F2-P11",
                     "NSFRMHP35-998-F2-P18", "SFRHP8-498-F2-P7", "SSFRHP12-898-F2-P3", "NSFRHP30-998-F2-P16",
                     "SFRHP35-40-F80-P16", "PSFRHP40-998-F2-P39", "NSFRP6-498-F2-P3", "PSFRP10-15-F30-P6", "NSFRP13-15-F60-P12",
                     "SFRP16-15-F2-P4", "PSFRP17-998-F2-P16", "SSFRP20-998-F2-P5", "SSFRP35-40-F2-P34", "NSFRP50-40-F2-P16",
                     "SFRHP25-200-F25-P15", "SFRP6-25-F6-P3-SC0", "NSFRP8-25-F6-P7-SC3", "NSFRP13-25-F6-P4-SC3",
                     "SFRP16-25-F6-P4-SC0", "NSFRP22-34-F6-P6-SC3", "SFRP30-34-F6-P8-SC0")},
    **{("misumi.smkb.spacer-washer", code, "vendors/misumi/wfspring/round-wire-spring/parametric/wfspring-coil"):
       "WL is a spring type and a text field also takes letters, so the template reads this washer code; its reader refuses every size that starts with a letter."
       for code in ("WLHM4", "WLHM6", "WLHM10", "WLHS4", "WLHS5", "WLHS8", "WLHS12", "WLM3", "WLM5", "WLM8", "WLM12", "WLS4", "WLS5", "WLS6", "WLS10")},
    **{("misumi.cdg.pivot-pin", code, "vendors/misumi/sccn/set-screw-collar/parametric/set-screw-collar"):
       "SCC is a set screw collar type and a text field also takes letters, so the template reads the rest of this "
       "pivot pin code as a size; its reader always refuses such a code."
       for code in ("SCCG3-8.7-NC3", "SCCGH4-5", "SCCG6-100-NC1.9", "SCCGH6-13.7-NC4", "SCCG12-15", "SCCGH12-200-NC2.7", "SCCG14-28.7-NC5",
                    "SCCGH15-25", "SCCG17-200-NC2.7", "SCCGH17-33.7-NC5", "SCCG22-30", "SCCGH22-200-NC2.9")},
    **{("misumi.gmsb.shoulder-screw", code, "vendors/misumi/rsm/clamping-screw/parametric/rsm-flat-face"):
       "FSM is a clamping screw type and a text field also takes letters, so the template reads the rest of this "
       "shoulder screw code as a size; its reader always refuses such a code."
       for code in ("FSMSB4.5-40-6", "FSMSBG5.5-10-4", "FSMSBH6.5-30.5-14", "FSMSB10-60-12", "FSMSBG6-25.5-11", "FSMSBH6-25.5-11",
                    "FSMSBH10-60-12")},
    **{("misumi.sfmrps.tension-shaft", code, "vendors/misumi/sfr/rotary-shaft/parametric/flat-shaft"):
       "SFMR is a straight shaft type and the field for a code without a hyphen also takes letters, so the template "
       "reads this tension shaft code; its reader always refuses such a code."
       for code in ("NSFMRPS6-100-F15", "SFMRPS6-15-F15", "PSFMRPS6-486-F7", "PSFMRPS8-300-F9", "SSFMRPS8-100-F20", "NSFMRPS10-15-F20",
                    "SFMRPS10-782-F9", "NSFMRPS12-300-F10", "SFMRPS12-100-F20", "PSFMRPS12-15-F20", "SSFMRPS12-882-F9",
                    "PSFMRPS15-300-F11", "SSFMRPS15-100-F25", "NSFMRPS20-20-F30", "SFMRPS20-976-F12", "NSFMRPS25-300-F13",
                    "SFMRPS25-100-F30", "PSFMRPS25-20-F30", "SSFMRPS25-976-F12", "PSFMRPS30-300-F15", "SSFMRPS30-100-F35",
                    "NSFMRPS35-70-F45", "SFMRPS35-648-F16", "NSFMRPL6-300-F8-T3", "SFMRPL6-100-F15-T8", "SSFMRPL8-300-F9-T9",
                    "PSFMRPL10-782-F9-T9", "NSFMRPL15-980-F10-T6", "SFMRPL20-20-F30-T8", "PSFMRPL20-976-F12-T12",
                    "SFMRPL25-300-F13-T13", "PSFMRPL25-100-F30-T8", "SSFMRPL25-20-F30-T15", "NSFMRPL30-972-F14-T14",
                    "SSFMRPL30-300-F15-T10", "NSFMRPL35-100-F45-T23", "SFMRPS20-250-F30", "SFMRPL12-300-F15-T7",
                    "SFMRPL8-100-F8-T10")},
    **{("misumi.wsgc.sponge-washer", code, "vendors/misumi/ws/idler-shaft/parametric/ws-shaft"):
       "WS is an idler shaft type and its size field also takes letters, so the template reads this washer code; its "
       "reader always refuses such a code."
       for code in ("WSGC6-2-3", "WSGP8-2-3", "WSGB8-3-3", "WSEA8-4-3", "WSGA10-3-3", "WSGF10-4-5", "WSGCA10-5-3", "WSGPA10-6-5", "WSGBA12-4-3",
                    "WSEAA12-5-5", "WSGAA12-6-3", "WSGFA12-8-5", "WSGC15-4-3", "WSGP15-5-5", "WSGB15-6-3", "WSEA15-8-5",
                    "WSGA15-10-3", "WSGF20-5-3", "WSGCA20-6-5", "WSGPA20-8-10", "WSGBA20-10-3", "WSEAA20-12-5",
                    "WSGAA25-5-3", "WSGFA25-6-5", "WSGC25-8-10", "WSGP25-10-3", "WSGB25-12-5", "WSEA25-16-10", "WSGA25-20-3",
                    "WSGF30-5-3", "WSGCA30-6-5", "WSGPA30-8-10", "WSGBA30-10-3", "WSEAA30-12-5", "WSGAA30-16-10",
                    "WSGFA30-20-3", "WSGC35-8-5", "WSGP35-10-10", "WSGB35-12-5", "WSEA35-16-10", "WSGA35-20-5",
                    "WSGF35-25-10", "WSGCA40-8-5", "WSGPA40-10-10", "WSGBA40-12-5", "WSEAA40-16-10", "WSGAA40-20-5",
                    "WSGFA40-25-10", "WSGC40-30-5", "WSGP50-8-5", "WSGB50-10-10", "WSEA50-12-5", "WSGA50-16-10",
                    "WSGF50-20-5", "WSGCA50-25-10", "WSGPA50-30-5", "WSGBA60-12-5", "WSEAA60-16-10", "WSGAA60-20-5",
                    "WSGFA60-25-10", "WSGC60-30-5", "WSGP60-40-10", "WSGNC3-D10-V0", "WSGNC5-D100-V5", "WSGNC8-D10-V5",
                    "WSGNC10-D100-V0", "WSGNP3-D100-V0", "WSGNP5-D10-V5", "WSGNP8-D100-V80", "WSGNP10-D21-V0",
                    "WSGNB3-D10-V5", "WSGNB5-D100-V80", "WSGNB8-D10-V0", "WSGNB10-D100-V5", "WSEPA3-D100-V5",
                    "WSEPA5-D10-V5", "WSEPA8-D100-V0", "WSEPA10-D21-V5", "WSGNA3-D10-V5", "WSGNA5-D100-V0", "WSGNA8-D10-V5",
                    "WSGNA10-D100-V80", "WSGNF2-D100-V80", "WSGNF3-D10-V0", "WSGNF5-D100-V5", "WSGNF10-D41-V5",
                    "WSGNCA3-D10-V0", "WSGNCA5-D100-V5", "WSGNCA8-D10-V5", "WSGNCA10-D100-V0", "WSGNPA3-D100-V0",
                    "WSGNPA5-D10-V5", "WSGNPA8-D100-V80", "WSGNPA10-D21-V0", "WSGNBA3-D10-V5", "WSGNBA5-D100-V80",
                    "WSGNBA8-D10-V0", "WSGNBA10-D100-V5", "WSEPAA3-D100-V5", "WSEPAA5-D10-V5", "WSEPAA8-D100-V0",
                    "WSEPAA10-D21-V5", "WSGNAA3-D10-V5", "WSGNAA5-D100-V0", "WSGNAA8-D10-V5", "WSGNAA10-D100-V80",
                    "WSGNFA2-D100-V80", "WSGNFA3-D10-V0", "WSGNFA5-D100-V5", "WSGNFA10-D41-V5", "WSGNC5-D40-V35",
                    "WSGNC5-D41-V33", "WSGNC5-D88-V80", "WSGNC5-D87-V79", "WSGPA15-6-5", "WSGNA3-D12-V6")},
}


class CodeOwnership(unittest.TestCase):
    def test_hfs_sibling_refusals_use_manifest_names(self):
        base = ROOT / "vendors/misumi/hfs/extrusion/parametric"
        for design in ("hfs-extrusion", "hfs-other-shapes"):
            with self.subTest(design=design):
                folder = base / design
                manifest = tomllib.loads((folder / "generator.toml").read_text())
                script = (folder / "generator.rhai").read_text()
                # Match SolidCraft's no-match message, including code backticks.
                expected = ('refuse("invalid", "`" + shown + "` is not a '
                            + manifest["name"] + ' ordering code");')
                refusals = [line.strip() for line in script.splitlines()
                            if " ordering code" in line and "refuse(" in line]
                self.assertEqual(refusals, [expected])

    def test_valid_codes_have_no_foreign_design(self):
        generators = registry.generators()
        self.assertTrue(generators, "No generators discovered")
        designs = [
            (generator.id, manifest.parent, fieldtemplate.load(manifest.parent))
            for generator in generators
            for manifest in sorted(generator.dir.glob("parametric/*/generator.toml"))
        ]
        self.assertTrue(designs, "No parametric designs discovered")
        seen = set()
        for generator in generators:
            own_designs = [d for owner, d, _ in designs if owner == generator.id]
            self.assertTrue(own_designs, f"{generator.id}: no parametric designs")
            codes = [entry.code for entry in generator.codes() if entry.valid]
            self.assertTrue(codes, f"{generator.id}: no valid codes")
            for code in codes:
                matches = [(owner, design) for owner, design, templates in designs
                           if templates.match(code) is not None]
                with self.subTest(owner=generator.id, code=code):
                    # Sibling designs may share templates and route in their readers.
                    self.assertTrue(any(owner == generator.id for owner, _ in matches),
                                    "No design of the owning generator reads this code")
                for owner, design in matches:
                    if owner == generator.id:
                        continue
                    key = (generator.id, code, design.relative_to(ROOT).as_posix())
                    seen.add(key)
                    with self.subTest(owner=generator.id, code=code, foreign=key[2]):
                        self.assertIn(key, EXPECTED_CLASHES,
                                      "Foreign design reads this valid code")
        self.assertEqual(set(EXPECTED_CLASHES), seen,
                         "Remove stale expected clashes; keep exceptions exact")
        for reason in EXPECTED_CLASHES.values():
            self.assertTrue(reason.strip(), "Expected clashes need a reason")


if __name__ == "__main__":
    unittest.main()
