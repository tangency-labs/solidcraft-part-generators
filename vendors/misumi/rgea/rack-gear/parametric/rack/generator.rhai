// MISUMI rack gears: 2019 US catalog p.1504 (standard lengths) and p.1506 (configurable). The checker gives the same words (src/catalogue.py).
fn num(value) {
    if value == () { refuse("invalid", "a table value the reader needs is missing: the cell has no value"); }
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn say(name, text, page) {
    let message = name + ": ";
    message += text;
    message += " (2019 US catalog p." + page + ")";
    refuse("invalid", message);
}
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
fn is_digit(c) { "0123456789".contains(c) && c != "" }
fn whole(text) {                        // a whole number of at most five digits without a leading zero, or -1
    if text.len() < 1 || text.len() > 5 { return -1; }
    if text.len() > 1 && text.starts_with("0") { return -1; }
    for i in 0..text.len() {
        if !is_digit(text.sub_string(i, 1)) { return -1; }
    }
    parse_int(text)
}
fn starts_field(text, letter) {
    if !text.starts_with(letter) { return -1; }
    whole(text.sub_string(1))
}
fn module_of(head) {
    let found = "";
    for m in table("lists", "modules", "items").to_string().split("|") {
        if found == "" && head.starts_with(m) { found = m; }
    }
    found
}
fn short_module(head) {
    if head.len() < 1 || !"123".contains(head.sub_string(0, 1)) { return false; }
    if head.len() == 1 { return true; }
    let next = head.sub_string(1, 1);
    next != "." && !is_digit(next)
}
fn check_module(typ, head, name, page) {
    let modcode = module_of(head);
    if modcode == "" {
        if short_module(head) {
            let digit = head.sub_string(0, 1);
            let text = "the module is written " + digit;
            text += ".0, as in " + typ + digit;
            say(name, text + ".0", page);
        }
        say(name, "the module is not listed; listed: " + spelled(table("lists", "modules", "items")), page);
    }
    let offered = table("lists", typ, "items");
    if !listed(offered, modcode) {
        let text = typ + " is not offered in module " + modcode;
        text += "; offered: " + spelled(offered);
        say(name, text, page);
    }
    modcode
}
fn standard(name, typ, modcode, tail, fields, page) {
    let base = typ + modcode;
    if tail != "" || fields.len() != 3 {
        let text = "write " + base + "-<nominal>-<N, A, ST or Z>, such as ";
        say(name, text + base + "-500-N", page);
    }
    let nominal = fields[1];
    let holes = fields[2];
    let key = base + "-" + nominal;
    if table("standard", key, "section") == () {
        let text = "nominal " + nominal + " is not listed for " + base;
        text += "; listed: " + spelled(table("lists", base, "items"));
        say(name, text, page);
    }
    if holes == "HT" { say(name, "bottom tapped holes are written A on this page, not HT", page); }
    let offered = table("standard", key, "holes");
    if !listed(offered, holes) {
        let text = "hole machining " + holes + " is not offered for " + key;
        text += "; offered: " + spelled(offered);
        say(name, text, page);
    }
    let length = num(table("standard", key, "L"));
    let positions = [];
    if holes != "N" {
        let count = num(table("standard", key, "K")).to_int();
        let step = num(table("standard", key, "B"));
        let first = (length - step * (count - 1).to_float()) / 2.0;
        for i in 0..count { positions.push(first + i.to_float() * step); }
    }
    #{ table: "standard", key: key, holes: holes, length: length, positions: positions }
}
fn positions_of(name, length, rest, page) {
    let usage = "write the hole positions as -A<a>, then -B<b> and -C<c> for a second and third hole";
    if rest.len() < 1 || rest.len() > 3 { say(name, usage, page); }
    let letters = ["A", "B", "C"];
    let low = num(table("drawing", "pos_min", "value")).to_int();
    let high = num(table("drawing", "pos_max", "value")).to_int();
    let total = 0;
    let positions = [];
    for i in 0..rest.len() {
        let value = starts_field(rest[i], letters[i]);
        if value < 0 { say(name, usage, page); }
        if value < low || value > high {
            let text = letters[i] + " " + value.to_string();
            text += " mm is outside the printed range " + low.to_string();
            text += " to " + high.to_string();
            say(name, text + " mm", page);
        }
        total += value;
        positions.push(total.to_float());
    }
    let margin = num(table("drawing", "pos_margin", "value")).to_int();
    if total > length - margin {
        let text = "the positions add to " + total.to_string();
        text += " mm; the page requires at most L less " + margin.to_string();
        say(name, text + " mm", page);
    }
    positions
}
fn count_of(name, key, length, rest, page) {
    let usage = "write the number of holes and their pitch as -K<k>-B<b>";
    if rest.len() != 2 { say(name, usage, page); }
    let count = starts_field(rest[0], "K");
    let step = starts_field(rest[1], "B");
    if count < 0 || step < 0 { say(name, usage, page); }
    let low = num(table("configurable", key, "k_min")).to_int();
    let high = num(table("configurable", key, "k_max")).to_int();
    if count < low || count > high {
        let text = "K " + count.to_string() + " is outside the printed range ";
        text += low.to_string() + " to " + high.to_string();
        say(name, text + " holes", page);
    }
    low = num(table("drawing", "b_min", "value")).to_int();
    high = num(table("drawing", "b_max", "value")).to_int();
    if step < low || step > high {
        let text = "B " + step.to_string() + " mm is outside the printed range ";
        text += low.to_string() + " to " + high.to_string();
        say(name, text + " mm", page);
    }
    let least = num(table("drawing", "f_min", "value")).to_int();
    let spare = length - step * (count - 1);
    if spare < 2 * least {
        let text = "F = (L - B x (K - 1)) / 2 must be at least " + least.to_string();
        say(name, text + " mm", page);
    }
    let positions = [];
    let first = spare.to_float() / 2.0;
    for i in 0..count { positions.push(first + (i * step).to_float()); }
    positions
}
fn configurable(name, typ, form, modcode, tail, fields, page) {
    let key = typ + modcode;
    let offered = table("configurable", key, "holes");
    if tail == "A" { say(name, "bottom tapped holes are written HT on this page, not A", page); }
    if !listed(offered, tail) {
        let text = "write the hole machining after the module, one of " + spelled(offered);
        say(name, text + " for " + key, page);
    }
    let length = -1;
    if fields.len() >= 2 { length = whole(fields[1]); }
    if length < 0 { say(name, "write the length L in whole mm after " + key + tail, page); }
    let low = num(table("configurable", key, "l_min")).to_int();
    let high = num(table("configurable", key, "l_max")).to_int();
    if length < low || length > high {
        let text = "L " + length.to_string() + " mm is outside the printed range ";
        text += low.to_string() + " to " + high.to_string();
        say(name, text + " mm", page);
    }
    let rest = [];
    for i in 2..fields.len() { rest.push(fields[i]); }
    let positions = [];
    if tail == "N" {
        if rest.len() > 0 { say(name, "with hole machining N the code ends at L", page); }
    } else if form == "position" {
        positions = positions_of(name, length, rest, page);
    } else {
        positions = count_of(name, key, length, rest, page);
    }
    #{ table: "configurable", key: key, holes: tail, length: length.to_float(), positions: positions }
}
fn alteration_of(text) {                // [kind, M] of MC4 or WMC5, or () when the field is not one
    let kind = "";
    if text.starts_with("MC") { kind = "MC"; }
    if text.starts_with("WMC") { kind = "WMC"; }
    if kind == "" { return (); }
    let digits = text.sub_string(kind.len());
    if digits.len() < 1 || digits.len() > 2 { return (); }
    for i in 0..digits.len() {
        if !is_digit(digits.sub_string(i, 1)) { return (); }
    }
    [kind, parse_int(digits)]
}
fn check_size(name, typ, modcode, alt, end_m, page) {
    let sizes = table("alterations", alt + "-" + modcode, "sizes");
    if sizes == () { say(name, alt + " is printed for module 1.0 to 3.0 only", page); }
    if !listed(sizes, end_m.to_string()) {
        let text = alt + " takes M " + spelled(sizes);
        say(name, text + " for module " + modcode, page);
    }
    let stainless = typ == "RGEAS" || typ == "RGEASL";
    if stainless && modcode == "1.0" && end_m == 4 {
        say(name, "M4 is not available for module 1.0 in 304 stainless steel", page);
    }
}
fn check_clear(name, form, spec, alt, page) {
    let positions = spec.positions;
    if positions.len() == 0 { return; }
    let clear = num(table("drawing", "end_clear", "value")).to_int();
    let limit = clear.to_float();
    let short = " of at least " + clear.to_string() + " mm";
    let first = positions[0];
    let letter = "F";
    if form == "position" { letter = "A"; }
    if first < limit { say(name, "with " + alt + " the page requires " + letter + short, page); }
    if form != "position" || alt != "WMC" { return; }
    let spare = spec.length - positions[positions.len() - 1];
    if spare < limit { say(name, "with WMC the page requires L - A - B - C" + short, page); }
}
fn check_altered(name, typ, form, modcode, spec, alt, end_m, page) {
    check_size(name, typ, modcode, alt, end_m, page);
    check_clear(name, form, spec, alt, page);
    let factor = num(table("drawing", "end_factor", "value"));
    let needed = 2.0 * factor * end_m.to_float() + 1.0;
    if alt == "WMC" && spec.length < needed {
        say(name, "the two end taps would meet; that part is not modeled", page);
    }
}
fn check_fits(name, spec, size, page) {
    let positions = spec.positions;
    if positions.len() == 0 { return; }
    let radius = size.to_float() / 2.0;
    if spec.holes == "Z" { radius = num(table(spec.table, spec.key, "d2")) / 2.0; }
    let bad = positions[0] < radius + 0.1;
    if spec.length - positions[positions.len() - 1] < radius + 0.1 { bad = true; }
    for i in 1..positions.len() {
        if positions[i] - positions[i - 1] < 2.0 * radius + 0.1 { bad = true; }
    }
    if bad { say(name, "a hole would break out of an end face or into the next hole; that part is not modeled", page); }
}
fn mounting(spec, size, form) {             // the parameters of the mounting holes
    let holes = spec.holes;
    let positions = spec.positions;
    let count = positions.len();
    let x1 = 60.0;
    let step = 60.0;
    let third = 120.0;
    let repeat = 2;
    let has_third = false;
    if count > 0 { x1 = positions[0]; }
    if count > 1 { step = positions[1] - positions[0]; }
    let uneven = count == 3 && form == "position";
    if uneven {
        third = positions[2] - positions[0];
        has_third = true;
    } else if count > 1 {
        repeat = count;
    }
    let bottom = count > 0 && (holes == "A" || holes == "HT");
    let side = count > 0 && holes == "ST";
    let bored = count > 0 && holes == "Z";
    let p = #{ x1: x1, rep_s: step, third_s: third, rep_n: repeat };
    let flags = #{ bot_on: 0, bot_rep: 0, bot_third: 0, bot_m: 0, bot_rm: 0, bot_tm: 0, side_on: 0, side_rep: 0, side_third: 0, side_m: 0, side_rm: 0, side_tm: 0, cb_on: 0, cb_rep: 0, cb_third: 0 };
    for key in flags.keys() { p[key] = flags[key]; }
    let more = 0;
    if count > 1 { more = 1; }
    let last = 0;
    if has_third { last = 1; }
    let kind = "";
    if bottom { kind = "bot"; }
    if side { kind = "side"; }
    if kind != "" {
        p[kind + "_on"] = 1;
        p[kind + "_rep"] = more;
        p[kind + "_third"] = last;
        p[kind + "_m"] = size;
        p[kind + "_rm"] = more * size;
        p[kind + "_tm"] = last * size;
    }
    if bored {
        p.cb_on = 1;
        p.cb_rep = more;
        p.cb_third = last;
    }
    p
}
fn last_alteration(parts) {
    if parts.len() < 2 { return (); }
    alteration_of(parts[parts.len() - 1])
}
fn read_body(name, typ, form, modcode, tail, body, page) {
    if form == "std" || form == "economy" { return standard(name, typ, modcode, tail, body, page); }
    configurable(name, typ, form, modcode, tail, body, page)
}
fn check_start(typ, rest) {
    let first = rest.sub_string(0, 1);
    if is_digit(first) { return; }
    if "ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(first) { return; }
    refuse("invalid", "`" + typ + rest + "` is not a MISUMI rack gears ordering code");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.tail.to_upper();
    check_start(typ, rest);
    let name = typ + rest;
    let page = table("types", typ, "page").to_string();
    let form = table("types", typ, "form").to_string();
    let parts = rest.split("-");
    let head = parts[0];
    let modcode = check_module(typ, head, name, page);
    let tail = head.sub_string(modcode.len());
    let alt = "";
    let end_m = 0;
    let count = parts.len();
    let found = last_alteration(parts);
    if found != () {
        alt = found[0];
        end_m = found[1];
        count = count - 1;
    }
    let body = [];
    for i in 0..count { body.push(parts[i]); }
    let spec = read_body(name, typ, form, modcode, tail, body, page);
    let size = num(table(spec.table, spec.key, "M")).to_int();
    if alt != "" { check_altered(name, typ, form, modcode, spec, alt, end_m, page); }
    check_fits(name, spec, size, page);
    build(typ, name, form, modcode, spec, size, alt, end_m, page)
}
fn build(typ, name, form, modcode, spec, size, alt, end_m, page) {
    let section = table(spec.table, spec.key, "section").to_string();
    let length = spec.length;
    let mod_value = parse_float(modcode);
    let pitch = 3.141592653589793 * mod_value;
    let half = pitch / 4.0 + mod_value * 0.36397023426620234;
    let gaps = ((length - 0.02 + half) / pitch).floor().to_int() + 1;
    let params = mounting(spec, size, form);
    params.bar_l = length;
    params.gaps = gaps;
    let drill = 5.0;
    let deep = 9.0;
    if size > 0 && spec.holes != "Z" && spec.holes != "N" {
        drill = num(table("threads", "M" + size.to_string(), "tap_drill"));
        deep = num(table("drawing", "tap_factor", "value")) * size.to_float();
    }
    params.bot_d = drill;
    params.bot_l = deep;
    params.side_d = drill;
    params.side_l = deep;
    params.cb_d1 = 5.5;
    params.cb_d2 = 9.5;
    params.cb_z = 5.5;
    if spec.holes == "Z" {
        params.cb_d1 = num(table(spec.table, spec.key, "d1"));
        params.cb_d2 = num(table(spec.table, spec.key, "d2"));
        params.cb_z = num(table(spec.table, spec.key, "Z1"));
    }
    params.end_d = 5.0;
    params.end_l = 12.0;
    params.end_m = 0;
    params.far_m = 0;
    if alt != "" {
        params.end_d = num(table("threads", "M" + end_m.to_string(), "tap_drill"));
        params.end_l = num(table("drawing", "end_factor", "value")) * end_m.to_float();
        params.end_m = end_m;
        if alt == "WMC" { params.far_m = end_m; }
    }
    let material = table("types", typ, "material");
    let desc = "MISUMI " + name + " rack gear, module " + modcode;
    desc += ", 20 deg pressure angle, 2019 US catalog p." + page;
    desc += ". The tooth depth below the pitch line (1.25 x module) is not printed and is approximate.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: name, material: material, surface: table("types", typ, "surface"), description: desc };
    #{ configuration: section, parameters: params, properties: props }
}
