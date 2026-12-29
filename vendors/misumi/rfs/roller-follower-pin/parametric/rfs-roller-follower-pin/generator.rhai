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
    let page = " (2019 US catalog p.1086)";
    if !whole(value) { return code + ": use whole millimeters for length" + page; }
    let number = parse_float(value);
    if number < tnum("sizes", size, "low") || number > tnum("sizes", size, "high") {
        let text = code + ": length is outside the printed range ";
        text += cell("sizes", size, "low").to_string() + " to ";
        text += cell("sizes", size, "high").to_string();
        return text + page;
    }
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
    value = fields.value.to_upper();
    let alt = "";
    if fields.alt != () { alt = fields.alt.to_upper(); }
    let code = typ + size;
    code += "-" + value;
    if alt != "" { code += "-" + alt; }
    let wrong = problem(code, size, value, alt);
    if wrong != "" { refuse("invalid", wrong); }
    let params = #{ part_type: typ, size_code: size };
    params.length = parse_float(value);
    params.value_code = value;

    let props = #{ part_number: code, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), description: "MISUMI RFS flanged roller follower pins; 2019 US p.1086. Flange is at LEFT, x=0..T. L spans the inner flange face to the inner groove wall; overall length is T + L + M. M runs from the right end face to the inner groove wall and includes width m. Root R0.3 or less is omitted. Shaft uses the middle of the printed g6 limits. Groove d and m use their printed nominal values. Undimensioned end chamfers are omitted. Material and roughness are not checked; retaining rings are not included. Not made, endorsed or checked by MISUMI." };
    #{ configuration: size, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let out = #{ part_type: parameters.part_type, size: parameters.size_code };
    out.value = parameters.value_code;

    out
}
