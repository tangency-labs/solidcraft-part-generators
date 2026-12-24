// MISUMI ROCSN and ROCAN tapped rollers, crowned, without a lining: the ordering code of 2019 US p.1144, checked against the printed lists.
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
fn spell(typ, size, bore, length, alt) {
    let code = typ + size;
    code += "-" + bore;
    code += "-" + length;
    if alt != "" { code += "-" + alt; }
    code
}
// Why the catalog does not offer the sizes, or "" when it does. The checker gives the same words (src/catalogue.py).
fn length_fault(typ, size, length, page) {
    if table("types", typ, "lengths") == "configurable" {
        let low = table("sizes", size, "l_min").to_string();
        let high = table("sizes", size, "l_max").to_string();
        let value = parse_int(length);
        if value >= parse_int(low) && value <= parse_int(high) { return ""; }
        let text = "L " + length + " mm is outside the printed range ";
        text += low + " to " + high;
        text += " mm for D " + size;
        return text + " mm " + page;
    }
    let lengths = table("sizes", size, "lengths");
    if listed(lengths, length) { return ""; }
    let text = "L " + length + " mm is not listed for D ";
    text += size + " mm " + page;
    text + "; listed: " + spelled(lengths)
}
fn size_fault(typ, size, bore, length) {
    let page = page_text(table("types", typ, "page"));
    let bores = table("sizes", size, "bores");
    if bores == () {
        let text = "D " + size + " mm is not listed ";
        text += page + "; listed: ";
        return text + spelled(table("lists", "sizes", "items"));
    }
    let sizes = table("types", typ, "sizes");
    if !listed(sizes, size) {
        let text = "D " + size + " mm is not offered for ";
        text += typ + " " + page;
        return text + "; offered: " + spelled(sizes);
    }
    if !listed(bores, bore) {
        let text = "d " + bore + " mm is not listed for D ";
        text += size + " mm " + page;
        return text + "; listed: " + spelled(bores);
    }
    length_fault(typ, size, length, page)
}
fn alteration_fault(typ, alt) {
    if alt == "" { return ""; }
    let types = table("alterations", alt, "types");
    if types == () {
        let text = "alteration " + alt + " is not printed ";
        text += page_text(table("lists", "alteration_page", "items"));
        return text + "; printed, one per code: " + spelled(table("lists", "alterations", "items"));
    }
    if listed(types, typ) { return ""; }
    let text = alt + " is not offered for " + typ + " ";
    text += page_text(table("alterations", alt, "page"));
    text + "; offered for: " + spelled(types)
}
fn hint(typ, size, bore, length, alt) {     // the type printed for the same roller with the other choice of lengths, when it has the code
    let other = table("types", typ, "pair");
    if other == "none" { return ""; }
    if size_fault(other, size, bore, length) != "" { return ""; }
    if alteration_fault(other, alt) != "" { return ""; }
    "; offered: " + spell(other, size, bore, length, alt)
}
fn problem(typ, size, bore, length, alt) {
    let name = spell(typ, size, bore, length, alt);
    let fault = size_fault(typ, size, bore, length);
    if fault != "" {
        fault += hint(typ, size, bore, length, alt);
        return name + ": " + fault;
    }
    fault = alteration_fault(typ, alt);
    if fault == "" { return ""; }
    name + ": " + fault
}
fn unknown(text) {
    refuse("invalid", "`" + text + "` is not a MISUMI ROLSN tapped roller ordering code");
}
fn offered(typ, size, bore, length, alt) {  // the code, or "" when the page does not offer it
    for text in [size, bore, length] { if text.starts_with("0") { return ""; } }
    if problem(typ, size, bore, length, alt) != "" { return ""; }
    spell(typ, size, bore, length, alt)
}
fn suggest(typ, a, b, alt) {                // one hyphen is missing: names every real code with one more; always refuses
    let found = [];
    for i in 1..a.len() {
        let head = a.sub_string(0, i);
        let tail = a.sub_string(i);
        let code = offered(typ, head, tail, b, alt);
        if code != "" { found.push(code); }
    }
    for i in 1..b.len() {
        let head = b.sub_string(0, i);
        let tail = b.sub_string(i);
        let code = offered(typ, a, head, tail, alt);
        if code != "" { found.push(code); }
    }
    let whole = typ + a + "-" + b;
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
fn glued(typ, size, bore, length, alt) {    // the hyphen before the alteration is missing; always refuses
    let run = spell(typ, size, bore, length, "") + alt;
    let code = offered(typ, size, bore, length, alt);
    if code == "" { unknown(run); }
    refuse("invalid", run + ": did you mean " + code + "?");
}
fn describe(typ, number, relief, crowned, lined) {
    let desc = "MISUMI " + number + " roller, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". D, d and L are drawn at their nominal values.";
    if lined { desc += " The lining is a body of its own."; }
    if crowned { desc += " The crown is drawn as a circular arc: 0.3 mm lower on the radius at both ends."; }
    if relief { desc += " The relief d + 1 between the two bore lengths of 2 x d is drawn; the catalog says that some rollers have none."; }
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn row_name(lined, size, bore, alt) {
    let row = "C-";
    if lined { row = "U-"; }
    row += size + "-" + bore;
    if alt == "MC" { row += "-MC"; }
    row
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let alt = "";
    if fields.alt != () { alt = fields.alt.to_upper(); }
    if fields.run_a != () { suggest(typ, fields.run_a.to_string(), fields.run_b.to_string(), alt); }
    let size = fields.size.to_string();
    let bore = fields.bore.to_string();
    let length = fields.length_mm.to_string();
    if fields.glued != () { glued(typ, size, bore, length, fields.glued.to_string()); }
    let wrong = problem(typ, size, bore, length, alt);
    if wrong != "" { refuse("invalid", wrong); }

    let long = parse_float(length);
    let lands = 2.0 * tnum("drawing", "bore_land", "value") * parse_float(bore);
    let relief = long > lands;
    let relief_len = 1.0;
    if relief { relief_len = long - lands; }
    let lined = table("types", typ, "lined") == "yes";
    let crowned = table("types", typ, "shape") == "crowned";
    let number = spell(typ, size, bore, length, alt);
    let shown_alt = "NONE";
    if alt != "" { shown_alt = alt; }
    let relief_on = 0;
    if relief { relief_on = 1; }
    let surface = table("types", typ, "surface");
    let hardness = table("types", typ, "hardness");
    if alt == "UDC" { surface = table("lists", "antistatic", "items"); }
    let desc = describe(typ, number, relief, crowned, lined);
    let params = #{ part_type: typ, size_code: size, bore_code: bore, length_code: length, alt_code: shown_alt, length: long, relief: relief_on, relief_len: relief_len };
    let props = #{ part_number: number, material: table("types", typ, "core"), surface: surface, hardness: hardness, l_tolerance: table("lists", "l_tolerance", "items"), description: desc };
    #{ configuration: row_name(lined, size, bore, alt), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let out = #{ part_type: parameters.part_type, size: parse_int(parameters.size_code), bore: parse_int(parameters.bore_code), length_mm: parse_int(parameters.length_code) };
    if parameters.alt_code != "NONE" { out.alt = parameters.alt_code; }
    out
}
