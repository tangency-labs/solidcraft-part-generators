// MISUMI TBN and TUN endless timing belts, 2019 US catalog pp.1434-1435: offered where the page prints a dot.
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
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn has(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn family_of(text) {
    for family in ["MXL", "XL", "L", "H"] {
        if text.ends_with(family) { return family; }
    }
    ""
}
// <belt number><type>-<width code>; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() != 2 { return (); }
    let family = family_of(parts[0]);
    if family == "" { return (); }
    let number = parts[0].sub_string(0, parts[0].len() - family.len());
    if !digits(number) || number.starts_with("0") || number.len() < 2 || number.len() > 4 { return (); }
    let width = parts[1];
    if !digits(width) || width.len() < 2 || width.len() > 4 { return (); }
    #{ number: number, family: family, width: width }
}
fn page_of(family) {
    if family == "MXL" { return "1434"; }
    "1435"
}
fn nearest(maker, number, family, width) {
    let row = maker + "-" + family;
    row += "-" + width;
    let listed = table("offered", row, "numbers");
    if listed == () { return ""; }
    listed = listed.to_string();
    let more = table("offered", row, "more").to_string();
    if more != "" { listed += "|" + more; }
    let below = "";
    let above = "";
    for item in listed.split("|") {
        let other = parse_int(item);
        if other < number { below = item; }
        if other > number && above == "" { above = item; }
    }
    let tail = family + "-";
    tail += width;
    let text = "";
    if below != "" { text = maker + below + tail; }
    if above != "" {
        if text != "" { text += ", "; }
        text += maker + above + tail;
    }
    if text == "" { return ""; }
    "; nearest offered: " + text
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(maker, rest) {
    let code = split_code(rest);
    if code == () { return (); }
    let name = maker + rest;
    let family = code.family;
    let width = code.width;
    let belt = code.number + family;
    let page = "(2019 US catalog p." + page_of(family) + ")";
    let kind = maker + "-" + family;
    let widths = table("types", kind, "widths");
    if widths == () { return name + ": polyurethane (TUN) is not offered for H belts, only rubber (TBN) " + page; }
    if !has(widths, width) {
        let text = name + ": " + maker + " " + family;
        text += " has no width " + width + " " + page;
        return text + "; listed: " + spelled(widths);
    }
    let whole = kind + "-" + width;
    let why = table("unclear", whole, "reason");
    if why != () {
        let text = name + " is left out: " + why.to_string();
        return text + " " + page;
    }
    if table("belts", belt, "length") == () {
        let text = name + ": " + belt + " is not a listed belt number " + page;
        return text + nearest(maker, parse_int(code.number), family, width);
    }
    let reason = table("unclear", name, "reason");
    if reason != () {
        let text = name + " is left out: " + reason.to_string();
        return text + " " + page;
    }
    let printed = table("belts", belt, maker.to_lower()).to_string();
    if has(printed, width) { return ""; }
    let have = "none";
    if printed != "none" { have = spelled(printed); }
    let text = name + ": no dot is printed for " + maker + " ";
    text += belt + " in width " + width + " " + page;
    text += "; widths printed for it: " + have;
    text + nearest(maker, parse_int(code.number), family, width)
}
fn separated(rest) {                     // one separator between the maker and the rest is not part of the code
    for mark in [" ", "-", "_", "/", "."] {
        if rest.starts_with(mark) { return rest.sub_string(1); }
    }
    rest
}
fn suggest(maker, rest) {                // one hyphen is missing: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        if rest.sub_string(i - 1, 1) == "-" || rest.sub_string(i, 1) == "-" { continue; }
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if problem(maker, code) != "" { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = maker + code;
    }
    if last == "" { refuse("invalid", "`" + maker + rest + "` is not a MISUMI TBN / TUN timing belt ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", maker + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let maker = fields.maker.to_string().to_upper();
    let rest = separated(fields.rest.to_string().to_upper());
    let wrong = problem(maker, rest);
    if wrong == () { suggest(maker, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let belt = code.number + code.family;
    let kind = maker + "-" + code.family;
    let width = code.width;
    let number = maker + rest;
    let material = table("types", kind, "material").to_string();
    let desc = "MISUMI " + number + " endless timing belt, 2019 US catalog p." + page_of(code.family);
    desc += ". Printed circumference length, nominal width and total thickness H; drawn as a straight solid strip, ";
    desc += "teeth and loop are not modeled. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let length = table("belts", belt, "length");
    if table("taken", belt, "length") != () {
        length = table("taken", belt, "length");
        desc += " Note: " + table("taken", belt, "note").to_string() + ".";
    }
    let params = #{ maker: maker, belt: belt, width: width, belt_len: parse_float(length.to_string()),
        belt_h: parse_float(cell("types", kind, "H")) };
    let props = #{ part_number: number, material: material, description: desc };
    #{ configuration: "W" + width, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let rest = parameters.belt.to_string() + "-" + parameters.width.to_string();
    #{ maker: parameters.maker.to_string(), rest: rest }
}
