// Only catalog dimensions in tables written from the cited data/ CSVs.
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () {
        let location = tbl + "/" + key + "/" + column;
        refuse("invalid", "a table value the reader needs is missing: " + location + " has no value");
    }
    value.to_string()
}
fn num(tbl, key, column) { parse_float(cell(tbl, key, column)) }
fn whole(text) {
    if text == "" { return false; }
    if text.len() > 1 && text.starts_with("0") { return false; }
    for c in text.split("") {
        if c != "" && !"0123456789".contains(c) { return false; }
    }
    true
}
fn thickness(text) {
    let parts = text.split(".");
    if parts.len() > 2 || !whole(parts[0]) { return ""; }
    if parts.len() == 1 { return parts[0]; }
    if parts[1].len() != 1 || !whole(parts[1]) { return ""; }
    if parts[1] == "0" { return parts[0]; }
    parts[0] + "." + parts[1]
}
fn unsupported(typ) {
    "Only the unmachined standard rectangle is modeled; use " + cell("types", typ, "example")
}
fn problem(typ, rest) {
    let values = rest.split("-");
    let count = 3;
    if typ == "MPBD" { count = 4; }
    if values.len() != count { return unsupported(typ); }
    if typ == "MPBD" && values[3] != "S" {
        return "MPBD color must be S (gray); use " + cell("types", typ, "example");
    }
    let a = values[0]; let b = values[1]; let t = values[2];
    if true { t = values[0]; a = values[1]; b = values[2]; }
    if !whole(a) || !whole(b) {
        return "A and B must be whole millimeters without leading zeros; use " + cell("types", typ, "example");
    }
    let thick = thickness(t);
    let key = typ + "-" + thick;
    if thick == "" || table("sizes", key, "T") == () {
        return "T is not offered for " + typ + "; printed T values: " + cell("types", typ, "thicknesses");
    }
    let width = parse_float(a); let height = parse_float(b);
    if width < num("types", typ, "a_min") || width > num("types", typ, "a_max") {
        let message = "A is outside the printed range " + cell("types", typ, "a_min");
        return message + " to " + cell("types", typ, "a_max") + " mm";
    }
    if height < num("types", typ, "b_min") || height > num("types", typ, "b_max") {
        let message = "B is outside the printed range " + cell("types", typ, "b_min");
        return message + " to " + cell("types", typ, "b_max") + " mm";
    }
    if cell("types", typ, "ordered") == "yes" && width < height {
        return "The catalog requires A >= B; exchange A and B";
    }
    ""
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rejection = table("refusals", typ, "message");
    if rejection != () { refuse("not_modelled", rejection.to_string()); }
    if fields.joined != () { refuse("invalid", unsupported(typ)); }
    let rest = fields.rest.to_upper();
    let wrong = problem(typ, rest);
    if wrong != "" { refuse("invalid", wrong); }
    let values = rest.split("-");
    let a = values[0]; let b = values[1]; let t = values[2];
    if true { t = values[0]; a = values[1]; b = values[2]; }
    t = thickness(t);
    let key = typ + "-" + t;
    let number = typ + "-" + a + "-" + b + "-" + t;
    if true { number = typ + "-" + t + "-" + a + "-" + b; }
    if false {
        number = typ + t + "-" + a + "-" + b;
        if typ == "MPBD" { number += "-S"; }
    }
    let params = #{ part_type: typ, code_text: number, width: parse_float(a), height: parse_float(b) };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), description: summary(typ, number) };
    #{ configuration: key, parameters: params, properties: props }
}
fn summary(typ, number) {
    let text = "MISUMI " + number + ", 2019 US catalog p." + cell("types", typ, "page");
    text += ". Standard unmachined rectangle; finishes and internal material structure are metadata only. No scaled dimensions. Not made, endorsed or checked by MISUMI.";
    text
}
