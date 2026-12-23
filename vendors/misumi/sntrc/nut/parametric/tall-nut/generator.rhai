// MISUMI tall nuts (NT, SNT, NTFL, NTFLS), 2019 US catalog p.2430 and p.2431.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () || value.to_string() == "" {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn tnum(tbl, key, column) { parse_float(cell(tbl, key, column)) }
fn digits(text) {
    if text == "" || text.len() > 4 { return false; }
    for letter in text.chars() {
        let one = letter.to_string();
        if !"0123456789".contains(one) { return false; }
    }
    true
}
fn split_on(text, mark) {
    let parts = [];
    for part in text.split(mark) { parts.push(part); }
    parts
}
fn number(text) {
    let parts = split_on(text, ".");
    if parts.len() == 1 { return digits(parts[0]); }
    parts.len() == 2 && digits(parts[0]) && digits(parts[1])
}
fn whole_of(text) {
    let whole = text;
    while whole.len() > 1 && whole.starts_with("0") { whole = whole.sub_string(1); }
    whole
}
fn part_of(text) {
    let part = text;
    while part.ends_with("0") { part = part.sub_string(0, part.len() - 1); }
    part
}
fn plain(text) {
    let parts = split_on(text, ".");
    let whole = whole_of(parts[0]);
    if parts.len() == 1 { return whole; }
    let part = part_of(parts[1]);
    if part == "" { return whole; }
    whole + "." + part
}
fn listed(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn offered(items, wanted) {
    for item in items.to_string().split("|") {
        if item == wanted { return true; }
    }
    false
}
fn joined(names) {
    let text = names[0];
    for i in 1..names.len() {
        if i == names.len() - 1 { text += " or "; } else { text += ", "; }
        text += names[i];
    }
    text
}
fn shaped(rest, form) {
    let parts = split_on(rest, "-");
    if parts.len() != split_on(form, "-").len() { return false; }
    for part in parts {
        if !number(part) { return false; }
    }
    true
}
fn written(rest) {
    let text = "";
    for part in split_on(rest, "-") {
        if text != "" { text += "-"; }
        text += plain(part);
    }
    text
}
fn outside(key, length) {
    if length.contains(".") { return true; }
    let value = parse_int(length);
    value < tnum("sizes", key, "L_min") || value > tnum("sizes", key, "L_max")
}
// The rule on the second and third number of a code that is offered with M; () when it keeps it.
fn limits(typ, key, parts) {
    let text = typ + written_parts(parts);
    let form = cell("lists", typ, "form");
    let M = plain(parts[0]);
    if form == "<M>-<L>" && outside(key, plain(parts[1])) {
        let message = text + ": M " + M + " is offered with L " + cell("sizes", key, "L_min");
        message += " to " + cell("sizes", key, "L_max");
        return message + " mm in 1 mm steps";
    }
    if form != "<M>-<D>-<T>" { return (); }
    let D = cell("sizes", key, "D");
    if plain(parts[1]) != D { return text + ": M " + M + " is offered with D " + D; }
    let thick = cell("sizes", key, "T_list");
    if !offered(thick, plain(parts[2])) {
        return text + ": M " + M + " is offered with T " + listed(thick);
    }
    ()
}
fn written_parts(parts) {
    let text = "";
    for part in parts {
        if text != "" { text += "-"; }
        text += part;
    }
    text
}
// The first rule a whole code breaks; () when the generator makes it.
fn reading(typ, rest) {
    let text = typ + rest;
    let page = " (2019 US catalog p." + cell("types", typ, "page") + ")";
    let form = cell("lists", typ, "form");
    if !shaped(rest, form) {
        let usage = typ + " is ordered as " + typ + form;
        return #{ message: usage + page, unknown: true };
    }
    let parts = split_on(rest, "-");
    let M = plain(parts[0]);
    let key = typ + M;
    if table("sizes", key, "row") == () {
        let message = text + ": " + typ + " is offered with M " + listed(table("lists", typ, "items"));
        return #{ message: message + page, unknown: false };
    }
    let wrong = limits(typ, key, parts);
    if wrong != () { return #{ message: wrong + page, unknown: false }; }
    let size = written(rest);
    if rest != size {
        let message = text + ": the catalog writes this size " + size;
        return #{ message: message + "; did you mean " + typ + size + "?", unknown: false };
    }
    ()
}
fn suggest(typ, rest) {                    // one hyphen is missing: name the codes it stands for, when any
    let codes = [];
    for i in 1..rest.len() {
        let changed = rest.sub_string(0, i) + "-" + rest.sub_string(i);
        if reading(typ, changed) != () { continue; }
        codes.push(typ + changed);
    }
    if codes.len() == 0 { return false; }
    refuse("invalid", typ + rest + ": did you mean " + joined(codes) + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.rest.to_upper();
    let found = reading(typ, rest);
    if found != () {
        if found.unknown { suggest(typ, rest); }
        refuse("invalid", found.message);
    }
    let code = typ + rest;
    let parts = split_on(rest, "-");
    let key = typ + parts[0];
    let length = 0.0;
    if parts.len() == 2 { length = parse_float(parts[1]); } else { length = tnum("sizes", key, "H"); }
    let designation = cell("sizes", key, "thread");
    let surface = cell("types", typ, "surface");
    if surface == "-" { surface = "NONE"; }
    let hardness = cell("types", typ, "hardness");
    if hardness == "-" { hardness = "NONE"; }
    let desc = "MISUMI " + code + " nut, " + cell("types", typ, "note");
    desc += ", " + designation + " thread, 2019 US catalog p." + cell("types", typ, "page") + ".";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size: rest, length: length };
    let props = #{ part_number: code, material: cell("types", typ, "material"), surface: surface, hardness: hardness, thread_size: designation, description: desc };
    #{ configuration: cell("sizes", key, "row"), parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.size }
}
