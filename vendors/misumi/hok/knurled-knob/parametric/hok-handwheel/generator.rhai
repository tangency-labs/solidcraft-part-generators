// Knurled handwheels: MISUMI 2019 US catalog p.3210. One row per D, kind of bore and thread, with and without handle.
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
fn number(text) {                       // digits without a leading zero
    if text == "" || text.starts_with("0") { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn also(typ, rest) {                    // names the code when the page offers it
    if typ == () || problem(typ, rest) != "" { return ""; }
    "; " + typ + rest + " is offered"
}
fn suggest(typ, rest, text) {           // the code it stands for when only one hyphen is missing, else the reason
    if !text.starts_with("~") { return text; }
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let head = rest.sub_string(0, i);
        let tail = rest.sub_string(i);
        if head.ends_with("-") || tail.starts_with("-") { continue; }
        let code = head + "-" + tail;
        if problem(typ, code) != "" { continue; }
        if names != "" && last != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" {
        if text != "~" { return text.sub_string(1); }
        return "`" + typ + rest + "` is not a MISUMI knurled handwheel or knurled knob ordering code";
    }
    if names != "" { names += " or "; }
    typ + rest + ": did you mean " + names + last + "?"
}
fn wheel_page() { "(2019 US catalog p.3210)" }
fn altered(text) {                      // HC10: two letters and a number
    if text.len() < 3 || !listed("HC|KC|SC", text.sub_string(0, 2)) { return false; }
    number(text.sub_string(2))
}
fn bore_text(name, d, bore) {
    let text = name + ": d " + bore + " mm is not listed for D ";
    text += d + " mm " + wheel_page();
    text + "; listed: "
}
fn problem(typ, rest) {                 // "" when the page offers the code; "~" first when a hyphen may be missing
    let wrong = steel_problem(typ, rest);
    if wrong != "" { return wrong; }
    let parts = rest.split("-");
    let d = parts[0];
    if !number(d) { return "~"; }
    let items = table("lists", "D", "items");
    if !listed(items, d) {
        let text = "~" + typ + rest + ": D " + d;
        text += " mm is not listed for " + typ + " ";
        text += wheel_page() + "; listed: ";
        return text + spelled(items);
    }
    let name = typ + rest;
    if parts.len() == 1 { return ""; }
    if parts.len() == 2 && altered(parts[1]) { return altered_problem(typ, d, parts[1], name); }
    if parts.len() > 3 || !number(parts[1]) { return "~"; }
    if parts.len() == 2 { return bore_problem(typ, d, parts[1], name); }
    if !altered(parts[2]) { return "~"; }
    name + ": an alteration takes the place of d " + wheel_page() + also(typ, d + "-" + parts[2])
}
fn steel_problem(typ, rest) {           // HBKS: the page has a dash for it
    if typ != "HBK" || !rest.starts_with("S") || rest.len() < 2 { return ""; }
    if !number(rest.sub_string(1, 1)) { return ""; }
    let text = "HBK" + rest + ": a stainless steel handwheel with handle and without tap is not offered ";
    text + wheel_page() + also("HBKNS", rest.sub_string(1))
}
fn bore_problem(typ, d, bore, name) {
    let small = table("sizes", d, "d_star").to_string();
    let usual = table("sizes", d, "d_std").to_string();
    if bore == usual { return ""; }
    let free = table("types", typ, "small_d") == "yes";
    if bore == small && free { return ""; }
    if bore == small {
        let text = name + ": d " + bore + " mm is printed for HOK and HOKN only ";
        text += wheel_page() + "; " + typ;
        text += d + "-" + usual;
        return text + " is offered";
    }
    let text = bore_text(name, d, bore);
    if free { text += small + ", "; }
    text + usual
}
fn altered_problem(typ, d, alt, name) {
    let letters = alt.sub_string(0, 2);
    let value = parse_float(alt.sub_string(2));
    if letters == "KC" {
        if listed(table("sizes", d, "KC_list"), alt.sub_string(2)) { return ""; }
        let text = name + ": KC " + alt.sub_string(2);
        text += " mm is not listed for D " + d + " mm ";
        text += wheel_page() + "; listed: ";
        return text + spelled(table("sizes", d, "KC_list"));
    }
    if value < tnum("sizes", d, letters + "_min") || value > tnum("sizes", d, letters + "_max") {
        let text = name + ": " + letters + " " + alt.sub_string(2);
        text += " mm is outside the printed range " + table("sizes", d, letters + "_min").to_string();
        text += " to " + table("sizes", d, letters + "_max").to_string();
        return text + " mm for D " + d + " mm " + wheel_page();
    }
    ""
}
fn kind_of(typ, d, second) {            // the kind of bore and thread: part of the row name
    if second.starts_with("HC") { return "HC-M" + table("taps", second.sub_string(2), "M").to_string(); }
    if second.starts_with("KC") {
        let key = d + "-" + second.sub_string(2);
        return "KC-M" + table("keyways", key, "M").to_string();
    }
    if second.starts_with("SC") {
        if table("types", typ, "tapped") == "yes" { return "SC-tap"; }
        return "SC";
    }
    if table("types", typ, "tapped") == "yes" { return "tap"; }
    "plain"
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.rest.to_upper();
    let wrong = problem(typ, rest);
    if wrong != "" { refuse("invalid", suggest(typ, rest, wrong)); }
    let parts = rest.split("-");
    let d = parts[0];
    let second = table("sizes", d, "d_std").to_string();
    if parts.len() == 2 { second = parts[1]; }
    let written = d + "-" + second;
    let row = d + "-" + kind_of(typ, d, second);
    if table("types", typ, "handle") == "with" { row += "-handle"; }
    let bore = tnum("sizes", d, "d_std");
    let square = 10.0;
    if number(second) { bore = parse_float(second); }
    if second.starts_with("HC") { bore = parse_float(second.sub_string(2)); }
    if second.starts_with("SC") { square = parse_float(second.sub_string(2)); }
    let key_b = 4.0;                    // the keyway is off for every other code
    let key_top = 6.3826;
    if second.starts_with("KC") {
        bore = parse_float(second.sub_string(2));
        let key = d + "-" + second.sub_string(2);
        key_b = tnum("keyways", key, "b");
        key_top = tnum("keyways", key, "top");
    }
    let corner = tnum("corners", square.to_int().to_string(), "C");
    let desc = "MISUMI " + typ + written + " knurled handwheel, 2019 US catalog p.3210. The knurl is not modeled: ";
    desc += "the rim is a plain cylinder of the printed D. Chamfers, rounds, the drill point of a blind bore, the handle screw and the set screw are left out. ";
    desc += "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, rest: written, bore_d: bore, square: square, square_c: corner, key_b: key_b, key_top: key_top };
    let props = #{ part_number: typ + written, material: table("types", typ, "material"), surface: table("types", typ, "surface"), handle_material: table("types", typ, "handle_material"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
