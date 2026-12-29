// Independent code reading; all dimensions are in the cited data-derived tables.
fn cell(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let where = tbl + "/" + row;
        where += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + where);
    }
    value
}
fn tnum(tbl, row, col) {
    let value = cell(tbl, row, col);
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn whole(text) {
    if text == "" || text.len() > 3 || text.starts_with("0") { return false; }
    for c in text.split("") {
        if c != "" && !"0123456789".contains(c) { return false; }
    }
    true
}
fn tenth(text) {
    let parts = text.split(".");
    if parts.len() > 2 || !whole(parts[0]) { return false; }
    if parts.len() == 1 { return true; }
    parts[1].len() == 1 && "0123456789".contains(parts[1])
}
fn problem(code, size, value, alt) {
    let page = " (2019 US catalog p.951)";
    if !tenth(value) { return code + ": use 0.1 mm steps for length" + page; }
    let number = parse_float(value);
    if number < tnum("sizes", size, "low") || number > tnum("sizes", size, "high") {
        let text = code + ": length is outside the printed range ";
        text += cell("sizes", size, "low").to_string() + " to ";
        text += cell("sizes", size, "high").to_string();
        return text + page;
    }
    if alt != "DKC" {
        let base = code;
        if alt != "" { let end = code.len() - alt.len() - 1; base = code.sub_string(0, end); }
        let text = code + ": only the DKC h6 version is modeled; use ";
        return text + base + "-DKC" + page;
    }

    ""
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size.to_string();
    let value = "";
    value = fields.value.to_upper();
    let alt = "";
    if fields.alt != () { alt = fields.alt.to_upper(); }
    let code = typ + "AA-D" + size + "-L" + value;
    if alt != "" { code += "-" + alt; }
    let wrong = problem(code, size, value, alt);
    if wrong != "" { refuse("invalid", wrong); }
    let params = #{ part_type: typ, size_code: size };
    params.length = parse_float(value);
    params.value_code = value;
    params.alt_code = "DKC";

    let props = #{ part_number: code, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), description: "MISUMI FCL AA plain pivot pins; 2019 US p.951. Only AA pins with DKC (h6) are offered; base g6 pins and ends B through H are not modeled. Optional centering holes, identification grooves and unspecified edge breaks are omitted. Nominal D is permitted by h6; its numeric tolerance band, roughness, hardness and finish are not checked. Not made, endorsed or checked by MISUMI." };
    #{ configuration: size, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let out = #{ part_type: parameters.part_type, size: parameters.size_code };
    out.value = parameters.value_code;
    out.alt = "DKC";
    out
}
