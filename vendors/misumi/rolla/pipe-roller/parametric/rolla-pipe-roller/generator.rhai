// MISUMI ROLLA pipe rollers: the ordering code of 2019 US p.1157, checked against the printed lists.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn page_of(typ) { "(2019 US catalog p." + table("types", typ, "page").to_string() + ")" }
fn spell(typ, size, lining, bore, kind, length) {
    let code = typ + size;
    if lining != "" { code += "-T" + lining; }
    code += "-" + bore;
    code += "-" + kind;
    code + length
}
// Why the catalog does not offer the sizes, or "" when it does. The checker gives the same words (src/catalogue.py).
fn size_fault(typ, size, bore) {
    let page = page_of(typ);
    let every = table("lists", "sizes", "items");
    if !listed(every, size) {
        let text = "D " + size + " mm is not listed ";
        return text + page + "; listed: " + spelled(every);
    }
    let sizes = table("types", typ, "sizes");
    if !listed(sizes, size) {
        let text = "D " + size + " mm is not offered for ";
        text += typ + " " + page;
        return text + "; offered: " + spelled(sizes);
    }
    let bores = table("bores", size, "bores");
    if listed(bores, bore) { return ""; }
    let text = "d " + bore + " mm is not listed for D ";
    text += size + " mm " + page;
    text + "; listed: " + spelled(bores)
}
fn cut_fault(typ, size, length) {
    let low = tnum("drawing", "cut_min", "value").to_int();
    let high = tnum("drawing", "cut_max", "value").to_int();
    let given = parse_int(length);
    if given < low || given > high {
        let text = "LC " + length + " mm is outside the printed range ";
        text += low.to_string() + " to " + high.to_string();
        return text + " mm " + page_of(typ);
    }
    let longest = tnum("bores", size, "longest").to_int();
    if given < longest { return ""; }
    let text = "LC " + length + " mm is not shorter than ";
    text += longest.to_string() + " mm, the longest L of D ";
    text + size + " mm " + page_of(typ)
}
fn lining_fault(typ, size, lining, bore, kind, length) {
    let linings = table("lists", "linings", "items");
    if table("types", typ, "lined") == "no" {
        if lining == "" { return ""; }
        let text = "T is not part of the code of " + typ;
        text += ", which has no lining " + page_of(typ);
        return text + "; order " + spell(typ, size, "", bore, kind, length);
    }
    if lining == "" {
        let offers = "";
        for item in linings.to_string().split("|") {
            if offers != "" { offers += " or "; }
            offers += spell(typ, size, item, bore, kind, length);
        }
        return "the lining thickness T is missing " + page_of(typ) + "; order " + offers;
    }
    if listed(linings, lining) { return ""; }
    let text = "T " + lining + " mm is not listed ";
    text + page_of(typ) + "; listed: " + spelled(linings)
}
fn length_fault(typ, size, lining, bore, length) {
    let lengths = table("bores", size, "lengths");
    if listed(lengths, length) { return ""; }
    let text = "L " + length + " mm is not listed for D ";
    text += size + " mm " + page_of(typ);
    text += "; listed: " + spelled(lengths);
    if cut_fault(typ, size, length) != "" { return text; }
    if lining_fault(typ, size, lining, bore, "LC", length) != "" { return text; }
    text + "; order " + spell(typ, size, lining, bore, "LC", length)
}
fn fault_of(typ, size, lining, bore, kind, length) {
    let fault = size_fault(typ, size, bore);
    if fault != "" { return fault; }
    if kind == "LC" { fault = cut_fault(typ, size, length); }
    else { fault = length_fault(typ, size, lining, bore, length); }
    if fault != "" { return fault; }
    lining_fault(typ, size, lining, bore, kind, length)
}
fn plain(typ, size, lining, bore, length) {     // the letter L is missing; always refuses
    let run = spell(typ, size, lining, bore, "", length);
    for kind in ["L", "LC"] {
        if fault_of(typ, size, lining, bore, kind, length) == "" {
            refuse("invalid", run + ": did you mean " + spell(typ, size, lining, bore, kind, length) + "?");
        }
    }
    refuse("invalid", "`" + run + "` is not a MISUMI ROLLA pipe rollers, straight type ordering code");
}
fn describe(typ, number, lining) {
    let desc = "MISUMI " + number + " pipe roller, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". The pipe and its two press-fit bushings are bodies of their own.";
    if lining != "" { desc += " The urethane lining lies outside D: the outside diameter is D + 2T."; }
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size.to_string();
    let bore = fields.bore.to_string();
    let lining = "";
    if fields.lining != () { lining = fields.lining.to_string(); }
    if fields.bare != () { plain(typ, size, lining, bore, fields.bare.to_string()); }
    let kind = "L";
    let length = "";
    if fields.cut != () {
        kind = "LC";
        length = fields.cut.to_string();
    } else {
        length = fields.length_mm.to_string();
    }
    let number = spell(typ, size, lining, bore, kind, length);
    let fault = fault_of(typ, size, lining, bore, kind, length);
    if fault != "" { refuse("invalid", number + ": " + fault); }

    let row = table("types", typ, "prefix").to_string() + "-" + size;
    row += "-" + bore;
    let shown_t = "NONE";
    if lining != "" {
        row += "-" + lining;
        shown_t = lining;
    }
    let long = parse_float(length);
    let tolerance = table("drawing", "l_tolerance", "value");
    if long > tnum("drawing", "long_over", "value") { tolerance = table("drawing", "l_tolerance_long", "value"); }
    let params = #{ part_type: typ, size_code: size, lining_code: shown_t, bore_code: bore, length_code: kind + length, length: long };
    let props = #{ part_number: number, material: table("types", typ, "core"), surface: table("types", typ, "surface"), hardness: table("types", typ, "hardness"), l_tolerance: tolerance, description: describe(typ, number, lining) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let out = #{ part_type: parameters.part_type, size: parse_int(parameters.size_code), bore: parse_int(parameters.bore_code) };
    if parameters.lining_code != "NONE" { out.lining = parse_int(parameters.lining_code); }
    let length = parameters.length_code.to_string();
    if length.starts_with("LC") { out.cut = parse_int(length.sub_string(2)); }
    else { out.length_mm = parse_int(length.sub_string(1)); }
    out
}
