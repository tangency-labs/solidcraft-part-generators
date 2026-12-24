// MISUMI DGSF, DGM and DGMS sensor flag rods (K: black oxide): MISUMI 2019 US catalog p.2166. One row per form and M; L and S are read here.
// The checker's reader (src/catalogue.py) gives the same words.
fn cell(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let name = tbl;
        name += "/" + row;
        name += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn whole(tbl, row, col) { parse_int(cell(tbl, row, col)) }
fn written(rest) {                      // one separator between the type and the size is accepted
    let text = rest.to_string().to_upper();
    if text.starts_with("-") || text.starts_with(".") { return text.sub_string(1); }
    text
}
fn counted(text) {                      // 0 to 9999 without a leading zero
    if text == "" || text.len() > 4 { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    text == "0" || !text.starts_with("0")
}
fn cite(typ) { " (2019 US catalog p." + cell("types", typ, "page") + ")" }
fn is_written(typ, parts) {
    let wanted = 2;
    if cell("types", typ, "base") == "DGMS" { wanted = 3; }
    if parts.len() != wanted { return false; }
    for part in parts { if !counted(part) { return false; } }
    true
}
fn length_problem(code, typ, row, length) {
    let low = whole("rods", row, "L_min");
    let high = whole("rods", row, "L_max");
    if length >= low && length <= high && length % 5 == 0 { return ""; }
    let text = code + ": L " + length;
    text += " is not offered; printed for M" + cell("rods", row, "M");
    text += ": " + low;
    text += " to " + high;
    text + " mm in 5 mm steps" + cite(typ)
}
fn problem(code, typ, parts) {
    if !is_written(typ, parts) {
        let text = code + ": write " + cell("types", typ, "form");
        return text + " in whole mm" + cite(typ);
    }
    let row = cell("types", typ, "base") + parts[0];
    if table("rods", row, "M") == () {
        let text = code + ": M" + parts[0];
        text += " is not offered for " + typ;
        return text + "; printed: M10, M12, M16" + cite(typ);
    }
    let length = parse_int(parts[1]);
    let wrong = length_problem(code, typ, row, length);
    if wrong != "" || parts.len() == 2 { return wrong; }
    let last = length - whole("drawing", "rod_flat", "value");
    if parse_int(parts[2]) <= last { return ""; }
    let text = code + ": S " + parts[2];
    text += " is not offered; printed: 0 to L - 10, here " + last;
    text + " mm" + cite(typ)
}
fn description(code, typ) {
    let text = "MISUMI " + code + " sensor flag rod, 2019 US catalog p.";
    text += cell("types", typ, "page");
    text += ". The thread is cosmetic and the end chamfers, drawn without a size, are not modeled.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = written(fields.rest);
    let parts = rest.split("-");
    let code = typ + rest;
    let wrong = problem(code, typ, parts);
    if wrong != "" { refuse("invalid", wrong); }
    let base = cell("types", typ, "base");
    let row = base + parts[0];
    let length = parse_int(parts[1]);
    let tail = whole("rods", row, "tail");
    let run = length;                   // DGM and DGMS are threaded over the whole length
    if tail > 0 { run = tail; }
    let flat = 0;
    if base == "DGSF" { flat = length - whole("drawing", "dgsf_flat_gap", "value") - whole("drawing", "rod_flat", "value"); }
    if base == "DGMS" { flat = parse_int(parts[2]); }
    let params = #{ part_type: typ, length: length, tail: tail, thread_len: run, flat_x: flat };
    let props = #{ part_number: code, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"),
                   description: description(code, typ) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let base = cell("rods", configuration, "base");
    let rest = cell("rods", configuration, "M") + "-";
    rest += parameters.length.to_int().to_string();
    if base == "DGMS" { rest += "-" + parameters.flat_x.to_int().to_string(); }
    #{ part_type: parameters.part_type.to_string(), rest: rest }
}
