// MISUMI brackets for 5 series extrusions, 2019 US catalog pp.2700 and 2701. The checker gives the same words (src/catalogue.py).
fn cell(tbl, row, col) {                // a table cell that must not be empty, as text
    let value = table(tbl, row, col);
    if value == () {
        let place = tbl + "/" + row;
        place += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + place);
    }
    value.to_string()
}
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn spelled(items) {
    let out = "";
    for item in items.to_string().split("|") {
        if out != "" { out += ", "; }
        out += item;
    }
    out
}
fn squash(code) {
    let out = "";
    for part in code.split("-") { out += part; }
    out
}
fn whole(text) {                        // a whole number as printed: digits only, no leading zero
    if text == "" || text.len() > 6 || text.starts_with("0") { return false; }
    for c in text.split("") {
        if c != "" && !("0123456789".contains(c)) { return false; }
    }
    true
}
fn page_of(base) { "(2019 US catalog p." + cell("types", base, "page") + ")" }
fn kind_of(base) { cell("types", base, "kind") }
fn low_of(base) { cell("types", base, "low") }
fn high_of(base) { cell("types", base, "high") }
fn outside(base, text) {
    let value = parse_int(text);
    value < parse_int(low_of(base)) || value > parse_int(high_of(base))
}
fn alt_reason(base, alt) {              // why the alteration is not offered for the bracket, or "" when it is
    if kind_of(base) == "strut" {
        let strut = table("refused", "strut-" + alt, "why");
        if strut != () { return strut.to_string(); }
    }
    let why = table("refused", base + "-" + alt, "why");
    if why != () { return why.to_string(); }
    let alts = cell("types", base, "alts");
    if listed(alts, alt) { return ""; }
    let text = alt + " is not one printed alteration code of " + base;
    text += " " + page_of(base);
    text + "; printed, one per part number: " + spelled(alts)
}
fn strut_reason(base, rest) {
    let span = low_of(base) + " to " + high_of(base);
    span += " mm in 1 mm steps";
    let length = rest.split("-")[0];
    if !whole(length) {
        let text = "L " + length + " is not a whole number of mm; printed: ";
        return text + span + " " + page_of(base);
    }
    if outside(base, length) {
        let text = "L " + length + " mm is outside the printed range ";
        return text + span + " " + page_of(base);
    }
    if rest.len() == length.len() { return ""; }
    alt_reason(base, rest.sub_string(length.len() + 1))
}
fn plate_reason(base, alt) {
    let span = "DC" + low_of(base) + " to DC";
    span += high_of(base) + " in 1 mm steps";
    let size = "";
    if alt.starts_with("DC") { size = alt.sub_string(2); }
    if !whole(size) {
        let text = alt + " is not a printed alteration of " + base;
        return text + " " + page_of(base) + "; printed: " + span;
    }
    if !outside(base, size) { return ""; }
    let text = "DC " + size + " mm is outside the printed range ";
    text + span + " " + page_of(base)
}
fn reason(base, rest) {                 // why `base` followed by -`rest` is not offered, or "" when it is
    let kind = kind_of(base);
    if kind == "strut" { return strut_reason(base, rest); }
    if kind == "plate" { return plate_reason(base, rest); }
    alt_reason(base, rest)
}
fn joined_with(base, wanted) {          // the code of `base` that `wanted` spells without hyphens, or ""
    let head = squash(base);
    if !wanted.starts_with(head) { return ""; }
    let rest = wanted.sub_string(head.len());
    let strut = kind_of(base) == "strut";
    if rest == "" {
        if strut { return ""; }
        return base;
    }
    if strut && rest.len() > 3 { rest = rest.sub_string(0, 3) + "-" + rest.sub_string(3); }
    if reason(base, rest) != "" { return ""; }
    base + "-" + rest
}
fn joined_to(code) {                    // the real code that `code` is with its hyphens moved, or ""
    let wanted = squash(code);
    for base in cell("lists", "bases", "items").split("|") {
        let full = joined_with(base, wanted);
        if full != "" { return full; }
    }
    ""
}
fn meant_code(code, meant) { refuse("invalid", code + ": did you mean " + meant + "?"); }
fn refuse_near(code) {                  // HBLPL5 or HBLSTB5; returns when `code` is none
    for key in cell("lists", "near", "items").split("|") {
        let meant = cell("near", key, "meant");
        if code == key { meant_code(code, meant); }
        let head = key + "-";
        if !code.starts_with(head) { continue; }
        let rest = code.sub_string(head.len());
        if reason(meant, rest) == "" { meant_code(code, meant + "-" + rest); }
    }
}
fn refuse_not_made(code) {
    for key in cell("lists", "not_made", "items").split("|") {
        if code != key && !code.starts_with(key + "-") { continue; }
        let text = code + ": " + key + " is ";
        refuse("not_modelled", text + cell("not_made", key, "why"));
    }
}
fn refuse_number(code) {                // HFBL5 or HBLPL5 without a printed extrusion number
    for stem in cell("lists", "numbered", "items").split("|") {
        if code != stem && !code.starts_with(stem + "-") { continue; }
        let text = code + ": no printed extrusion number follows " + stem;
        text += "; printed: " + spelled(cell("numbers", stem, "items"));
        text += " (2019 US catalog p." + cell("numbers", stem, "page");
        refuse("invalid", text + ")");
    }
}
fn no_length(base) {
    let text = base + ": L is missing; printed: " + low_of(base);
    text += " to " + high_of(base) + " mm in 1 mm steps, for example ";
    refuse("invalid", text + base + "-300 " + page_of(base));
}
fn check_rest(code, base, rest) {
    let wrong = reason(base, rest);
    if wrong == "" { return; }
    let meant = joined_to(code);
    if meant != "" { meant_code(code, meant); }
    refuse("invalid", code + ": " + wrong);
}
fn found(code) {                        // [base, what follows its hyphen]; refuses every other code
    for base in cell("lists", "bases", "items").split("|") {
        if code == base {
            if kind_of(base) == "strut" { no_length(base); }
            return [base, ""];
        }
        let head = base + "-";
        if !code.starts_with(head) { continue; }
        let rest = code.sub_string(head.len());
        check_rest(code, base, rest);
        return [base, rest];
    }
    let meant = joined_to(code);
    if meant != "" { meant_code(code, meant); }
    refuse_near(code);
    refuse_not_made(code);
    refuse_number(code);
    refuse("invalid", "`" + code + "` is not an ordering code of these MISUMI 5 series brackets");
}
fn code_of(fields) {
    let code = fields.stem.to_string().to_upper();
    if fields.tail != () { code += "-" + fields.tail.to_string().to_upper(); }
    if fields.joined != () { code += fields.joined.to_string().to_upper(); }
    code
}
fn described(code, base, alt, what, note) {
    let desc = "MISUMI " + code + " " + what;
    desc += ", 2019 US catalog p." + cell("types", base, "page") + ".";
    if alt != "" { desc += " " + cell("alterations", alt, "what") + "."; }
    desc += " " + note;
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    #{ part_number: code, material: cell("types", base, "material"), surface: cell("types", base, "surface"), description: desc }
}
fn or_none(alt) {
    if alt == "" { return "NONE"; }
    alt
}
fn again(base, rest) {                  // the template fields of a code read before
    let stem = cell("types", base, "stem");
    let tail = base.sub_string(stem.len()) + rest;
    if tail == "" { return #{ stem: stem }; }
    #{ stem: stem, tail: tail.sub_string(1) }
}
fn resolve(fields) {
    let code = code_of(fields);
    let split = found(code);
    let base = split[0];
    let alt = split[1];
    let shape = cell("types", base, "shape");
    let note = "The thickness of the upright is scaled from the figure.";
    if alt == "P" {
        shape += "-P";
        note = "The thickness of the upright and the places of the foot holes along the width are scaled from the figure.";
    }
    if alt != "" && cell("types", base, "surface") == "Black anodize" {
        note = "The set comes with black HCBMTB screws. " + note;
    }
    let params = #{ part_type: base, alt_code: or_none(alt) };
    #{ configuration: shape, parameters: params, properties: described(code, base, alt, "thin bracket", note) }
}

fn fields(configuration, parameters) {
    let rest = "";
    if parameters.alt_code != "NONE" { rest = "-" + parameters.alt_code; }
    again(parameters.part_type.to_string(), rest)
}
