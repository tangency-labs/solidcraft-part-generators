// MISUMI UL and UTT stainless round wire springs: MISUMI 2019 US catalog pp.2540 and 2541. A code is <type><D>-<L>.
fn cell(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let name = tbl;
        name += "/" + row;
        name += "/" + col;
        refuse("invalid", "a table value the reader needs is missing: " + name + " has no value");
    }
    value
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn number_like(text) {                  // 1 to 3 digits without a leading zero
    if text == "" || text.len() > 3 || text.starts_with("0") { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn extra_like(text) {
    if text == "" || text.len() > 6 { return false; }
    for c in text.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.".contains(c)) { return false; } }
    true
}
// [D, L, the suffix or ""] of the text after the type; () when it is not written like that.
fn shaped(rest) {
    let parts = rest.split("-");
    if parts.len() < 2 || parts.len() > 3 { return (); }
    if !number_like(parts[0]) || !number_like(parts[1]) { return (); }
    let extra = "";
    if parts.len() == 3 {
        extra = parts[2];
        if !extra_like(extra) { return (); }
    }
    [parts[0], parts[1], extra]
}
fn page_of(typ) {
    if typ == "UL" { return "(2019 US catalog p.2540)"; }
    "(2019 US catalog p.2541)"
}
fn offered(typ, d, length) {
    let diameters = cell("lists", typ, "items");
    if !listed(diameters, d) { return false; }
    let key = typ + "-";
    key += d;
    listed(cell("lists", key, "items"), length)
}
fn size_problem(typ, name, d, length) {
    let diameters = cell("lists", typ, "items");
    if !listed(diameters, d) {
        let text = name + ": D " + d + " mm is not offered as " + typ + " ";
        text += page_of(typ) + "; offered: " + spelled(diameters);
        let other = "UL";
        if typ == "UL" { other = "UTT"; }
        if offered(other, d, length) {
            text += "; " + other + d + "-";
            text += length + " is offered";
        }
        return text;
    }
    if offered(typ, d, length) { return ""; }
    let key = typ + "-";
    key += d;
    let text = name + ": L " + length + " mm is not listed for D ";
    text += d + " mm " + page_of(typ);
    text + "; listed: " + spelled(cell("lists", key, "items"))
}
fn problem(typ, name, parts) {
    let wrong = size_problem(typ, name, parts[0], parts[1]);
    if wrong != "" { return wrong; }
    let base = typ + parts[0];
    base += "-" + parts[1];
    if parts[2] == "LKC" {
        let text = name + ": the alteration LKC, a tighter length and spring constant tolerance, is printed ";
        text += page_of(typ) + " but not modeled; without it: ";
        return text + base;
    }
    if parts[2] != "" {
        let text = name + ": " + parts[2] + " is not a printed option (2019 US catalog p.2540); without it: ";
        return text + base;
    }
    ""
}
// A suggestion is a code with one hyphen added that the reader accepts.
fn accepts(typ, rest) {
    let parts = shaped(rest);
    if parts == () || parts[2] != "" { return false; }
    offered(typ, parts[0], parts[1])
}
fn no_leading_zero(text) {
    for i in 1..text.len() {
        if text.sub_string(i - 1, 2) != "-0" { continue; }
        if text.len() <= i + 1 { continue; }
        let next = text.sub_string(i + 1, 1);
        if "0123456789".contains(next) { return false; }
    }
    true
}
fn suggestions(typ, rest) {
    let code = typ + rest;
    let out = [];
    for i in 1..code.len() {
        if code.sub_string(i - 1, 1) == "-" || code.sub_string(i, 1) == "-" { continue; }
        let candidate = code.sub_string(0, i);
        candidate += "-" + code.sub_string(i);
        if !candidate.starts_with(typ) || !no_leading_zero(candidate) { continue; }
        if accepts(typ, candidate.sub_string(typ.len())) { out.push(candidate); }
    }
    out
}
fn misread(typ, rest) {
    let names = suggestions(typ, rest);
    if names.len() > 0 {
        let text = "";
        for i in 0..names.len() {
            if i > 0 && i + 1 < names.len() { text += ", "; }
            if i > 0 && i + 1 == names.len() { text += " or "; }
            text += names[i];
        }
        refuse("invalid", typ + rest + ": did you mean " + text + "?");
    }
    let text = "`" + typ + rest;
    refuse("invalid", text + "` is not a MISUMI UL and UTT round wire spring ordering code");
}
fn about(typ, key) {
    let desc = "MISUMI " + key + " stainless compression spring, 2019 US catalog " + page_of(typ);
    let ground = cell("sizes", key, "ground") == "yes";
    desc += ". Outside diameter D, free length L and wire d as printed. The turns are not printed; derived as solid length / d";
    if !ground { desc += " - 1"; }
    desc += ". Drawn as an open right-hand helix; the closed";
    if ground { desc += " and ground"; }
    desc += " ends are not modeled.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
// Wire diameters of the solid length beyond the turns (data/ends.csv).
fn end_wires(key) {
    if cell("sizes", key, "ground") == "yes" { return 0.0; }
    1.0
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.joined.to_upper();
    let parts = shaped(rest);
    if parts == () { misread(typ, rest); }
    let wrong = problem(typ, typ + rest, parts);
    if wrong != "" { refuse("invalid", wrong); }
    let size = parts[0] + "-";
    size += parts[1];
    let key = typ + size;
    let params = #{ part_type: typ, size_code: size, outer_d: cell("sizes", key, "D").to_float(), length: cell("sizes", key, "L").to_float(),
                    wire: cell("sizes", key, "d").to_float(), solid: cell("sizes", key, "solid").to_float(), end_wires: end_wires(key) };
    let props = #{ part_number: key, material: cell("types", typ, "material"), description: about(typ, key) };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.size_code }
}
