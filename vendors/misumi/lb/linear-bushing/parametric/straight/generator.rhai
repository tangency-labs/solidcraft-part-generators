// US standard envelope draft. Numeric table cells are converted explicitly.
fn resolve(fields) {
    if fields.economy != () {
        refuse("invalid", "not sold on MISUMI US (2019 US catalogue)");
    }
    let typ = fields.part_type.to_upper();
    let shape = table("types", typ, "shape");
    if shape == () {
        let pending = ["LHCK", "LHCKM", "LHCKW", "LHCKWM", "LHFC", "LHFC-N", "LHFCD", "LHFCF", "LHFCM", "LHFCMF", "LHFCR", "LHFCW", "LHFCW-N", "LHFCWF", "LHFCWM", "LHFCWMF", "LHFCWR", "LHFR", "LHFR-N", "LHFRD", "LHFRDM", "LHFRF", "LHFRM", "LHFRR", "LHFRW", "LHFRW-N", "LHFRWF", "LHFRWM", "LHFRWR", "LHFS", "LHFS-N", "LHFSD", "LHFSDM", "LHFSF", "LHFSM", "LHFSMF", "LHFSR", "LHFSW", "LHFSW-N", "LHFSWF", "LHFSWM", "LHFSWMF", "LHFSWR", "LHICD", "LHICK", "LHICKW", "LHICW", "LHICWF", "LHICWM", "LHICWMF", "LHIFC", "LHIFCF", "LHIFCM", "LHIFCMF", "LHIFR", "LHIFRF", "LHIFRM", "LHIFRMF", "LHIFS", "LHIFSF", "LHIFSM", "LHIFSMF", "LHIRD", "LHIRK", "LHIRKW", "LHIRW", "LHIRWF", "LHIRWM", "LHIRWMF", "LHISD", "LHISK", "LHISKW", "LHISW", "LHISWF", "LHISWM", "LHISWMF", "LHITC", "LHITR", "LHITS", "LHKCL", "LHKCNL", "LHKICL", "LHKICNL", "LHKIRL", "LHKIRLF", "LHKIRNL", "LHKIRNLF", "LHKISL", "LHKISLF", "LHKISNL", "LHKISNLF", "LHKRL", "LHKRLF", "LHKRNL", "LHKRNLF", "LHKSL", "LHKSLF", "LHKSNL", "LHKSNLF", "LHMCD", "LHMCKW", "LHMCW", "LHMCWF", "LHMCWM", "LHMCWMF", "LHMRD", "LHMRKW", "LHMRW", "LHMRWF", "LHMRWM", "LHMRWMF", "LHMSD", "LHMSKW", "LHMSW", "LHMSWF", "LHMSWM", "LHMSWMF", "LHQCW", "LHQRW", "LHRK", "LHRKM", "LHRKW", "LHRKWM", "LHSK", "LHSKM", "LHSKW", "LHSKWM", "LHTC", "LHTCF", "LHTR", "LHTRF", "LHTS", "LHTSF", "LHZC", "LHZCW", "LHZR", "LHZRW", "LHZS", "LHZSW", "LMK", "LMKW", "LMUD", "LMUDM", "LMUT", "SLHFC", "SLHFCS", "SLHFCW", "SLHFCWS", "SLHFR", "SLHFRS", "SLHFRW", "SLHFRWS", "SLHFS", "SLHFSS", "SLHFSW", "SLHFSWS", "SLHICW", "SLHICWS", "SLHIFC", "SLHIFCS", "SLHIFR", "SLHIFRS", "SLHIFS", "SLHIFSS", "SLHIRW", "SLHIRWS", "SLHISW", "SLHISWS", "SLHKIRLFS", "SLHKISLFS", "SLHKRLFS", "SLHKSLFS", "SLHMCW", "SLHMCWS", "SLHMRW", "SLHMRWS", "SLHMSW", "SLHMSWS", "SLMUT"];
        for candidate in pending {
            if typ == candidate { refuse("invalid", "valid type, not modelled"); }
        }
        refuse("invalid", "invalid US linear-bushing type or ordering code");
    }
    let size = fields.size.to_string();
    if typ == "LMUWR" && fields.size < 5 {
        refuse("invalid", "ordering rule: page 374 black chrome double shaft sizes are 5–30 mm");
    }
    let key = shape.to_string() + size;
    let diameter = table("sizes", key, "shaft_d");
    if diameter == () { refuse("invalid", "size not in US table"); }
    let limit = table("types", typ, "max_size");
    if fields.size > limit { refuse("invalid", "size not sold for this type"); }
    let grease = "NONE";
    if fields.grease != () { grease = fields.grease.to_upper(); }
    let pn = typ + size;
    if grease != "NONE" { pn += grease; }
    let desc = "MISUMI US 2019 catalog p.375. Straight draft; retaining grooves awaiting CI validation; end rounds, balls and retainer not modeled. Not made, endorsed or checked by MISUMI.";
    #{ configuration: key.to_string(), parameters: #{part_type: typ, size: size, grease: grease}, properties: #{part_number: pn, material: table("types", typ, "material"), surface: table("types", typ, "finish"), grease: grease, description: desc} }
}
fn fields(configuration, parameters) { #{part_type: parameters.part_type, size: parameters.size, grease: parameters.grease} }
