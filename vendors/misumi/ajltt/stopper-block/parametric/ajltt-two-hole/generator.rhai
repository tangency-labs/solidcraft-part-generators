// MISUMI threaded stopper blocks, two-hole type: MISUMI 2019 US catalog p.1701. The checker gives the same words (src/catalogue.py).
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn num(tbl, key, column) { parse_float(cell(tbl, key, column)) }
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
    if text == "" || text.len() > 3 { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn known() { ["AJWB", "AJWM", "AJWS"] }
fn split_type(whole) {                   // [type, rest] of the longest type name the text starts with; () when it starts with none
    for name in known() {
        if !whole.starts_with(name) { continue; }
        let rest = whole.sub_string(name.len());
        if rest.len() > 1 && " -_/.".contains(rest.sub_string(0, 1)) { rest = rest.sub_string(1); }
        return [name, rest];
    }
    ()
}
fn page_of(typ) { "(2019 US catalog p." + cell("types", typ, "page") + ")" }
fn lettered(text) {                      // [letters, size] of M8, MSA12, D5; () when it is written another way
    let letters = "";
    let size = "";
    for c in text.split("") {
        if c == "" { continue; }
        if "0123456789".contains(c) { size += c; }
        else if size != "" { return (); }
        else { letters += c; }
    }
    if letters == "" || letters.len() > 3 || !digits(size) { return (); }
    [letters, size]
}
fn pieces(rest) {                        // [No, first hole, second hole, H] of 2-M8-MSA12-H30; () when it is not written like that
    let parts = rest.split("-");
    if parts.len() != 4 || !digits(parts[0]) || parts[0].len() != 1 { return (); }
    if lettered(parts[1]) == () || lettered(parts[2]) == () { return (); }
    let h = parts[3];
    if h.starts_with("H") { h = h.sub_string(1); }
    if !digits(h) { return (); }
    parts
}
fn hole_problem(name, typ, no, text, first) {
    let allowed = ["M", "MS", "D"];
    let side = "first";
    let column = "M_list";
    if !first { allowed = ["MA", "MSA", "DA"]; side = "second"; column = "MA_list"; }
    let hole = lettered(text);
    let letters = hole[0];
    if !allowed.contains(letters) {
        let out = name + ": the " + side;
        out += " hole is written " + allowed[0];
        out += ", " + allowed[1];
        out += " or " + allowed[2];
        return out + " and its size " + page_of(typ);
    }
    let size = hole[1];
    if letters == "MS" { column = "MS_list"; }
    if size == "14" && (letters == "M" || letters == "D") && no == "2" {
        let out = name + ": " + text;
        out += " is not offered: (14) is for MS, the fine thread, only ";
        return out + page_of(typ);
    }
    let sizes = table("sizes", no, column);
    if !listed(sizes, size) {
        let out = name + ": " + text;
        out += " is not listed for No. " + no;
        out += " " + page_of(typ);
        return out + "; listed: " + spelled(sizes);
    }
    ""
}
// Why the catalog does not offer the code, or "".
fn problem(typ, parts) {
    let no = parts[0];
    let h = parts[3];
    let name = typ + no;
    name += "-" + parts[1];
    name += "-" + parts[2];
    name += "-" + h;
    let numbers = table("lists", "no", "items");
    if !listed(numbers, no) {
        let text = name + ": No. " + no;
        text += " is not listed " + page_of(typ);
        return text + "; listed: " + spelled(numbers);
    }
    let wrong = hole_problem(name, typ, no, parts[1], true);
    if wrong != "" { return wrong; }
    wrong = hole_problem(name, typ, no, parts[2], false);
    if wrong != "" { return wrong; }
    if !h.starts_with("H") {
        let text = name + ": H is written H" + h;
        return text + " " + page_of(typ);
    }
    let value = h.sub_string(1);
    let heights = table("sizes", no, "heights");
    if !listed(heights, value) {
        let text = name + ": H " + value;
        text += " mm is not offered for No. " + no;
        text += " " + page_of(typ);
        return text + "; printed: " + spelled(heights);
    }
    ""
}
fn is_code(whole) {
    let found = split_type(whole);
    if found == () { return false; }
    let parts = pieces(found[1]);
    if parts == () { return false; }
    problem(found[0], parts) == ""
}
fn zero_led(text) {
    for i in 1..10 { if text.contains("-0" + i.to_string()) { return true; } }
    text.contains("-00")
}
fn suggest(typ, rest) {                  // the code lacks a hyphen: names every real code with one more; always refuses
    let whole = typ + rest;
    let names = "";
    let last = "";
    for i in 1..whole.len() {
        if whole.sub_string(i - 1, 1) == "-" || whole.sub_string(i, 1) == "-" { continue; }
        let code = whole.sub_string(0, i);
        code += "-" + whole.sub_string(i);
        if zero_led(code) || !is_code(code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = code;
    }
    if last == "" { refuse("invalid", "`" + whole + "` is not a MISUMI threaded stopper block ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", whole + ": did you mean " + names + last + "?");
}
fn description(number, typ) {
    let text = "MISUMI " + number + " threaded stopper block, two-hole type, 2019 US catalog p.";
    text += cell("types", typ, "page") + ". ";
    text += "Threads are cosmetic on bores of tap drill size; the drill point under each base thread is left out.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn hole_key(hole) {
    if hole[0] == "MS" || hole[0] == "MSA" { return hole[1] + "F"; }
    hole[1]
}
fn drill(hole) {                         // [code for the rules, bore diameter]: a plain hole D has no thread and its printed size
    if hole[0] == "D" || hole[0] == "DA" { return [0, parse_float(hole[1])]; }
    let key = hole_key(hole);
    [num("holes", key, "code").to_int(), num("holes", key, "tap")]
}
fn reply(typ, parts) {
    let no = parts[0];
    let number = typ + no;
    number += "-" + parts[1];
    number += "-" + parts[2];
    number += "-" + parts[3];
    let first = drill(lettered(parts[1]));
    let second = drill(lettered(parts[2]));
    let params = #{ part_type: typ, no_code: no, first_hole: parts[1], second_hole: parts[2], h_code: parts[3] };
    params.h_face = parse_float(parts[3].sub_string(1));
    params.first_thread = first[0];
    params.first_d = first[1];
    params.second_thread = second[0];
    params.second_d = second[1];
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface") };
    props.description = description(number, typ);
    #{ configuration: no, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let out = #{ part_type: parameters.part_type, no_code: parameters.no_code, h_code: parameters.h_code };
    out.first_hole = parameters.first_hole;
    out.second_hole = parameters.second_hole;
    out
}
fn resolve(fields) {
    let lead = fields.part_type.to_string();
    let tail = "";
    if fields.joined != () { tail = fields.joined.to_string(); }
    else {
        tail = fields.no_code.to_string();
        tail += "-" + fields.first_hole.to_string();
        tail += "-" + fields.second_hole.to_string();
        tail += "-" + fields.h_code.to_string();
    }
    let whole = lead + tail;
    let found = split_type(whole.to_upper());
    if found == () { refuse("invalid", "`" + whole + "` is not a MISUMI threaded stopper block ordering code"); }
    let typ = found[0];
    let rest = found[1];
    let parts = pieces(rest);
    if parts == () { suggest(typ, rest); }
    let wrong = problem(typ, parts);
    if wrong != "" { refuse("invalid", wrong); }
    reply(typ, parts)
}
