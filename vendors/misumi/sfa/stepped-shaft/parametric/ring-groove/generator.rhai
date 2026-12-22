// MISUMI US shafts with retaining ring grooves, printed page 272. The rules run in the same order, with the same messages, as in src/shaft.py.
fn number(value) {
    let text = value.to_string();
    parse_float(text)
}
// A whole number as the catalog writes it, without a leading zero.
fn whole(text) {
    let padded = text.len() > 1 && text.starts_with("0");
    if padded { return false; }
    only(text, "0123456789")
}
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    value.to_string()
}
// A number from a table; an empty cell is named instead of failing inside SolidCraft.
fn tnum(tbl, key, column) {
    let value = table(tbl, key, column);
    let empty = value == () || value.to_string() == "";
    if empty {
        let label = tbl + "/" + key + "/" + column;
        refuse("invalid", "a table value the reader needs is missing: " + label + " has no value");
    }
    number(value)
}
fn sized(rest) {
    let size = piece(rest, 0);
    let length = piece(rest, 1);
    let zero = size.starts_with("0");
    if zero { return false; }
    only(size, "0123456789") && decimal(length)
}
fn between(least, most, part) {
    let text = " must be " + least + " to " + most;
    text + " for " + part
}
fn off_step(length, scale) {
    let scaled = length * scale;
    let away = scaled - scaled.round();
    away.abs() > 0.000001
}
fn usage(typ) {
    typ + " is ordered as " + typ + "<D>-<L>[-NWC], L in whole millimeters (US p.272)"
}
fn reading(typ, rest) {
    let size = piece(rest, 0);
    let second = piece(rest, 1);
    let other = only(size, "0123456789") && second.starts_with("LLC");
    if other {
        return undrawn("LLC is not modeled: its drawing moves N to the outer groove wall and no length range is printed for it (US p.272)");
    }
    let good = sized(rest);
    if !good { return unread("invalid", usage(typ)); }
    let unknown = table("grooves", size, "l_min") == ();
    if unknown { return invalid("D" + size + " is not listed for " + typ + " (US p.272)"); }
    let f8 = cell("types", typ, "tolerance") == "f8";
    let thin = f8 && number(size) < 6.0;
    if thin { return invalid("D" + size + " is not listed for " + typ + ": f8 types need D of 6 or more (US p.272)"); }
    let at = -2;
    for part in rest.split("-") {
        let place = at;
        at += 1;
        if place < 0 { continue; }
        if part != "NWC" {
            let text = "alteration " + part + " is not modeled for " + typ;
            return unread("not_modelled", text + "; only NWC (US p.272)");
        }
        if place > 0 { return invalid("duplicate NWC"); }
    }
    let length = number(second);
    if off_step(length, 1.0) { return invalid("L takes 1 mm steps (US p.272)"); }
    let least = cell("grooves", size, "l_min");
    let most = cell("grooves", size, "l_max");
    let high = tnum("grooves", size, "l_max");
    let capped = typ == "RSFAR" && high > 500.0;
    if capped { most = "500"; high = 500.0; }
    let outside = length < tnum("grooves", size, "l_min") || length > high;
    if outside { return invalid("L" + between(least, most, typ + size) + " (US p.272)"); }
    ()
}
// ---- A code that lacks one hyphen, the same in every reader here (tests/test_misumi_sfa.py compares them). ----
// reading(typ, rest) names the first rule that <typ><rest> breaks, () when the generator makes it. `unknown`: not written as the catalog prints it.
fn invalid(message) { #{ kind: "invalid", message: message, unknown: false } }
fn undrawn(message) { #{ kind: "not_modelled", message: message, unknown: false } }
fn unread(kind, message) { #{ kind: kind, message: message, unknown: true } }
fn only(text, allowed) {
    for letter in text.chars() {
        let one = letter.to_string();
        let good = allowed.contains(one);
        if !good { return false; }
    }
    text != ""
}
fn decimal(text) {
    let count = 0;
    for part in text.split(".") {
        let good = only(part, "0123456789");
        if !good { return false; }
        count += 1;
    }
    count < 3
}
fn piece(rest, wanted) {
    let at = 0;
    for part in rest.split("-") {
        if at == wanted { return part; }
        at += 1;
    }
    ""
}
fn is_code(typ, rest) {
    let length = piece(rest, 1);
    if length.starts_with("0") { return false; }
    reading(typ, rest) == ()
}
// A hyphen stands between the size and L, or after a value or LKC and before a letter.
fn may_part(head, before, next) {
    let closed = only(before, "0123456789C");
    let digit = only(next, "0123456789");
    if digit { return closed && !head.contains("-"); }
    closed && only(next, "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
}
fn suggest(typ, rest) {
    let names = "";
    let last = "";
    let head = "";
    let before = "";
    for letter in rest.chars() {
        let next = letter.to_string();
        let count = head.len();
        let code = head + "-";
        code += rest.sub_string(count);
        let real = may_part(head, before, next) && is_code(typ, code);
        head += next;
        before = next;
        if !real { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { return false; }
    if names != "" { names += " or "; }
    names += last;
    let message = typ + rest;
    message += ": did you mean " + names;
    message += "?";
    refuse("invalid", message);
}
fn plain(value) {
    let text = value.to_string();
    let point = text.ends_with(".0");
    let count = text.len() - 2;
    if point { return text.sub_string(0, count); }
    text
}
// The last templates: the strict one does not fit, so the code is always refused.
fn joined_rest(fields) {
    let rest = plain(fields.run);
    if fields.tenth != () { rest += "." + plain(fields.tenth); }
    if fields.joined != () { rest += "-" + fields.joined.to_upper(); }
    rest
}
fn joined_problem(typ, rest) {
    let found = reading(typ, rest);
    if found == () { found = unread("invalid", usage(typ)); }
    found
}
// ---- End of the missing hyphen. ----
fn typed_rest(fields) {
    let rest = fields.size.to_string() + "-" + plain(fields.length);
    if fields.alts != () { rest += "-" + fields.alts.to_upper(); }
    rest
}
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let joined = fields.run != ();
    let rest = "";
    let found = ();
    if joined { rest = joined_rest(fields); found = joined_problem(typ, rest); }
    if !joined { rest = typed_rest(fields); found = reading(typ, rest); }
    let broken = found != ();
    if broken {
        if found.unknown { suggest(typ, rest); }
        refuse(found.kind, found.message);
    }
    let size = piece(rest, 0);
    let alts = "NONE";
    let right_groove = 1;
    if rest.ends_with("-NWC") { alts = "NWC"; right_groove = 0; }
    let params = #{ part_type: typ, diameter: size, length: piece(rest, 1), alts: alts, end_n: cell("grooves", size, "end_n"),
        groove_m: cell("grooves", size, "groove_m"), root_d: cell("grooves", size, "root_d"), right_groove: right_groove };
    let desc = "MISUMI 2019 US p.272, for retaining ring " + cell("grooves", size, "ring");
    desc += " (not included). Chamfers are not modeled. Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: typ + rest, finish: cell("types", typ, "finish"), material: cell("types", typ, "material"), description: desc };
    #{ configuration: size, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let out = #{ part_type: parameters.part_type, size: plain(parameters.diameter), length: plain(parameters.length) };
    if parameters.alts != "NONE" { out.alts = parameters.alts; }
    out
}
