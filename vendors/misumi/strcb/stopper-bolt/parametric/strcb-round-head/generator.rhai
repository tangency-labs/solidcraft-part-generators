// MISUMI STCB, STBB and STBC round head locating bolts: MISUMI 2019 US catalog p.1696. The checker (src/catalogue.py) gives the same words.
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
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn whole(text) {                        // digits with no leading zero
    digits(text) && !text.starts_with("0")
}
fn cell(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () { return ""; }
    value.to_string()
}
fn page_of(typ) { "(2019 US catalog p." + cell("types", typ, "page") + ")" }
fn lengths_of(typ, size) { cell("lengths", typ + size, "lengths") }
fn valid(typ, size, length) {
    let lengths = lengths_of(typ, size);
    lengths != "" && listed(lengths, length)
}
fn split_sizes(typ, run) {              // every real code that has one hyphen more than a run of digits
    let names = "";
    let last = "";
    for i in 1..run.len() {
        let size = run.sub_string(0, i);
        let rest = run.sub_string(i);
        if !valid(typ, size, rest) { continue; }
        if names != "" { names += " or "; }
        names += last;
        last = typ + size;
        last += "-" + rest;
    }
    if names != "" && last != "" { names += " or "; }
    names + last
}
fn m3_text(typ, length) {
    let other = cell("types", typ, "m3");
    let text = "; M3 is made with coarse thread only and only as STRB3 and STRN3";
    if other == "other" || !valid(other, "3", length) { return text; }
    text += "; did you mean " + other + "3";
    text + "-" + length + "?"
}
fn m16_text(typ, length) {
    let base = cell("types", typ, "base");
    if base == "" || !valid(base, "16", length) { return ""; }
    let text = "; M16 is listed only for STCB, STBB, STCA and STBA; did you mean " + base;
    text + "16-" + length + "?"
}
fn unlisted_size(typ, size, length, name) {
    let text = name + ": M" + size;
    text += " is not listed for " + typ + " " + page_of(typ);
    text += "; listed: " + spelled(cell("types", typ, "sizes"));
    if size == "3" && cell("types", typ, "m3") != "" { return text + m3_text(typ, length); }
    if size == "16" { return text + m16_text(typ, length); }
    text
}
fn lc_value_text(typ, size, value, name) {
    let items = lengths_of(typ, size).split("|");
    let low = items[0];
    let high = items[items.len() - 1];
    let n = parse_int(value);
    if n > parse_int(low) && n < parse_int(high) { return ""; }
    let text = name + ": LC must be more than " + low;
    text += " and less than " + high + " mm for " + typ + size;
    if !valid(typ, size, value) { return text; }
    text += "; did you mean " + typ + size;
    text + "-" + value + "?"
}
fn lc_problem(typ, size, length, name) {
    let value = length.sub_string(2);
    if cell("types", typ, "lc") != "yes" {
        let text = name + ": the alteration LC is offered only for the stopper bolts (2019 US catalog p.1697)";
        if !valid(typ, size, value) { return text; }
        text += "; did you mean " + typ + size;
        return text + "-" + value + "?";
    }
    if !whole(value) || value.len() > 3 {
        return name + ": LC is a whole number of mm (1 mm steps), such as LC22 " + page_of(typ);
    }
    lc_value_text(typ, size, value, name)
}
fn between(typ, size, length) {          // a whole length inside the range of a stopper bolt that is not a listed step
    if cell("types", typ, "lc") != "yes" || !whole(length) || length.len() > 3 { return false; }
    let items = lengths_of(typ, size).split("|");
    let n = parse_int(length);
    n > parse_int(items[0]) && n < parse_int(items[items.len() - 1])
}
fn length_problem(typ, size, length, name) {
    let text = name + ": L " + length;
    text += " mm is not listed for " + typ + size;
    text += " " + page_of(typ) + "; listed: " + spelled(lengths_of(typ, size));
    if between(typ, size, length) {
        text += "; a length between the listed ones is the alteration LC: did you mean " + typ;
        return text + size + "-LC" + length + "?";
    }
    let base = cell("types", typ, "base");
    if base == "" || !valid(base, size, length) { return text; }
    text += "; listed for " + base + " (black oxide): did you mean " + base;
    text + size + "-" + length + "?"
}
fn missing_length(typ, size, name) {
    let lengths = lengths_of(typ, size);
    let text = name + ": L is missing " + page_of(typ);
    text += "; listed: " + spelled(lengths);
    text += ", such as " + typ + size;
    text + "-" + lengths.split("|")[0]
}
fn missing_type(typ, size, length, name) {
    let other = cell("types", typ, "base");
    let text = name + ": there is no " + typ;
    text += ", the fine thread hex socket round head has no black oxide type " + page_of(typ);
    if !valid(other, size, length) { return text; }
    text += "; did you mean " + other + size;
    text + "-" + length + "?"
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, size, length) {
    let name = typ + size;
    if length != "" { name += "-" + length; }
    if cell("types", typ, "sizes") == "" { return missing_type(typ, size, length, name); }
    if !listed(cell("types", typ, "sizes"), size) {
        let found = "";
        if length == "" { found = split_sizes(typ, size); }
        if found != "" { return name + ": did you mean " + found + "?"; }
        return unlisted_size(typ, size, length, name);
    }
    if length == "" { return missing_length(typ, size, name); }
    if length.starts_with("LC") { return lc_problem(typ, size, length, name); }
    if valid(typ, size, length) { return ""; }
    length_problem(typ, size, length, name)
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let size = fields.size_code.to_string();
    let length = "";
    if fields.length_code != () { length = fields.length_code.to_string().to_upper(); }
    if !digits(size) { refuse("invalid", "`" + typ + size + "` is not a MISUMI STCB, STBB and STBC round head locating bolts ordering code"); }
    let wrong = problem(typ, size, length);
    if wrong != "" { refuse("invalid", wrong); }

    let number = typ + size;
    number += "-" + length;
    let written = length;
    if length.starts_with("LC") { written = length.sub_string(2); }
    let value = 1.0 * parse_int(written);
    let key = size + cell("types", typ, "suffix");
    let callout = "M" + size;
    callout += " x " + cell("lengths", typ + size, "pitch");
    let params = #{ part_type: typ, size_code: size, length_code: length, length: value };
    let props = #{ part_number: number, material: cell("types", typ, "material"), thread_callout: callout };
    let hardness = cell("types", typ, "hardness");
    if hardness != "" { props.hardness = hardness; }
    let surface = cell("types", typ, "surface");
    if surface != "" { props.surface = surface; }
    let text = "MISUMI " + number + " " + cell("types", typ, "title");
    text += ", " + callout + ", 2019 US catalog p." + cell("types", typ, "page");
    text += ". The thread is cosmetic. A chamfer without a printed size is scaled from the drawing.";
    let nut = cell("types", typ, "nut");
    if nut != "" { text += " Includes one nut (" + nut + "); its place on the thread is appearance."; }
    props.description = text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length_code: parameters.length_code }
}
