// MISUMI rolled ball screws with compact nut: MISUMI 2019 US catalog pp.770 and 771. A code is <type><No.>-<L>, on BSSCK with -F<F>-P<P>.
fn cell(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let name = tbl;
        name += "/" + row;
        name += "/" + col;
        refuse("invalid", "a table value the reader needs is missing: " + name + " has no value");
    }
    value
}
fn num(value) {
    if value == () { refuse("invalid", "a table value the reader needs is missing: a number has no value"); }
    value.to_float()
}
fn catalog_page(number) { "(2019 US catalog p." + number.to_string() + ")" }
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn last_of(items) {
    let all = items.to_string().split("|");
    all[all.len() - 1]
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
fn size_like(text) { digits(text) && text.len() <= 4 }
fn number_like(text) {                  // 1 to 4 digits without a leading zero, and one decimal at most
    let parts = text.split(".");
    if parts.len() > 2 { return false; }
    if !size_like(parts[0]) || parts[0].starts_with("0") { return false; }
    if parts.len() == 1 { return true; }
    digits(parts[1]) && parts[1].len() == 1
}
fn shown(value) {                       // 18 and not 18.0
    let text = value.to_string();
    if text.ends_with(".0") { return text.sub_string(0, text.len() - 2); }
    text
}
fn configurable(typ) { cell("types", typ, "configurable") == "yes" }
// [No., L] or [No., L, F, P] when the code is written in its printed order, else ().
fn shaped(typ, rest) {
    let parts = rest.split("-");
    let out = [parts[0]];
    if configurable(typ) {
        if parts.len() != 4 { return (); }
        if !parts[2].starts_with("F") || !parts[3].starts_with("P") { return (); }
        out.push(parts[1]);
        out.push(parts[2].sub_string(1));
        out.push(parts[3].sub_string(1));
    } else {
        if parts.len() != 2 { return (); }
        out.push(parts[1]);
    }
    if !size_like(out[0]) { return (); }
    for i in 1..out.len() { if !number_like(out[i]) { return (); } }
    out
}
fn code_of(typ, parts) {
    let text = typ + parts[0];
    text += "-" + parts[1];
    if parts.len() == 4 {
        text += "-F" + parts[2];
        text += "-P" + parts[3];
    }
    text
}
fn standard(size, length) {             // the BSSC code of the same size and length, with its fixed F and P
    let row = "BSSC" + size;
    let text = row + "-" + length;
    text += " has F " + shown(cell("ends", row, "f_min"));
    text + " and P " + shown(cell("ends", row, "p_list"))
}
fn conflict_text(name, row, factor, most, near) {
    let text = name + ": for " + row;
    text += " the page prints F " + cell("ends", row, "f_min").to_string();
    text += " to " + cell("ends", row, "f_max").to_string();
    text += " mm and also F at most " + shown(factor);
    text += " x P, " + shown(most);
    text += " mm, so no F meets both " + catalog_page(cell("ends", row, "page"));
    text + "; " + near
}
fn longest_f(row, factor, p) {
    let most = factor * parse_float(p);
    let high = num(table("ends", row, "f_max"));
    if most < high { high = most; }
    high.to_int()
}
fn ends_problem(name, typ, parts) {
    let row = typ + parts[0];
    let page = catalog_page(cell("ends", row, "page"));
    let offered = cell("ends", row, "p_list");
    let factor = num(table("rules", "f_per_p", "value"));
    let most = factor * parse_float(last_of(offered));
    let near = standard(parts[0], parts[1]);
    let low = num(table("ends", row, "f_min"));
    if low > most { return conflict_text(name, row, factor, most, near); }
    let f = parts[2];
    let p = parts[3];
    if !listed(offered, p) {
        let text = name + ": P " + p;
        text += " mm is not offered for " + row;
        text += " " + page + "; offered: ";
        return text + spelled(offered);
    }
    if !digits(f) {
        let text = name + ": F " + f;
        text += " is not a whole number of millimeters " + page;
        return text + "; " + near;
    }
    let high = longest_f(row, factor, p);
    if parse_float(f) >= low && parse_int(f) <= high { return ""; }
    let text = name + ": F " + f;
    text += " mm is outside " + shown(low);
    text += " to " + high.to_string();
    text += " mm for P " + p;
    text + " " + page
}
fn size_problem(typ, name, parts, page) {
    let text = name + ": No. " + parts[0];
    text += " is not offered " + page + "; offered: ";
    text += spelled(cell("lists", "sizes", "items"));
    let longer = "0" + parts[0];
    if !listed(cell("lists", "sizes", "items"), longer) { return text; }
    let fixed = [longer];
    for i in 1..parts.len() { fixed.push(parts[i]); }
    if problem(typ, fixed) != "" { return text; }
    text + "; with four digits it is " + code_of(typ, fixed)
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, parts) {
    let name = code_of(typ, parts);
    let page = catalog_page(cell("types", typ, "page"));
    let size = parts[0];
    let length = parts[1];
    if !listed(cell("lists", "sizes", "items"), size) { return size_problem(typ, name, parts, page); }
    if !digits(length) { return name + ": L " + length + " is not a whole number of millimeters " + page; }
    let low = cell("sizes", size, "l_min");
    let high = cell("sizes", size, "l_max");
    if parse_int(length) < low || parse_int(length) > high {
        let text = name + ": L " + length;
        text += " mm is outside " + low.to_string();
        text += " to " + high.to_string();
        return text + " mm " + page;
    }
    if parts.len() == 4 { return ends_problem(name, typ, parts); }
    ""
}
fn suggest(typ, rest) {                 // the code lacks a hyphen: refuses with every real code that has one more
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        let parts = shaped(typ, code);
        if parts == () { continue; }
        if problem(typ, parts) != "" { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { return; }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn configured(rest) {                   // F and P after a BSSC code
    let parts = shaped("BSSCK", rest);
    if parts == () { return; }
    let wrong = problem("BSSC", [parts[0], parts[1]]);
    if wrong != "" { refuse("invalid", wrong); }
    let text = "BSSC" + rest + ": F and P are fixed for BSSC ";
    text += catalog_page(cell("types", "BSSC", "page"));
    text += "; " + standard(parts[0], parts[1]);
    if problem("BSSCK", parts) == "" { text += "; with this F and P: BSSCK" + rest; }
    refuse("invalid", text);
}
fn leading_letters(text) {
    let out = "";
    for c in text.split("") {
        if c == "" { continue; }
        if "0123456789.".contains(c) { return out; }
        out += c;
    }
    out
}
fn altered(typ, rest) {                 // an alteration after a complete code: printed, not modeled
    let count = 2;
    if configurable(typ) { count = 4; }
    let parts = rest.split("-");
    if parts.len() <= count { return; }
    let base = parts[0];
    for i in 1..count { base += "-" + parts[i]; }
    let read = shaped(typ, base);
    if read == () { return; }
    let wrong = problem(typ, read);
    if wrong != "" { refuse("invalid", wrong); }
    let mark = leading_letters(parts[count]);
    if mark == "" { return; }
    let what = table("alterations", mark, "name");
    if what == () { return; }
    let text = typ + rest + ": alteration ";
    text += mark + ", " + what;
    text += ", is printed " + catalog_page(cell("alterations", mark, "page"));
    text += " but not modeled; without it: ";
    refuse("not_modelled", text + typ + base);
}
fn misread(typ, rest) {                 // the code is not written in the printed order; always refuses
    suggest(typ, rest);
    if typ == "BSSC" { configured(rest); }
    altered(typ, rest);
    let parts = rest.split("-");
    if !size_like(parts[0]) { refuse("invalid", "`" + typ + rest + "` is not a MISUMI BSSC and BSSCK compact-nut ball screws ordering code"); }
    let text = typ + rest + ": ";
    text += typ + " is written " + typ;
    text += "<No.>-<L>";
    if configurable(typ) { text += "-F<F>-P<P>"; }
    text += ", such as " + cell("types", typ, "example");
    refuse("invalid", text + " " + catalog_page(cell("types", typ, "example_page")));
}
fn describe(number, typ, size) {
    let desc = "MISUMI " + number + " rolled ball screw with compact nut, 2019 US catalog p.";
    desc += cell("types", typ, "page").to_string();
    desc += ": screw, nut and included collar. L is the overall length, both machined ends included.";
    desc += " The ball thread is a plain cylinder at the printed outer diameter (appearance, approximate); lead ";
    desc += cell("sizes", size, "lead").to_string() + " mm, right hand, printed root diameter (";
    desc += cell("sizes", size, "root_d").to_string() + ") mm.";
    desc += " The nut stands in the middle of its motion range, a chosen place, and its bore is drawn at the screw diameter.";
    desc += " The place of the oil inlet along the flange is measured from the drawing; not a printed dimension.";
    desc += " Printed limits are not modeled: every size is nominal.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.joined.to_upper();
    let parts = shaped(typ, rest);
    if parts == () { misread(typ, rest); }
    let wrong = problem(typ, parts);
    if wrong != "" { refuse("invalid", wrong); }

    let size = parts[0];
    let f = shown(cell("ends", typ + size, "f_min"));
    let p = shown(cell("ends", typ + size, "p_list"));
    if parts.len() == 4 { f = parts[2]; p = parts[3]; }
    let number = typ + rest;
    let params = #{ part_type: typ, dimensions: rest, length: parse_float(parts[1]), step_f: parse_float(f), step_p: parse_float(p) };
    let description = describe(number, typ, size);
    let props = #{ part_number: number, screw_material: cell("types", typ, "screw_material"), nut_material: cell("types", typ, "nut_material"), collar_material: cell("types", typ, "collar_material"), description: description };
    // SolidCraft stores the top-level description on the part; it does not read `properties`.
    #{ configuration: size, parameters: params, properties: props, description: description }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.dimensions }
}
