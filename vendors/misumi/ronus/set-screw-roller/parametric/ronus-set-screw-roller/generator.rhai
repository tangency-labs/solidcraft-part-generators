// MISUMI RONUS set screw rollers: the ordering code of 2019 US p.1154, checked against the printed lists.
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
fn page_text(page) { "(2019 US catalog p." + page.to_string() + ")" }
fn spell(typ, size, bore, length, lining, alt) {
    let code = typ + size;
    code += "-" + bore;
    code += "-" + length;
    if lining != "" { code += "-T" + lining; }
    if alt != "" { code += "-" + alt; }
    code
}
// Why the catalog does not offer the sizes, or "" when it does. The checker gives the same words (src/catalogue.py).
fn size_fault(typ, size, bore, length) {
    let page = page_text(table("types", typ, "page"));
    let group = table("types", typ, "group").to_string();
    let key = group + "-" + size;
    let bores = table("sizes", key, "bores");
    if bores == () {
        let text = "D " + size + " mm is not listed for ";
        text += typ + " " + page;
        return text + "; listed: " + spelled(table("lists", group, "items"));
    }
    if !listed(bores, bore) {
        let text = "d " + bore + " mm is not listed for D ";
        text += size + " mm " + page;
        return text + "; listed: " + spelled(bores);
    }
    let lengths = table("sizes", key, "lengths");
    if listed(lengths, length) { return ""; }
    let text = "L " + length + " mm is not listed for D ";
    text += size + " mm " + page;
    text + "; listed: " + spelled(lengths)
}
fn lining_fault(typ, size, bore, length, lining, alt) {
    let page = page_text(table("types", typ, "page"));
    let group = table("types", typ, "group").to_string();
    let linings = table("sizes", group + "-" + size, "linings").to_string();
    if group == "fixed" {
        if lining == "" { return ""; }
        let text = "T is not part of the code of " + typ;
        text += ", whose lining is always " + linings + " mm thick ";
        text += page + "; order ";
        return text + spell(typ, size, bore, length, "", alt);
    }
    if lining == "" {
        let offers = "";
        for item in linings.split("|") {
            if offers != "" { offers += " or "; }
            offers += spell(typ, size, bore, length, item, alt);
        }
        return "the lining thickness T is missing " + page + "; order " + offers;
    }
    if listed(linings, lining) { return ""; }
    let text = "T " + lining + " mm is not listed for D ";
    text += size + " mm " + page;
    text + "; listed: " + spelled(linings)
}
fn alteration_fault(typ, alt) {
    if alt == "" { return ""; }
    let page = page_text(table("types", typ, "page"));
    let types = table("alterations", alt, "types");
    if types == () {
        let text = "alteration " + alt + " is not printed ";
        return text + page + "; printed: " + spelled(table("lists", "alterations", "items"));
    }
    if listed(types, typ) { return ""; }
    let text = alt + " is not offered for " + typ + " ";
    text + page + "; offered for: " + spelled(types)
}
fn fault_of(typ, size, bore, length, lining, alt) {
    let fault = size_fault(typ, size, bore, length);
    if fault == "" { fault = alteration_fault(typ, alt); }
    if fault == "" { fault = lining_fault(typ, size, bore, length, lining, alt); }
    fault
}
fn unknown(text) {
    refuse("invalid", "`" + text + "` is not a MISUMI RONUS, ROEKUS and ROENUS rollers with set screw holes ordering code");
}
fn offered(typ, size, bore, length, lining, alt) {  // the code, or "" when the page does not offer it
    for text in [size, bore, length] { if text.starts_with("0") { return ""; } }
    if fault_of(typ, size, bore, length, lining, alt) != "" { return ""; }
    spell(typ, size, bore, length, lining, alt)
}
fn suggest(typ, a, b, lining, alt) {        // one hyphen is missing: names every real code with one more; always refuses
    let found = [];
    for i in 1..a.len() {
        let head = a.sub_string(0, i);
        let tail = a.sub_string(i);
        let code = offered(typ, head, tail, b, lining, alt);
        if code != "" { found.push(code); }
    }
    for i in 1..b.len() {
        let head = b.sub_string(0, i);
        let tail = b.sub_string(i);
        let code = offered(typ, a, head, tail, lining, alt);
        if code != "" { found.push(code); }
    }
    let whole = typ + a + "-" + b;
    if lining != "" { whole += "-T" + lining; }
    if alt != "" { whole += "-" + alt; }
    if found.len() == 0 { unknown(whole); }
    let names = "";
    let last = "";
    for code in found {
        if last != "" {
            if names != "" { names += ", "; }
            names += last;
        }
        last = code;
    }
    if names != "" { names += " or "; }
    refuse("invalid", whole + ": did you mean " + names + last + "?");
}
fn loose(typ, size, bore, length, lining, alt) {    // the hyphen before T or UDC is missing; always refuses
    let run = spell(typ, size, bore, length, "", "");
    if lining != "" { run += "T" + lining; }
    run += alt;
    let code = offered(typ, size, bore, length, lining, alt);
    if code == "" { unknown(run); }
    refuse("invalid", run + ": did you mean " + code + "?");
}
fn text_or_empty(value) {
    if value == () { return ""; }
    value.to_string().to_upper()
}
fn describe(typ, number, relief, thick) {
    let desc = "MISUMI " + number + " roller with set screw holes, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". The lining, " + thick + " mm thick, is a body of its own.";
    if relief { desc += " The relief d + 1 between the two bore lengths of 2 x d is drawn; the catalog says that some rollers have none."; }
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let lining = text_or_empty(fields.lining);
    let alt = text_or_empty(fields.alt);
    if fields.other != () { alt = fields.other.to_upper(); }
    if fields.run_a != () { suggest(typ, fields.run_a.to_string(), fields.run_b.to_string(), lining, alt); }
    let size = fields.size.to_string();
    let bore = fields.bore.to_string();
    if fields.loose_l != () {
        loose(typ, size, bore, fields.loose_l.to_string(), text_or_empty(fields.loose_t), text_or_empty(fields.loose_alt));
    }
    let length = fields.length_mm.to_string();
    let number = spell(typ, size, bore, length, lining, alt);
    let fault = fault_of(typ, size, bore, length, lining, alt);
    if fault != "" { refuse("invalid", number + ": " + fault); }

    let key = table("types", typ, "group").to_string() + "-" + size;
    let thick = lining;
    if thick == "" { thick = table("sizes", key, "linings").to_string(); }
    let total = parse_float(length) + tnum("types", typ, "ends") * tnum("sizes", key, "collar");
    let lands = 2.0 * tnum("drawing", "bore_land", "value") * parse_float(bore);
    let relief = total > lands;
    let relief_len = 1.0;
    let relief_on = 0;
    if relief {
        relief_len = total - lands;
        relief_on = 1;
    }
    let shown_t = "NONE";
    if lining != "" { shown_t = lining; }
    let shown_alt = "NONE";
    let surface = table("types", typ, "surface");
    if alt != "" {
        shown_alt = alt;
        surface = table("lists", "antistatic", "items");
    }
    let row = table("types", typ, "prefix").to_string() + "-" + size;
    row += "-" + bore;
    row += "-" + thick;
    let params = #{ part_type: typ, size_code: size, bore_code: bore, length_code: length, lining_code: shown_t, alt_code: shown_alt, length: parse_float(length), relief: relief_on, relief_len: relief_len };
    let props = #{ part_number: number, material: table("types", typ, "core"), surface: surface, hardness: table("types", typ, "hardness"), l_tolerance: table("lists", "l_tolerance", "items"), description: describe(typ, number, relief, thick) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let out = #{ part_type: parameters.part_type, size: parse_int(parameters.size_code), bore: parse_int(parameters.bore_code), length_mm: parse_int(parameters.length_code) };
    if parameters.lining_code != "NONE" { out.lining = parse_int(parameters.lining_code); }
    if parameters.alt_code != "NONE" { out.alt = parameters.alt_code; }
    out
}
