// US standard envelope draft. Numeric table cells are converted explicitly.
fn resolve(fields) {
    if fields.economy != () || fields.c_type != () || fields.c_more != () {
        refuse("invalid", "not sold on MISUMI US (2019 US catalog)");
    }
    let typ = "";
    if fields.part_type != () { typ = fields.part_type.to_upper(); } else { typ = fields.plain_type.to_upper(); }
    let shape = table("types", typ, "shape");
    if shape == () {
        let pending = ["LHBB", "LHBBC", "LHBBD", "LHBBF", "LHBBLN", "LHBBN", "LHBBWC", "LHBBWN", "LHBLC", "LHBLWC", "LHCK", "LHCKM", "LHCKW", "LHCKWM", "LHFC", "LHFC-N", "LHFCD", "LHFCF", "LHFCM", "LHFCMF", "LHFCR", "LHFCW", "LHFCW-N", "LHFCWF", "LHFCWM", "LHFCWMF", "LHFCWR", "LHFR-N", "LHFRD", "LHFRDM", "LHFRF", "LHFRM", "LHFRR", "LHFRW", "LHFRW-N", "LHFRWF", "LHFRWM", "LHFRWR", "LHFS-N", "LHFSD", "LHFSDM", "LHFSF", "LHFSM", "LHFSMF", "LHFSR", "LHFSW", "LHFSW-N", "LHFSWF", "LHFSWM", "LHFSWMF", "LHFSWR", "LHGS", "LHGW", "LHICD", "LHICK", "LHICKW", "LHICW", "LHICWF", "LHICWM", "LHICWMF", "LHIFC", "LHIFCF", "LHIFCM", "LHIFCMF", "LHIFR", "LHIFRF", "LHIFRM", "LHIFRMF", "LHIFS", "LHIFSF", "LHIFSM", "LHIFSMF", "LHIRD", "LHIRK", "LHIRKW", "LHIRW", "LHIRWF", "LHIRWM", "LHIRWMF", "LHISD", "LHISK", "LHISKW", "LHISW", "LHISWF", "LHISWM", "LHISWMF", "LHITC", "LHITR", "LHITS", "LHKCL", "LHKCNL", "LHKICL", "LHKICNL", "LHKIRL", "LHKIRLF", "LHKIRNL", "LHKIRNLF", "LHKISL", "LHKISLF", "LHKISNL", "LHKISNLF", "LHKMCL", "LHKMCNL", "LHKMRL", "LHKMRLF", "LHKMRNL", "LHKMRNLF", "LHKMSL", "LHKMSLF", "LHKMSNL", "LHKMSNLF", "LHKRL", "LHKRLF", "LHKRNL", "LHKRNLF", "LHKSL", "LHKSLF", "LHKSNL", "LHKSNLF", "LHMCD", "LHMCKW", "LHMCW", "LHMCWF", "LHMCWM", "LHMCWMF", "LHMRD", "LHMRKW", "LHMRW", "LHMRWF", "LHMRWM", "LHMRWMF", "LHMSD", "LHMSKW", "LHMSW", "LHMSWF", "LHMSWM", "LHMSWMF", "LHQCW", "LHQRW", "LHRC", "LHRCM", "LHRCW", "LHRCWM", "LHRK", "LHRKM", "LHRKW", "LHRKWM", "LHRLC", "LHRLCM", "LHRLCW", "LHRLCWM", "LHSK", "LHSKM", "LHSKW", "LHSKWM", "LHSLC", "LHSLWC", "LHSS", "LHSSC", "LHSSD", "LHSSF", "LHSSK", "LHSSKW", "LHSSL", "LHSSLN", "LHSSN", "LHSSS", "LHSSW", "LHSSWC", "LHSSWF", "LHSSWN", "LHTC", "LHTCF", "LHTR", "LHTRF", "LHTS", "LHTSF", "LHZC", "LHZCW", "LHZR", "LHZRW", "LHZS", "LHZSW", "LMUD", "LMUDM", "SLHBB", "SLHBBF", "SLHFC", "SLHFCS", "SLHFCW", "SLHFCWS", "SLHFRS", "SLHFRW", "SLHFRWS", "SLHFSS", "SLHFSW", "SLHFSWS", "SLHICW", "SLHICWS", "SLHIFC", "SLHIFCS", "SLHIFR", "SLHIFRS", "SLHIFS", "SLHIFSS", "SLHIRW", "SLHIRWS", "SLHISW", "SLHISWS", "SLHKIRLFS", "SLHKISLFS", "SLHKMRLFS", "SLHKMSLFS", "SLHKRLFS", "SLHKSLFS", "SLHMCW", "SLHMCWS", "SLHMRW", "SLHMRWS", "SLHMSW", "SLHMSWS", "SLHSS", "SLHSSF", "SLHSSW", "SLHSSWF"];
        for candidate in pending {
            if typ == candidate {
                let text = "valid type, not modeled";
                if "|LHRK|LHRKM|LHSK|LHSKM|LHCK|LHCKM|LHZRW|LHFRW-N|LHFRW|LHFRWF|LHFRWR|LHFRWM|SLHFRW|SLHFRWS|LHZSW|LHFSW-N|LHFSW|LHFSWF|LHFSWR|LHFSWM|LHFSWMF|SLHFSW|SLHFSWS|LHZCW|LHFCW-N|LHFCW|LHFCWF|LHFCWR|LHFCWM|LHFCWMF|SLHFCW|SLHFCWS|".contains("|" + typ + "|") { text = "valid type, not modeled (misumi.lhrk.flanged-bushing makes it)"; }
                refuse("invalid", text);
            }
        }
        refuse("invalid", "invalid US linear-bushing type or ordering code");
    }
    let size = fields.size.to_string();
    if typ == "LMUWR" && fields.size < 5 {
        refuse("invalid", "ordering rule: page 374 black chrome double shaft sizes are 5–30 mm");
    }
    let key = shape.to_string() + size;
    let diameter = table("sizes", key, "shaft_d");
    if diameter == () { refuse("invalid", "not sold on MISUMI US (2019 US catalog): size not in type table"); }
    let limit = table("types", typ, "max_size");
    if fields.size > limit { refuse("invalid", "not sold on MISUMI US (2019 US catalog): size not in type table"); }
    let grease = "NONE";
    if fields.grease_code != () { grease = fields.grease_code.to_upper(); }
    if fields.plain_grease != () { grease = fields.plain_grease.to_upper(); }
    let pn = typ + size;
    if grease != "NONE" { pn += grease; }
    let desc = "MISUMI US 2019 catalog p.375. Straight sleeve with outer end rounds and, from size 5, two retaining grooves; balls and retainer not modeled. Not made, endorsed or checked by MISUMI.";
    #{ configuration: key.to_string(), parameters: #{part_type: typ, size: size, grease: grease}, properties: #{part_number: pn, material: table("types", typ, "material"), surface: table("types", typ, "finish"), grease: grease, description: desc} }
}
fn fields(configuration, parameters) {
    if parameters.part_type == "LMU" || parameters.part_type == "LMUW" { return #{plain_type: parameters.part_type, size: parameters.size, plain_grease: parameters.grease}; }
    let read = #{part_type: parameters.part_type, size: parameters.size};
    if parameters.grease != "NONE" { read.grease_code = parameters.grease; }
    read
}
