// MISUMI slide blocks: 2019 US catalog p.732. The words and the order of every refusal are the checker's (src/catalogue.py).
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
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn number_shaped(text) {                 // 0, 15, 12.5: no leading zero, at most three decimals
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return false; }
    if parts[0].len() > 4 || (parts[0].len() > 1 && parts[0].starts_with("0")) { return false; }
    parts.len() == 1 || (digits(parts[1]) && parts[1].len() <= 3)
}
fn shown(text) {                         // 50 for 50, 50.0 and 50.00
    let value = parse_float(text).to_string();
    if value.ends_with(".0") { value = value.sub_string(0, value.len() - 2); }
    value
}
fn token(text) {                         // "B50" -> name B, value 50; a value may be missing; () for anything else
    let name = "";
    let value = "";
    for c in text.split("") {
        if c == "" { continue; }
        if value == "" && "ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c) { name += c; } else { value += c; }
    }
    if name == "" || (value != "" && !number_shaped(value)) { return (); }
    #{ name: name, value: value }
}
// 120-B50-C20-T10-L100[-alteration]; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() < 5 || !number_shaped(parts[0]) { return (); }
    let letters = ["A", "B", "C", "T", "L"];
    let size = #{ A: parts[0] };
    let names = "";
    let values = #{};
    for i in 1..parts.len() {
        let found = token(parts[i]);
        if found == () { return (); }
        if i <= 4 {
            if found.name != letters[i] || found.value == "" { return (); }
            size[found.name] = found.value;
        } else {
            if names != "" { names += "|"; }
            names += found.name;
            values[found.name] = found.value;
        }
    }
    #{ size: size, names: names, values: values }
}
fn whole(value) { !shown(value).contains(".") }
fn range_problem(name, size, page) {
    for letter in ["A", "B", "C", "T", "L"] {
        let value = parse_float(size[letter]);
        let least = cell("ranges", letter, "min");
        let most = cell("ranges", letter, "max");
        if !whole(size[letter]) || value < parse_float(least) || value > parse_float(most) {
            let text = name + ": " + letter + " must be " + least;
            return text + " to " + most + " mm in 1 mm steps " + page;
        }
    }
    let step = parse_float(size.B) - parse_float(size.T);
    if step < num("drawing", "step_min", "value") || step > num("drawing", "step_max", "value") {
        return name + ": B - T must be " + cell("drawing", "step_min", "value") + " to " + cell("drawing", "step_max", "value") + " mm " + page;
    }
    if parse_float(size.A) - 2.0 * parse_float(size.C) < num("drawing", "top_min", "value") {
        return name + ": A - 2C must be " + cell("drawing", "top_min", "value") + " mm or more " + page;
    }
    if parse_float(size.C) > num("drawing", "wide_c", "value") && parse_float(size.L) > num("drawing", "wide_l", "value") {
        let text = name + ": L must be " + cell("drawing", "wide_l", "value") + " mm or less when C is over ";
        return text + cell("drawing", "wide_c", "value") + " mm " + page;
    }
    ""
}
fn of(values, name) { parse_float(values[name]) }
// The Machining Limits: where the material between holes, or between a hole and an edge, is thinner than b. "" when it is nowhere.
fn tight_side(key, v, size, edge, apart) {
    let height = of(size, "B");
    if key == "SS" {
        if of(v, "SS") < edge { return "below the hole"; }
        if height - of(v, "SS") < edge { return "above the hole"; }
        return "";
    }
    if of(v, "SQ") < edge { return "between a hole and the side"; }
    if of(size, "A") - 2.0 * of(v, "SQ") < apart { return "between the left and the right holes"; }
    if of(v, "Y") < edge { return "below the lower holes"; }
    if of(v, "G") < apart { return "between the lower and the upper holes"; }
    let upper = of(v, "Y") + of(v, "G");
    if height - upper < edge { return "above the upper holes"; }
    let across = of(v, "SQ") - of(size, "C");
    if across < 0.0 { across = 0.0; }
    let under = of(size, "T") - upper;
    if under < 0.0 { under = 0.0; }
    if across * across + under * under < edge * edge { return "between an upper hole and the shoulder"; }
    ""
}
fn tight_top(v, size, edge, apart, depth, b) {
    let top = of(size, "A") - 2.0 * of(size, "C");
    if of(v, "JD") < edge { return "between the holes and the left edge of the top"; }
    if top - of(v, "JD") < edge { return "between the holes and the right edge of the top"; }
    if of(v, "Y") < edge { return "between the front hole and the front end"; }
    if of(v, "G") < apart { return "between the two holes"; }
    if of(size, "L") - of(v, "Y") - of(v, "G") < edge { return "between the rear hole and the rear end"; }
    if of(size, "B") - depth < b { return "below the holes"; }
    ""
}
fn groove_problem(name, v, size, page) {
    let least = num("drawing", "groove_min", "value");
    if of(v, "TM") < least || of(v, "F") < least { return name + ": TM and F must be " + shown(least.to_string()) + " mm or more " + page; }
    let most = of(size, "A") / 2.0 - num("drawing", "groove_rest", "value");
    if of(v, "TM") + of(v, "F") > most { return name + ": TM + F must be " + shown(most.to_string()) + " mm or less for A " + shown(size.A) + " " + page; }
    ""
}
fn hole_problem(name, key, v, size, page) {
    let sizes = cell("lists", "M", "items");
    if !listed(sizes, v.M) { return name + ": M " + v.M + " is not listed " + page + "; listed: " + spelled(sizes); }
    let m = parse_float(v.M);
    let b = num("limits", v.M, "b");
    let what = "";
    if key == "JD" {
        what = tight_top(v, size, m / 2.0 + b, m + b, m * num("drawing", "tap_factor", "value"), b);
    } else {
        what = tight_side(key, v, size, m / 2.0 + b, m + b);
    }
    if what == "" { return ""; }
    let text = name + ": " + key + " leaves less than " + cell("limits", v.M, "b");
    text + " mm " + what + " " + page
}
fn alteration_problem(typ, name, code, page) {
    let key = code.names.split("|")[0];
    if key == "" { return ""; }
    let all = cell("lists", "alterations", "items");
    if !listed(all, key) {
        let text = name + ": the alteration ";
        text += key + " is not printed for ";
        text += typ;
        let said = text + " ";
        said += page + "; printed: ";
        said += spelled(all);
        return said;
    }
    let reason = table("alterations", key, "refused");
    if reason != () {
        let said = name + ": ";
        said += key + " is not modeled ";
        said += page + ": ";
        said += reason;
        return said;
    }
    let wanted = cell("alterations", key, "fields");
    let complete = code.names == wanted;
    for field in wanted.split("|") {
        if code.values[field] == "" { complete = false; }
    }
    if !complete {
        let said = name + ": ";
        said += key + " is written ";
        said += cell("alterations", key, "form") + ", one alteration to a code ";
        said += page;
        return said;
    }
    for field in wanted.split("|") {
        let given = code.values[field];
        let right = field == "M";
        if !right && whole(given) { right = of(code.values, field) >= 1.0; }
        if !right {
            let said = name + ": ";
            said += field + " must be a whole number of millimeters, 1 or more ";
            said += page;
            return said;
        }
    }
    if key == "TM" { return groove_problem(name, code.values, code.size, page); }
    hole_problem(name, key, code.values, code.size, page)
}
// Why the code is not made here, or "" when it is; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(rest);
    if code == () { return (); }
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let name = typ + "-A" + rest;
    let found = range_problem(name, code.size, page);
    if found == "" { found = alteration_problem(typ, name, code, page); }
    found
}
fn suggest(typ, rest) {                  // one hyphen is missing: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        if rest.sub_string(i - 1, 1) == "-" || rest.sub_string(i, 1) == "-" { continue; }
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if problem(typ, code) != "" { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + "-A" + code;
    }
    if last == "" { refuse("invalid", "`" + typ + "-A" + rest + "` is not a MISUMI slide block ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + "-A" + rest + ": did you mean " + names + last + "?");
}
fn printed_size(size) {
    let text = shown(size.A);
    for letter in ["B", "C", "T", "L"] { text += "-" + letter + shown(size[letter]); }
    text
}
// The parameters of an alteration; the others keep the values of the design, where their features are switched off
fn alteration_params(params, code) {
    let v = code.values;
    let key = code.names.split("|")[0];
    if key == "SS" { params.side_z = of(v, "SS"); }
    if key == "SQ" { params.sq_x = of(v, "SQ"); params.row_z = of(v, "Y"); params.row_p = of(v, "G"); }
    if key == "JD" { params.jd_x = of(v, "JD"); params.top_y = of(v, "Y"); params.top_p = of(v, "G"); }
    if key == "TM" { params.tm_x = of(v, "TM"); params.tm_f = of(v, "F"); }
    params
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.tail.to_string().to_upper();
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" && wrong.contains(" is not modeled ") { refuse("not_modelled", wrong); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let key = code.names.split("|")[0];
    let plain = printed_size(code.size);
    let row = "PLAIN";
    let extra = "";
    if key != "" {
        row = key;
        for field in cell("alterations", key, "fields").split("|") {
            let given = code.values[field];
            if field != "M" { given = shown(given); }
            plain += "-" + field;
            plain += given;
        }
        if key != "TM" { row += "-M" + code.values.M; }
        extra = " " + key + ": " + cell("alterations", key, "text") + ".";
    }
    let number = typ + "-A";
    number += plain;
    let desc = "MISUMI " + number;
    desc += " slide block, 2019 US catalog p." + cell("types", typ, "page");
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI." + extra;
    desc += " T is drawn at the middle of its printed limits -0.1/-0.05. The edges, printed as chamfered C0.2 to C0.5, are drawn sharp.";
    let middle = (num("drawing", "t_lower", "value") + num("drawing", "t_upper", "value")) / 2.0;
    let params = #{ part_type: typ, rest: plain, base_a: of(code.size, "A"), height_b: of(code.size, "B"), shoulder_c: of(code.size, "C"),
        flange_t: of(code.size, "T") + middle, len_l: of(code.size, "L") };
    let props = #{ part_number: number, material: cell("types", typ, "material"), description: desc };
    if table("types", typ, "surface") != () { props.surface_treatment = cell("types", typ, "surface"); }
    #{ configuration: row, parameters: alteration_params(params, code), properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, tail: parameters.rest }
}
