// MISUMI DWSS simultaneous grinding spacers: 2019 US catalog p.2322, one row per printed D range.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn tenths(tbl, row, col) { (10.0 * tnum(tbl, row, col)).round().to_int() }
fn shown(value) {                       // 12 or 12.5, from tenths
    let text = ((value - value % 10) / 10).to_int().to_string();
    if value % 10 != 0 { text += "." + (value % 10).to_int().to_string(); }
    text
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn read_number(text) {                  // tenths of 33 or 33.5; -1 when it is not written like that
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) || parts[0].len() > 4 { return -1; }
    if parts[0].len() > 1 && parts[0].starts_with("0") { return -1; }
    let value = 10 * parse_int(parts[0]);
    if parts.len() == 1 { return value; }
    if !digits(parts[1]) || parts[1].len() != 1 { return -1; }
    value + parse_int(parts[1])
}
fn outside(name, letter, value, low, high) {
    let text = name + ": " + letter + " " + shown(value) + " mm is outside the printed ";
    text + shown(low) + " to " + shown(high) + " mm"
}
fn row_of(d) {
    for key in table("lists", "rows", "items").to_string().split("|") {
        if tenths("sizes", key, "d_min") <= d && d <= tenths("sizes", key, "d_max") { return key; }
    }
    ""
}
fn d_range(name, d, page) {
    let low = 100000;
    let high = 0;
    for key in table("lists", "rows", "items").to_string().split("|") {
        low = if tenths("sizes", key, "d_min") < low { tenths("sizes", key, "d_min") } else { low };
        high = if tenths("sizes", key, "d_max") > high { tenths("sizes", key, "d_max") } else { high };
    }
    outside(name, "D", d, low, high) + " " + page
}
fn not_step(name, d, page) {
    let down = d - d % 5;
    let text = name + ": D " + shown(d) + " mm is not a 0.5 mm step; the nearest are ";
    text + shown(down) + " and " + shown(down + 5) + " " + page
}
fn bad_number(name, letter, written, page) {
    let text = name + ": " + letter;
    text += " " + written;
    text + " is not a number in 0.1 mm steps, such as 12 or 12.5 " + page
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, texts) {
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let letters = ["D", "V", "L"];
    let name = typ;
    for i in 0..letters.len() { name += "-" + letters[i] + texts[i]; }
    let values = [];
    for i in 0..letters.len() {
        let value = read_number(texts[i]);
        if value < 0 {
            let letter = letters[i];
            let written = texts[i];
            return bad_number(name, letter, written, page);
        }
        values.push(value);
    }
    let d = values[0];
    if d % 5 != 0 { return not_step(name, d, page); }
    let key = row_of(d);
    if key == "" { return d_range(name, d, page); }
    size_problem(typ, name, page, key, values)
}
fn number_text(part, letter) {         // "12.5" of V12.5; "" when the part is not the letter and a number
    if part.len() < 2 || part.len() > 7 || !part.starts_with(letter) { return ""; }
    let text = part.sub_string(1);
    for c in text.split("") { if c != "" && !("0123456789.".contains(c)) { return ""; } }
    text
}
fn split_code(rest) {                   // rest: -D..-V.. as printed; () when it is not written like that
    let letters = ["D", "V", "L"];
    let parts = rest.split("-");
    if parts.len() != letters.len() + 1 || parts[0] != "" { return (); }
    let texts = [];
    for i in 0..letters.len() {
        let text = number_text(parts[i + 1], letters[i]);
        if text == "" { return (); }
        texts.push(text);
    }
    texts
}
fn suggest(typ, rest) {                 // the code lacks a hyphen: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 0..rest.len() {
        let more = rest.sub_string(0, i);
        more += "-" + rest.sub_string(i);
        let texts = split_code(more);
        if texts == () { continue; }
        if problem(typ, texts) != "" { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + more;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI DCL, MCL and DWSS spacers ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn small_v(key, v) {
    v == tenths("sizes", key, "v_solid") || v == tenths("sizes", key, "v_small_1") || v == tenths("sizes", key, "v_small_2")
}
fn in_tenths(text) { (10.0 * parse_float(text)).round().to_int() }
fn gap_at(key, long) {                  // the printed D - V of the L tier, in tenths
    let ends = table("sizes", key, "tier_l").to_string().split("|");
    let gaps = table("sizes", key, "tier_gap").to_string().split("|");
    for i in 0..ends.len() {
        if long <= in_tenths(ends[i]) { return in_tenths(gaps[i]); }
    }
    refuse("invalid", "no tier for this L in the table row " + key);
}
fn tool_steel_problem(typ, name, page, key, d) {
    if !typ.starts_with("DWSSK") || table("sizes", key, "tool_steel") == "yes" { return ""; }
    let other = "DWSS" + typ.sub_string(5) + name.sub_string(typ.len());
    let text = name + ": D " + shown(d) + " mm is not available in DWSSKB and DWSSKM; " + other;
    text + " is the 1045 carbon steel type with the same surface treatment " + page
}
fn v_problem(name, page, key, d, v) {
    let low = tenths("sizes", key, "v_from");
    let high = tenths("sizes", key, "v_max");
    if small_v(key, v) || v % 5 == 0 && low <= v && v <= high { return ""; }
    let text = name + ": V " + shown(v) + " mm is not listed for D " + shown(d);
    text += " mm: 0, 2, 2.6 or 0.5 mm steps from " + shown(low);
    text + " to " + shown(high) + " " + page
}
fn l_problem(typ, name, page, key, d, long) {
    let low = tenths("sizes", key, "l_min");
    let high = tenths("sizes", key, "l_max");
    if long < low || long > high {
        let text = outside(name, "L", long, low, high);
        return text + " for D " + shown(d) + " mm " + page;
    }
    if typ == "DWSSS" && long < tenths("drawing", "stainless_l_min", "value") {
        let text = name + ": L " + shown(long) + " mm is too short for DWSSS; the page prints L >= ";
        return text + tnum("drawing", "stainless_l_min", "value").to_int().to_string() + " " + page;
    }
    ""
}
fn size_problem(typ, name, page, key, values) {
    let d = values[0];
    let v = values[1];
    let long = values[2];
    let wrong = v_problem(name, page, key, d, v);
    if wrong != "" { return wrong; }
    wrong = l_problem(typ, name, page, key, d, long);
    if wrong != "" { return wrong; }
    let gap = gap_at(key, long);
    if d - v < gap {
        let wall = if d >= v { shown(d - v) } else { "-" + shown(v - d) };
        let text = name + ": D - V is " + wall + " mm; at L " + shown(long);
        return text + " mm the page prints D - V >= " + shown(gap) + " " + page;
    }
    let ratio = tnum("drawing", "length_ratio", "value").to_int();
    if v == 0 || long <= ratio * v {                    // V 0 has no bore, so the bore length condition has nothing to limit
        return tool_steel_problem(typ, name, page, key, d);     // asked last, so that the DWSS code it names is offered
    }
    let text = name + ": L " + shown(long) + " mm is over V x " + ratio.to_string();
    text += " = " + shown(ratio * v) + " mm; the page prints L <= V x ";
    text + ratio.to_string() + " " + page
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let rest = "-" + fields.after.to_upper();
    let texts = split_code(rest);
    if texts == () { suggest(typ, rest); }
    let wrong = problem(typ, texts);
    if wrong != "" { refuse("invalid", wrong); }

    let d = read_number(texts[0]);
    let v = read_number(texts[1]);
    let long = read_number(texts[2]);
    let key = row_of(d);
    let number = typ + "-D" + shown(d) + "-V" + shown(v) + "-L" + shown(long);
    let params = #{ part_type: typ, d_code: shown(d), v_code: shown(v), l_code: shown(long) };
    params.outer_d = d.to_float() / 10.0;
    params.length = long.to_float() / 10.0;
    params.bored = if v > 0 { 1 } else { 0 };
    let middle = (tnum("drawing", "grind_V_lower", "value") + tnum("drawing", "grind_V_upper", "value")) / 2.0;
    params.bore_d = if v > 0 { (v.to_float() + 10.0 * middle) / 10.0 } else { 1.0 };
    let desc = "MISUMI " + number + " simultaneous grinding spacer, 2019 US catalog p." + table("types", typ, "page").to_string();
    desc += ". D and L are drawn at their nominal values";
    if v > 0 { desc += ", the bore at V + 0.2, the middle of the printed +0.1/+0.3"; }
    desc += "; the edge chamfers are not modeled. The page offers these spacers in orders of more than one, ground together, at most ";
    desc += table("sizes", key, "max_qty").to_string() + " pieces.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), hardness: table("types", typ, "hardness"), tolerances: "D 0/-0.2, V +0.3/+0.1, L +-0.05 mm", description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let after = "D" + parameters.d_code + "-V" + parameters.v_code + "-L" + parameters.l_code;
    #{ part_type: parameters.part_type, after: after }
}
