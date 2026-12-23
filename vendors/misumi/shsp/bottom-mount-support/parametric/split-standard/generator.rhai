// MISUMI bottom mount shaft supports, 2019 US catalog pp.320 and 321. The three designs share this reader; their tables differ.
// The checker gives the same words (src/catalogue.py).
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") {
        if c != "" && !("0123456789".contains(c)) { return false; }
    }
    true
}
fn page(typ) { "(2019 US catalog p." + table("types", typ, "page").to_string() + ")" }
fn tnum(tbl, size, column) {
    let value = table(tbl, size, column);
    if value == () { refuse("invalid", "a table value the reader needs is missing: " + tbl + "/" + size + "/" + column + " has no value"); }
    value.to_float()
}
fn tenths(text) {                       // 27.5 as 275.0; -1.0 when it is not a height in 0.1 mm steps
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return -1.0; }
    if parts[0].starts_with("0") { return -1.0; }
    let value = 10.0 * parse_float(parts[0]);
    if parts.len() == 1 { return value; }
    if !digits(parts[1]) || parts[1].len() != 1 { return -1.0; }
    value + parse_float(parts[1])
}
fn plain(text) {                        // 27.0 as 27
    let parts = text.split(".");
    if parts.len() == 1 || parts[1] == "0" { return parts[0]; }
    text
}
fn altered_range(size, value) {
    value > 10.0 * tnum("sizes", size, "h_min") && value < 10.0 * tnum("sizes", size, "h_max")
}
fn pieces(rest) {                       // [D, "HC" or "", height] of 25-30 or 25-HC31.5; () when it is not written like that
    let parts = rest.split("-");
    if parts.len() != 2 || !digits(parts[0]) { return (); }
    let mark = "";
    let height = parts[1];
    if height.starts_with("HC") { mark = "HC"; height = height.sub_string(2); }
    if height == "" || height.starts_with(".") { return (); }
    for c in height.split("") {
        if c != "" && !("0123456789.".contains(c)) { return (); }
    }
    [parts[0], mark, height]
}
fn near(typ, size, height) {            // the code that gives this height, as the end of a refusal
    let value = tenths(height);
    if value < 0.0 { return ""; }
    let start = "; order " + typ + size;
    let text = plain(height);
    if listed(table("sizes", size, "heights"), text) { return start + "-" + text; }
    if table("types", typ, "hc") != "yes" { return ""; }
    if altered_range(size, value) { return start + "-HC" + text; }
    ""
}
fn plain_problem(typ, size, height, name) {
    let heights = table("sizes", size, "heights");
    if listed(heights, height) { return ""; }
    let text = name + ": H " + height + " mm is not listed for ";
    text += typ + size + " " + page(typ);
    text += "; listed: " + spelled(heights);
    text + near(typ, size, height)
}
fn altered_problem(typ, size, height, name) {
    if table("types", typ, "hc") != "yes" {
        let text = name + ": the HC alteration is not available for the wide type " + page(typ);
        text += "; listed H for D " + size + ": ";
        return text + spelled(table("sizes", size, "heights"));
    }
    let value = tenths(height);
    if value < 0.0 {
        let text = name + ": HC " + height;
        return text + " is not a height in 0.1 mm steps, such as 35 or 35.6 " + page(typ);
    }
    if altered_range(size, value) { return ""; }
    let text = name + ": HC must be more than ";
    text += table("sizes", size, "h_min").to_string() + " and less than ";
    text += table("sizes", size, "h_max").to_string() + " mm for D ";
    text += size + " " + page(typ);
    text + near(typ, size, height)
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, size, mark, height) {
    let name = typ + size + "-" + mark + height;
    if table("sizes", size, "heights") == () {
        let text = name + ": D " + size + " mm is not listed for ";
        text += typ + " " + page(typ);
        return text + "; listed: " + spelled(table("design", "sizes", "value"));
    }
    if mark == "" { return plain_problem(typ, size, height, name); }
    altered_problem(typ, size, height, name)
}
fn is_code(typ, rest) {
    let parts = pieces(rest);
    if parts == () { return false; }
    problem(typ, parts[0], parts[1], parts[2]) == ""
}
fn suggest(typ, rest) {                 // names every real code with one more hyphen; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i) + "-";
        code += rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last != "" {
        if names != "" { names += " or "; }
        refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
    }
    let size = table("design", "sizes", "value").to_string().split("|")[0];
    let text = typ + rest + ": expected a code like ";
    text += typ + size + "-";
    text += table("sizes", size, "h_min").to_string();
    refuse("invalid", text + ": type, D, then - and H as printed " + page(typ));
}
fn unlisted(typ) {
    let text = typ + " is not a printed type: ";
    text += table("not_printed_types", typ, "reason") + "; nearest: ";
    text += table("not_printed_types", typ, "nearest") + " (2019 US catalog p.";
    refuse("invalid", text + table("not_printed_types", typ, "page").to_string() + ")");
}
fn known_type(typ, rest) {              // SHSPB with N10-25 is the wide type, which another design reads, or a type the page does not print
    let longer = typ + rest.sub_string(0, 1);
    if table("not_printed_types", longer, "reason") != () { unlisted(longer); }
    if rest.starts_with("N") {
        let wide = typ;
        if !typ.ends_with("N") { wide = longer; }
        refuse("invalid", "`" + wide + "` with this text after it is not a MISUMI bottom mount shaft supports ordering code");
    }
}
fn description(number, typ, altered) {
    let text = "MISUMI " + number + " bottom mount shaft support, 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ". ";
    if altered { text += "Altered mounting height HC; H1 is HC plus the printed number. "; }
    text += "Threads are cosmetic on bores of tap drill size, which end flat at the printed thread depth; the drill point is left out. Screws are not included.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    if fields.unlisted_type != () { unlisted(fields.unlisted_type.to_string()); }
    let typ = fields.part_type.to_string();
    let rest = "";
    if fields.joined != () { rest = fields.joined.to_upper(); }
    else { rest = fields.d_code.to_string() + "-"; rest += fields.h_code.to_string(); }
    rest = rest.to_upper();
    known_type(typ, rest);
    let parts = pieces(rest);
    if parts == () { suggest(typ, rest); }
    let wrong = problem(typ, parts[0], parts[1], parts[2]);
    if wrong != "" { refuse("invalid", wrong); }

    let size = parts[0];
    let height = plain(parts[2]);
    let code = parts[1] + height;
    let number = typ + size + "-" + code;
    let thick = tnum("sizes", size, table("types", typ, "thickness_column"));
    let params = #{ part_type: typ, d_code: size, h_code: code, height: parse_float(height), thickness: thick };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface") };
    props.accessories = table("types", typ, "accessories") + ", not modeled";
    props.description = description(number, typ, parts[1] != "");
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code, h_code: parameters.h_code }
}
