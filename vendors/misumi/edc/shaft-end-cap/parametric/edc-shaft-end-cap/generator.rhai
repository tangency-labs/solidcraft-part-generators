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
fn problem(code, size, value, alt) {
    let page = " (2019 US catalog p.1056)";
    if alt != "" {
        let end = code.len() - alt.len() - 1;
        let base = code.sub_string(0, end);
        let text = code + ": option " + alt + " is not printed; use ";
        return text + base + page;
    }

    ""
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size.to_string();
    let value = "";

    let alt = "";
    if fields.alt != () { alt = fields.alt.to_upper(); }
    let code = typ + size;
    if alt != "" { code += "-" + alt; }
    let wrong = problem(code, size, value, alt);
    if wrong != "" { refuse("invalid", wrong); }
    let params = #{ part_type: typ, size_code: size };

    let props = #{ part_number: code, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), description: "MISUMI EDC shaft end caps; 2019 US p.1056. Recess opens on the right (x=T); its floor is x=T-F. Ds is a reference rim diameter. R0.5max at the internal root is omitted. Surface roughness and finish are not checked; no screws are included. Not made, endorsed or checked by MISUMI." };
    #{ configuration: size, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let out = #{ part_type: parameters.part_type, size: parameters.size_code };

    out
}
