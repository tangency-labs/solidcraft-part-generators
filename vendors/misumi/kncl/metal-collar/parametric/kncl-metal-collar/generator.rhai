// MISUMI metal collars: 2019 US catalog pp.2324 and 2325 (edition _002). One plain sleeve for every type.
// Sizes are compared in tenths of a millimeter. The checker gives the same words (src/catalogue.py).
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn zeros(text) {
    for c in text.split("") { if c != "" && c != "0" { return false; } }
    true
}
fn whole(text) {                        // digits as the catalog prints a number: no leading zero, at most three
    if !digits(text) || text.len() > 3 { return false; }
    text.len() == 1 || !text.starts_with("0")
}
fn size(text) {                         // tenths of a size written as 15, 15.5 or 15.0, else -1
    let parts = text.split(".");
    if parts.len() > 2 || !whole(parts[0]) { return -1; }
    let tenths = 10 * parse_int(parts[0]);
    if parts.len() == 1 { return tenths; }
    let after = parts[1];
    if !digits(after) { return -1; }
    if !zeros(after.sub_string(1)) { return -1; }
    tenths + parse_int(after.sub_string(0, 1))
}
fn shown(tenths) {
    let text = (tenths / 10).to_string();
    let tenth = tenths - 10 * (tenths / 10);
    if tenth != 0 { text += "." + tenth.to_string(); }
    text
}
fn written(text) {
    let value = size(text);
    if value < 0 { return text; }
    shown(value)
}
fn shaped(text) {                       // a template's text field also takes letters: only digits and dots are a size
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
fn word(text) {                         // the text of an alteration: letters and digits
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789".contains(c)) { return false; } }
    true
}
fn limit(key) { table("limits", key, "tenths").to_int() }
fn kind(typ, column) { table("types", typ, column).to_string() }
fn entries(key) { table("lists", key, "items").to_string().split("|") }
fn field(entry, index) { parse_int(entry.split(":")[index]) }
fn page(typ) { " (2019 US catalog p." + kind(typ, "page") + ")" }
fn listed(list, wanted) {
    for item in list { if item == wanted { return true; } }
    false
}
fn spelled(list) {
    let text = "";
    for item in list {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn on_grid(value, key) {                // a list of from:to:step in tenths; step 0 is a single value
    for entry in entries(key) {
        let low = field(entry, 0);
        let step = field(entry, 2);
        if value < low || value > field(entry, 1) { continue; }
        if step == 0 || (value - low) % step == 0 { return true; }
    }
    false
}
fn upto(key, value) {                   // the second field of the first entry whose first field is at least the value
    for entry in entries(key) { if value <= field(entry, 0) { return field(entry, 1); } }
    0
}
fn code_of(typ, texts, alt) {           // the ordering code as the page of this type spells it
    let v = written(texts[0]);
    let d = written(texts[1]);
    let l = written(texts[2]);
    let code = typ;
    if kind(typ, "form") == "lettered" { code += "-V" + v + "-D" + d + "-L" + l; }
    else { code += v + "-" + d + "-" + l; }
    if alt != "" { code += "-" + alt; }
    code
}
fn range_problem(typ, text, low, high, note) {
    let value = size(text);
    if value < 0 { return "L " + text + " is not a length in 0.1 mm steps, such as 25 or 25.5" + page(typ); }
    if value >= low && value <= high { return ""; }
    let out = "L " + shown(value) + " mm is outside the printed range ";
    out += shown(low) + " to " + shown(high);
    out += " mm" + note;
    out + page(typ)
}
fn selection_problem(typ, text) {
    let lengths = entries("lengths");
    let l = written(text);
    if listed(lengths, l) { return ""; }
    let out = "L " + l + " mm is not listed" + page(typ);
    out += "; listed: " + spelled(lengths);
    let also = kind(typ, "also");
    if also != "none" { out += "; " + also + " takes L in 0.1 mm steps"; }
    out
}
fn fixed_problem(typ, which, texts) {   // the two tables that list V and D
    let v = written(texts[0]);
    let d = written(texts[1]);
    let bores = entries("v-" + which);
    if !listed(bores, v) {
        let out = "V " + v + " mm is not listed" + page(typ);
        return out + "; listed: " + spelled(bores);
    }
    let outers = table("bores", v, which).to_string().split("|");
    if !listed(outers, d) {
        let out = "D " + d + " mm is not listed for V " + v + " mm";
        out += page(typ);
        return out + "; listed: " + spelled(outers);
    }
    if which == "selectable" { return selection_problem(typ, texts[2]); }
    let low = table("bores", v, "l_min").to_int();
    let high = table("bores", v, "l_max").to_int();
    range_problem(typ, texts[2], low, high, " for V " + v + " mm")
}
fn wall_problem(typ, v, d, l) {
    if kind(typ, "wall") == "o1" && d - v < upto("wall-o1", d) {
        let out = "V " + shown(v) + " mm leaves too little wall: D " + shown(d);
        out += " mm in O1 tool steel takes V up to " + shown(d - upto("wall-o1", d));
        return out + " mm" + page(typ);
    }
    let gap = upto("wall-length", l);
    if d - v >= gap { return ""; }
    let short = field(entries("wall-length")[0], 0);
    let band = "up to ";
    if l > short { band = "above "; }
    let out = "the wall (D-V)/2 must be " + shown(gap / 2) + " mm or more for L ";
    out += band + shown(short);
    out + " mm" + page(typ)
}
fn free_problem(typ, texts) {           // the table where V, D and L are all configured
    let v = size(texts[0]);
    let d = size(texts[1]);
    if v < 0 || !on_grid(v, "v") {
        return "V " + written(texts[0]) + " mm is not offered: 2, 2.6, or 3 to 90 in 0.5 mm steps" + page(typ);
    }
    if d < 0 || !on_grid(d, "d") {
        let out = "D " + written(texts[1]) + " mm is not offered: ";
        return out + "4 to 20 in 0.5 mm steps, or 21 to 100 in 1 mm steps" + page(typ);
    }
    let most = table("types", typ, "d_max").to_int();
    if d > most { return typ + " is offered only up to D " + shown(most) + " mm" + page(typ); }
    let wrong = range_problem(typ, texts[2], limit("l_min"), limit("l_max"), "");
    if wrong != "" { return wrong; }
    wall_problem(typ, v, d, size(texts[2]))
}
fn tolerance_limits(v, d, l) {          // the conditions of VKC
    if d < limit("vkc_d_min") || d > limit("vkc_d_max") {
        return "VKC needs D " + shown(limit("vkc_d_min")) + " to " + shown(limit("vkc_d_max")) + " mm";
    }
    if v < limit("vkc_v_min") { return "VKC needs V " + shown(limit("vkc_v_min")) + " mm or more"; }
    if l > limit("vkc_l_max") { return "VKC needs L " + shown(limit("vkc_l_max")) + " mm or less"; }
    let ratio = limit("vkc_ratio");
    if v < limit("vkc_v_small") { ratio = limit("vkc_ratio_small"); }
    let most = v * ratio / 10;
    if l > most { return "VKC needs L " + shown(most) + " mm or less for V " + shown(v) + " mm"; }
    let gap = upto("vkc", d);
    if d - v >= gap { return ""; }
    "VKC needs D-V " + shown(gap) + " mm or more for D " + shown(d) + " mm"
}
fn alt_problem(typ, texts, alt) {
    let source = " (2019 US catalog p.2325)";
    if alt != "VKC" { return "alteration " + alt + " is not printed; printed: VKC" + source; }
    if kind(typ, "form") != "lettered" { return "VKC is printed for the hardened types only" + source; }
    let wrong = tolerance_limits(size(texts[0]), size(texts[1]), size(texts[2]));
    if wrong == "" { return ""; }
    wrong + source
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, texts, alt) {
    let which = kind(typ, "table");
    let wrong = "";
    if which == "free" { wrong = free_problem(typ, texts); }
    else { wrong = fixed_problem(typ, which, texts); }
    if wrong == "" && alt != "" { wrong = alt_problem(typ, texts, alt); }
    if wrong == "" { return ""; }
    code_of(typ, texts, alt) + ": " + wrong
}
fn loose(rest) {                        // [V, D, L, alteration] of 6-12-25.5 or V6-D12-L25.5, else []
    let parts = rest.split("-");
    if parts.len() < 3 || parts.len() > 4 { return []; }
    let out = [];
    for i in 0..3 {
        let part = parts[i];
        if part.starts_with("VDL".sub_string(i, 1)) { part = part.sub_string(1); }
        if !shaped(part) { return []; }
        out.push(part);
    }
    let alt = "";
    if parts.len() == 4 {
        alt = parts[3];
        if !word(alt) { return []; }
    }
    out.push(alt);
    out
}
fn meant(typ, rest) {                   // the offered code that `rest` spells in the other way, or ""
    let read = loose(rest);
    if read.len() == 0 { return ""; }
    if problem(typ, read, read[3]) != "" { return ""; }
    code_of(typ, read, read[3])
}
fn misread(typ, text) {                 // not written as the page prints it: names the right code where there is one; always refuses
    let rest = text.to_upper();
    let read = loose(rest);
    if read.len() == 4 {
        let wrong = problem(typ, read, read[3]);
        if wrong != "" { refuse("invalid", wrong); }
        let right = code_of(typ, read, read[3]);
        refuse("invalid", typ + rest + ": did you mean " + right + "?");
    }
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = meant(typ, rest.sub_string(0, i) + "-" + rest.sub_string(i));
        if code == "" { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = code;
    }
    if last == "" {
        let example = "NCLB3-5-10.5";
        if kind(typ, "form") == "lettered" { example = "NCLCH-V6-D12-L25.5"; }
        refuse("invalid", "not a MISUMI metal collar ordering code; write it as " + example + page(typ));
    }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn type_of_code(fields) {
    if fields.hard_type != () { return fields.hard_type.to_string(); }
    fields.plain_type.to_string()
}
fn rest_of(typ, texts, alt) {           // what stood after the type, for a code whose fields hold letters
    let rest = texts[0] + "-";
    if kind(typ, "form") == "lettered" { rest = "V" + texts[0] + "-D" + texts[1] + "-L" + texts[2]; }
    else { rest += texts[1] + "-" + texts[2]; }
    if alt != "" { rest += "-" + alt; }
    rest
}
fn describe(number, typ, alt) {
    let text = "MISUMI " + number + " metal collar, 2019 US catalog p.";
    text += kind(typ, "page") + ". ";
    if alt == "" { text += "The bore is drawn at the middle of its printed limits (V + 0.2), D and L at their nominal values. "; }
    else { text += "The bore is drawn at V, the lower limit of its H7 tolerance, D and L at their nominal values. "; }
    text += "The chamfer of the outer edges is the largest the page prints for this D.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn row_of(d) {
    for entry in entries("chamfer") { if d <= field(entry, 0) { return entry.split(":")[1]; } }
    ""
}
fn resolve(fields) {
    let typ = type_of_code(fields);
    if fields.joined != () { misread(typ, fields.joined.to_string()); }
    let texts = [fields.v_code.to_string(), fields.outer_code.to_string(), fields.length_code.to_string()];
    let alt = "";
    if fields.alt != () { alt = fields.alt.to_string().to_upper(); }
    for text in texts { if !shaped(text) { misread(typ, rest_of(typ, texts, alt)); } }
    let wrong = problem(typ, texts, alt);
    if wrong != "" { refuse("invalid", wrong); }

    let number = code_of(typ, texts, alt);
    let bore = size(texts[0]);
    if alt == "" { bore += limit("v_middle"); }
    let outer = size(texts[1]);
    let shown_alt = "NONE";
    if alt != "" { shown_alt = alt; }
    let params = #{ part_type: typ, v_code: written(texts[0]), outer_code: written(texts[1]), length_code: written(texts[2]),
        alt_code: shown_alt, inner_d: bore / 10.0, outer_d: outer / 10.0, length: size(texts[2]) / 10.0 };
    let props = #{ part_number: number, material: kind(typ, "material"), surface: kind(typ, "surface"), hardness: kind(typ, "hardness"),
        l_tolerance: kind(typ, "l_tolerance"), description: describe(number, typ, alt) };
    #{ configuration: row_of(outer), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let alt = ();
    if parameters.alt_code != "NONE" { alt = parameters.alt_code; }
    let out = #{ v_code: parameters.v_code, outer_code: parameters.outer_code, length_code: parameters.length_code, alt: alt };
    if kind(parameters.part_type, "form") == "lettered" { out.hard_type = parameters.part_type; }
    else { out.plain_type = parameters.part_type; }
    out
}
