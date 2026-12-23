// MISUMI shoulder bolts and low head shoulder screws with a hex socket, 2019 US catalog pp.2414-2415.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn digits(text) {
    if text == "" { return false; }
    for letter in text.chars() {
        let one = letter.to_string();
        if !"0123456789".contains(one) { return false; }
    }
    true
}
fn whole(text) {
    if text.len() > 5 || (text.len() > 1 && text.starts_with("0")) { return false; }
    digits(text)
}
fn pieces(text, mark) {
    let parts = [];
    for part in text.split(mark) { parts.push(part); }
    parts
}
fn tenths(text) {                   // the number in tenths; -1 when it has more than one decimal
    let parts = pieces(text, ".");
    if parts.len() > 2 || !whole(parts[0]) { return -1; }
    let value = parse_int(parts[0]) * 10;
    if parts.len() == 1 { return value; }
    if parts[1].len() != 1 || !digits(parts[1]) { return -1; }
    value + parse_int(parts[1])
}
fn short(value) {                   // tenths as the catalog writes them: 30 or 30.5
    let text = (value / 10).to_string();
    let rest = value - value / 10 * 10;
    if rest != 0 { text += "." + rest.to_string(); }
    text
}
fn after(text, count) {
    if text.len() <= count { return ""; }
    text.sub_string(count)
}
fn optional(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () { return ""; }
    value.to_string()
}
fn cell(tbl, key, column) {
    let value = optional(tbl, key, column);
    if value == "" {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value
}
fn joined(list, between) {
    let text = list[0];
    for i in 1..list.len() { text += between + list[i]; }
    text
}
fn list_of(tbl, key, column) {
    let text = optional(tbl, key, column);
    pieces(text, "|")
}
fn spelled(tbl, key, column) {
    let list = list_of(tbl, key, column);
    joined(list, ", ")
}
fn bad(message) { #{ message: message, unknown: false } }
fn unread(message) { #{ message: message, unknown: true } }
fn letters_end(text) {
    let at = 0;
    for letter in text.chars() {
        let one = letter.to_string();
        if "0123456789".contains(one) { return at; }
        at += 1;
    }
    at
}
fn page_of(typ) { " (2019 US catalog p." + cell("types", typ, "page") + ")" }
fn near(typ, d, length) {           // the nearest offered code for a D or L this type lacks, or ""
    for other in list_of("types", typ, "near") {
        let code = near_code(other, d, length);
        if code != "" { return "; the nearest offered code is " + code; }
    }
    ""
}
fn near_code(other, d, length) {
    if other == "" { return ""; }
    let code = other + d + "-" + length;
    if cell("types", other, "family") == "FMSB" {
        let f = optional("sizes", "LMSB-" + d, "F");
        if f == "" { return ""; }
        if config_fault("", other, [d, length, f]) != () { return ""; }
        return code + "-" + f;
    }
    let listed = list_of("lengths", other + "-" + d, "offered");
    if listed.contains(length) { return code; }
    ""
}
fn has_size(typ, d) {
    let listed = list_of("types", typ, "sizes");
    listed.contains(d)
}
fn no_size(typ, d) {
    let message = typ + d + ": the page lists no D" + d + " for " + typ;
    message += "; it is offered as D " + spelled("types", typ, "sizes");
    bad(message + page_of(typ))
}
fn listed_fault(text, typ, parts) {
    let page = page_of(typ);
    let usage = typ + " is ordered as " + typ + "<D>-<L>" + page;
    if parts.len() != 2 { return unread(usage); }
    if tenths(parts[0]) < 0 || tenths(parts[1]) < 0 { return unread(usage); }
    let d = parts[0];
    let length = parts[1];
    let key = typ + "-" + d;
    if optional("lengths", key, "available") == "no" {
        let message = text + ": " + typ + " is printed as not available for D" + d;
        return bad(message + page + near(typ, d, length));
    }
    if !has_size(typ, d) { return no_size(typ, d); }
    let listed = list_of("lengths", key, "offered");
    if listed.contains(length) { return (); }
    let tail = page + "; listed: " + joined(listed, ", ");
    tail += near(typ, d, length);
    let printed = list_of("lengths", key, "printed");
    let message = text + ": ";
    if !printed.contains(length) {
        message += length + " mm is not a listed L of ";
        return bad(message + typ + d + tail);
    }
    message += "L " + length + " of D" + d;
    if typ == "SGMSB" { return bad(message + " is printed in parentheses, for GMSB only" + tail); }
    message += " has no asterisk, so it is not offered in ";
    bad(message + cell("types", typ, "tolerance") + tail)
}
fn letters_of(typ) {                // the letters before the values after L
    if cell("types", typ, "family") == "GDMSB" { return ["F", "M"]; }
    [""]
}
fn well_formed(parts, letters) {
    if parts.len() != letters.len() + 2 { return false; }
    for i in 0..letters.len() {
        if !parts[i + 2].starts_with(letters[i]) { return false; }
    }
    true
}
fn bare(text) {                     // without the letters F and M in front
    let rest = text;
    while rest.starts_with("F") || rest.starts_with("M") { rest = after(rest, 1); }
    rest
}
fn respelled(typ, parts) {          // the code with the letters F and M where they belong, when that is a real one
    let letters = letters_of(typ);
    if parts.len() != letters.len() + 2 { return ""; }
    let fixed = [parts[0], parts[1]];
    for i in 0..letters.len() {
        let value = bare(parts[i + 2]);
        fixed.push(letters[i] + value);
    }
    let code = joined(fixed, "-");
    if code == joined(parts, "-") { return ""; }
    if config_fault("", typ, fixed) != () { return ""; }
    typ + code
}
fn config_usage(typ, page) {
    let usage = typ + " is ordered as " + typ + "<D>-<L>";
    if letters_of(typ).len() == 2 { usage += "-F<F>-M<M>"; } else { usage += "-<F>"; }
    usage + "; L takes 0.1 mm steps" + page
}
fn config_fault(text, typ, parts) {
    let page = page_of(typ);
    let letters = letters_of(typ);
    let usage = config_usage(typ, page);
    if !well_formed(parts, letters) { return unread(usage); }
    let d = parts[0];
    let f = after(parts[2], letters[0].len());
    if tenths(d) < 0 || tenths(parts[1]) < 0 || tenths(f) < 0 { return unread(usage); }
    let m = "";
    if letters.len() == 2 { m = after(parts[3], 1); }
    if letters.len() == 2 && !whole(m) { return unread(usage); }
    if !has_size(typ, d) { return no_size(typ, d); }
    let key = cell("types", typ, "family") + "-" + d;
    let step = 10;
    if letters.len() == 2 {
        step = 5;
        let threads = list_of("sizes", key, "threads");
        if !threads.contains(m) { return no_thread(text, m, d, threads, page); }
    }
    let l10 = tenths(parts[1]);
    range_fault(text, d, l10, tenths(f), key, step, page)
}
fn no_thread(text, m, d, threads, page) {
    let message = text + ": M" + m + " is not offered for D" + d;
    message += page + "; M is one of ";
    bad(message + joined(threads, ", "))
}
fn outside(value, low, high) {      // a value in tenths against printed whole millimeters
    let least = parse_int(low) * 10;
    let most = parse_int(high) * 10;
    value < least || value > most
}
fn range_fault(text, d, l10, f10, key, step, page) {
    let ending = " for D" + d + page;
    let low = cell("sizes", key, "l_min");
    let high = cell("sizes", key, "l_max");
    if outside(l10, low, high) {
        let message = text + ": L must be " + low + " to " + high;
        return bad(message + ending);
    }
    low = cell("sizes", key, "f_min");
    high = cell("sizes", key, "f_max");
    let off = f10 - f10 / step * step;
    if off != 0 || outside(f10, low, high) {
        let message = text + ": F must be " + low + " to " + high;
        return bad(message + " in " + short(step) + " mm steps" + ending);
    }
    let most = cell("sizes", key, "lf_max");
    let sum = l10 + f10;
    if !outside(sum, "0", most) { return (); }
    let message = text + ": L + F is " + short(sum);
    message += " mm, more than the " + most;
    bad(message + " mm printed" + ending)
}
fn is_listed(typ) {
    let family = cell("types", typ, "family");
    family == "GMSB" || family == "LMSB"
}
// The first rule a whole code breaks; () when the generator makes it.
fn reading(text) {
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    if table("types", typ, "family") == () || rest == "" { return bad("`" + text + "` is not a MISUMI shoulder screw ordering code"); }
    let parts = pieces(rest, "-");
    if is_listed(typ) { return listed_fault(text, typ, parts); }
    let found = config_fault(text, typ, parts);
    if found == () || !found.unknown { return found; }
    let fixed = respelled(typ, parts);
    if fixed != "" { return bad(text + ": did you mean " + fixed + "?"); }
    found
}
fn leading_zero(code) {                // a number after a hyphen that starts with 0
    for j in 0..code.len() - 2 {
        if code.sub_string(j, 2) == "-0" && digits(code.sub_string(j + 2, 1)) { return true; }
    }
    false
}
fn split_code(text, i) {              // text with a hyphen before letter i; "" when there is one already
    let before = text.sub_string(i - 1, 1);
    let next = text.sub_string(i, 1);
    if before == "-" || next == "-" { return ""; }
    let code = text.sub_string(0, i) + "-" + text.sub_string(i);
    if leading_zero(code) || reading(code) != () { return ""; }
    code
}
fn suggest(text) {                    // one hyphen is missing: name the codes it stands for, when any
    let codes = [];
    for i in 1..text.len() {
        let code = split_code(text, i);
        if code != "" { codes.push(code); }
    }
    if codes.len() == 0 { return false; }
    let names = codes[0];
    let last = codes.len() - 1;
    for i in 1..codes.len() {
        let between = ", ";
        if i == last { between = " or "; }
        names += between + codes[i];
    }
    refuse("invalid", text + ": did you mean " + names + "?");
}
fn describe(number, typ, size, limits, equal) {
    let desc = "MISUMI " + number + " shoulder screw, hex socket head, 2019 US catalog p." + cell("types", typ, "page");
    desc += ", thread " + size + ", shoulder tolerance " + cell("types", typ, "tolerance") + " (" + limits + ").";
    desc += " The shoulder is drawn at its nominal diameter and the thread is cosmetic.";
    if equal { desc += " The thread is as large as the shoulder: F is the effective thread; its run-out of 1 to 2 turns past F is not drawn."; }
    desc += " Undercuts, chamfers, the drill point of the socket and identification marks have no printed size and are left out.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let head = fields.part_type.to_string().to_upper();
    let text = head + fields.rest.to_upper();
    let found = reading(text);
    if found != () {
        if found.unknown { suggest(text); }
        refuse("invalid", found.message);
    }
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    let parts = pieces(rest, "-");
    let d = parts[0];
    let row = cell("types", typ, "family") + "-" + d;
    let size_key = row;
    let l10 = tenths(parts[1]);
    let number = typ + d + "-" + short(l10);
    let f = "";
    let m = "";
    if is_listed(typ) {
        f = cell("sizes", row, "F");
        m = cell("sizes", row, "threads");
    } else {
        let letters = letters_of(typ);
        f = short(tenths(after(parts[2], letters[0].len())));
        number += "-" + letters[0] + f;
        if letters.len() == 2 {
            m = after(parts[3], 1);
            number += "-M" + m;
            row += "-" + m;
        } else {
            m = cell("sizes", row, "threads");
        }
    }
    let size = "M" + m;
    size += " x " + cell("threads", size, "pitch");
    let limits = cell("sizes", size_key, cell("types", typ, "tolerance"));
    let params = #{ part_type: typ, rest: rest, len_l: short(l10), f_len: f };
    let desc = describe(number, typ, size, limits, m == d);
    let props = #{ part_number: number, material: cell("types", typ, "material"), thread_size: size, description: desc };
    props.shoulder_tolerance = cell("types", typ, "tolerance") + " (" + limits + ")";
    props.strength_class = cell("types", typ, "strength_class");
    let hardness = optional("types", typ, "hardness");
    if hardness != "" { props.hardness = hardness; }
    let mark = optional("types", typ, "identification");
    if mark != "" { props.identification = mark; }
    #{ configuration: row, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
