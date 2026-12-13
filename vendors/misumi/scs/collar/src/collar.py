"""Independent US ordering-code selection for registered draft designs."""
from dataclasses import dataclass
import re
from . import catalog
from .migration import refusal


@dataclass(frozen=True)
class Collar:
    code: str
    family: str
    spec: dict


def parse(code, **opts):
    code = code.strip().upper()
    message = refusal(code)
    if message:
        raise ValueError(message)
    typ = re.match(r"[A-Z]+", code)
    typ = typ.group() if typ else ""
    families = {
        "shoulder": ("SCSBN", "PSCSBN", "SSCSBN", "SCSLS", "PSCSLS", "SSCSLS", "SCSNAW", "SCSNAB", "SCSLAW", "SCSLAB"),
        "through-holes": ("SCSM", "PSCSM", "SSCSM"),
        "slit": ("SCS", "PSCS", "SSCS", "SCSA", "SCSAW", "SCSAB"),
        "split-standard": ("SCSP", "PSCSP", "SSCSP", "SCNPA", "SCNPAW"),
        "counterbored": ("SCSG", "PSCSG", "SSCSG", "SCSGT", "PSCSGT", "SSCSGT"),
    }
    selectors = {"shoulder": catalog.shoulder_selection, "through-holes": catalog.through_selection, "slit": catalog.slit_selection,
                 "split-standard": catalog.split_selection,
                 "counterbored": catalog.counterbored_selection}
    for family, types in families.items():
        if typ in types:
            return Collar(code, family, selectors[family](code))
    if typ in ("SCSGT", "PSCSGT", "SSCSGT", "SCSM", "PSCSM", "SSCSM",
               "SCSW", "PSCSW", "SSCSW", "SCD", "PSCD", "SSCD",
               "SCDJ", "PSCDJ", "SSCDJ", "SCSPD", "PSCSPD", "SSCSPD",
               "SCSPDJ", "PSCSPDJ", "SSCSPDJ", "SCSBN", "PSCSBN", "SSCSBN",
               "SCSLS", "PSCSLS", "SSCSLS", "SCSNAW", "SCSNAB", "SCSLAW", "SCSLAB"):
        raise ValueError("valid type, not modeled")
    raise ValueError("not a modeled US shaft collar ordering code")
