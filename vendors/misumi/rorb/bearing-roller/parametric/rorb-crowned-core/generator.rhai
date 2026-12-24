// MISUMI ROCRB rollers with bearings, crowned, without a lining: the ordering code of 2019 US p.1148, checked against the printed lists.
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
fn spell(typ, size, length, alt) {
    let code = typ + size;
    code += "-" + length;
    if alt != "" { code += "-" + alt; }
    code
}
// Why the catalog does not offer the sizes, or "" when it does. The checker gives the same words (src/catalogue.py).
fn length_fault(typ, size, length, page) {
    let key = table("types", typ, "group") + "-" + size;
    let lengths = table("sizes", key, "lengths").to_string();
    if lengths == "range" {
        let low = table("sizes", key, "l_min").to_string();
        let high = table("sizes", key, "l_max").to_string();
        let value = parse_int(length);
        if value >= parse_int(low) && value <= parse_int(high) { return ""; }
        let text = "L " + length + " mm is outside the range ";
        text += low + " to " + high;
        text += " mm that both pages print for " + typ + size;
        return text + " (2019 US catalog pp.1148-1149)";
    }
    if listed(lengths, length) { return ""; }
    let text = "L " + length + " mm is not listed for ";
    text += typ + size + " " + page;
    text + "; listed: " + spelled(lengths)
}
fn size_fault(typ, size, length) {
    let page = page_text(table("types", typ, "page"));
    let sizes = table("types", typ, "sizes");
    if listed(sizes, size) { return length_fault(typ, size, length, page); }
    let text = "No. " + size + " is not offered for ";
    text += typ + " " + page;
    text + "; offered: " + spelled(sizes)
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
    text + "; " + table("alterations", alt, "why_not")
}
fn hint(typ, size, length, alt) {           // the type printed for the same roller with the other choice of lengths, when it has the code
    let other = table("types", typ, "pair");
    if other == "none" { return ""; }
    if size_fault(other, size, length) != "" { return ""; }
    if alteration_fault(other, alt) != "" { return ""; }
    "; offered: " + spell(other, size, length, alt)
}
fn problem(typ, size, length, alt) {
    let name = spell(typ, size, length, alt);
    let fault = size_fault(typ, size, length);
    if fault != "" { return name + ": " + fault + hint(typ, size, length, alt); }
    fault = alteration_fault(typ, alt);
    if fault == "" { return ""; }
    name + ": " + fault
}
fn unknown(text) {
    refuse("invalid", "`" + text + "` is not a MISUMI RORB roller with bearings ordering code");
}
fn suggest(typ, run, alt) {                 // the hyphen before L is missing: names every real code with it; always refuses
    let found = [];
    for i in 1..run.len() {
        let head = run.sub_string(0, i);
        let tail = run.sub_string(i);
        if !tail.starts_with("0") && problem(typ, head, tail, alt) == "" { found.push(spell(typ, head, tail, alt)); }
    }
    let whole = typ + run;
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
fn glued(typ, size, length, alt) {          // the hyphen before the alteration is missing; always refuses
    let run = spell(typ, size, length, "") + alt;
    if problem(typ, size, length, alt) != "" { unknown(run); }
    refuse("invalid", run + ": did you mean " + spell(typ, size, length, alt) + "?");
}
fn describe(typ, number, key, alt) {
    let desc = "MISUMI " + number + " roller, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". Two bearings " + table("sizes", key, "bearing") + " of ";
    if alt == "SB" { desc += "stainless steel"; } else { desc += table("types", typ, "bearing"); }
    desc += ", each drawn as a plain ring and a body of its own.";
    if table("types", typ, "shape") == "crowned" { desc += " The crown is drawn as a circular arc: 0.3 mm lower on the radius at both ends."; }
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let alt = "";
    if fields.alt != () { alt = fields.alt.to_upper(); }
    if fields.run != () { suggest(typ, fields.run.to_string(), alt); }
    let size = fields.size.to_string();
    if fields.wide != () { size += "A"; }
    let length = fields.length_mm.to_string();
    if fields.glued != () { glued(typ, size, length, fields.glued.to_string()); }
    let wrong = problem(typ, size, length, alt);
    if wrong != "" { refuse("invalid", wrong); }

    let number = spell(typ, size, length, alt);
    let key = table("types", typ, "group") + "-" + size;
    let row = table("types", typ, "prefix") + "-" + size;
    let shown_alt = "NONE";
    if alt != "" { shown_alt = alt; }
    let surface = table("types", typ, "surface");
    if alt == "UDC" { surface = table("lists", "antistatic", "items"); }
    let desc = describe(typ, number, key, alt);
    let params = #{ part_type: typ, size_code: size, length_code: length, alt_code: shown_alt, length: parse_float(length) };
    let props = #{ part_number: number, material: table("types", typ, "core"), surface: surface, hardness: table("types", typ, "hardness"), l_tolerance: table("lists", "l_tolerance", "items"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let size = parameters.size_code.to_string();
    let wide = size.ends_with("A");
    if wide { size = size.sub_string(0, size.len() - 1); }
    let out = #{ part_type: parameters.part_type, size: parse_int(size), length_mm: parse_int(parameters.length_code) };
    if wide { out.wide = "A"; }
    if parameters.alt_code != "NONE" { out.alt = parameters.alt_code; }
    out
}
