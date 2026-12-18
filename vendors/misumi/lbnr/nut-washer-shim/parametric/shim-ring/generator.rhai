// CIMRS, CIMRB and CIMR shim rings: MISUMI 2019 US catalog p.2346, one row per type and d, the printed D and T lists per row.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    // Numeric table cells already carry a number; preserve its runtime type.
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
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let d = fields.d_code.to_string();
    let outer = fields.outer_code.to_string();
    let thick = fields.t_code.to_string();
    let key = typ + d;
    let page = table("types", typ, "page").to_string();
    let outers = table("shims", key, "D_list");
    if outers == () {
        let text = typ + d + ": not offered here; this generator models " + typ + " in ";
        text += table("types", typ, "sizes_text");
        text += " (2019 US catalog p." + page + ")";
        refuse("invalid", text);
    }
    if !listed(outers, outer) {
        let text = typ + d + "-" + outer + ": D " + outer + " mm is not listed for d " + d + " mm";
        text += " (2019 US catalog p." + page + "); listed: " + spelled(outers);
        refuse("invalid", text);
    }
    let thicks = table("shims", key, "T_list");
    if !listed(thicks, thick) {
        let text = typ + d + "-" + outer + "-" + thick + ": thickness " + thick + " mm is not listed";
        text += " (2019 US catalog p." + page + "); listed: " + spelled(thicks);
        refuse("invalid", text);
    }
    let desc = "MISUMI " + typ + " shim ring, 2019 US catalog p." + page;
    desc += ". Printed d, D and thickness T, sold individually; a plain flat ring, the printed tolerances and edges are not modeled. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, d_code: d, outer_code: outer, t_code: thick, outer_d: tnum("numbers", outer, "value"), thickness: tnum("numbers", thick, "value") };
    let props = #{ part_number: typ + d + "-" + outer + "-" + thick, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code, outer_code: parameters.outer_code, t_code: parameters.t_code }
}
