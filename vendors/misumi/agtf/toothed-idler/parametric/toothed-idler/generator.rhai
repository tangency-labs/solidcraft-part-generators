// AGTF, BGTF, AGTFW and BGTFW toothed idlers for 2GT, 3GT and 5GT belts: MISUMI 2019 US catalog pp.1424-1425, one row per printed size.
// The words of every refusal are the checker's (src/catalogue.py).
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
// The value after FC: one to three digits, and at most one decimal.
fn whole(text) { text.len() <= 3 && digits(text) }
fn tenth(text) { text.len() == 1 && digits(text) }
fn fc_value(value) {
    let pieces = value.split(".");
    if pieces.len() > 2 { return false; }
    if !whole(pieces[0]) { return false; }
    if pieces.len() == 1 { return true; }
    tenth(pieces[1])
}
fn alteration(text) {
    if text == "NFC" || text == "LFC" || text == "RFC" { return true; }
    if !text.starts_with("FC") { return false; }
    fc_value(text.sub_string(2))
}
fn offered(typ, key) {
    if table("sizes", key) == () { return false; }
    let letter = "C";
    if table("types", typ, "table") == "both" { letter = "W"; }
    if !key.starts_with(letter) { return false; }
    table("types", typ, "column") == "aluminum" || table("sizes", key, "steel") == "yes"
}
fn printed(typ, key) {                  // the code of one size, written as the page writes it
    let teeth = table("sizes", key, "teeth").to_int().to_string();
    let belt = table("sizes", key, "belt");
    if table("types", typ, "table") != "both" { return typ + teeth + belt; }
    let text = typ + teeth + "-" + belt;
    text + "-" + table("sizes", key, "d").to_int().to_string()
}
// The code read: #{ ok } with the row and the code, #{ kind, message } for a refusal, or () when the text is not written as a code.
fn read(typ, rest) {
    let name = typ + rest;
    let parts = rest.split("-");
    let count = parts.len();
    let head = parts[0];
    let next = 1;
    let spread = false;
    if head.len() <= 2 && digits(head) && count > 1 {
        head += parts[1];
        next = 2;
        spread = true;
    }
    let at = head.len() - 6;            // <teeth><GT or YU><four digits>
    if at < 1 || at > 2 { return (); }
    let teeth = head.sub_string(0, at);
    let family = head.sub_string(at, 2);
    let belt = head.sub_string(at + 2);
    if !digits(teeth) || !digits(belt) || (family != "GT" && family != "YU") { return (); }
    let shaft = "";
    if next < count && parts[next].len() <= 2 && digits(parts[next]) {
        shaft = parts[next];
        next += 1;
    }
    let altered = false;
    for i in next..count {
        if !alteration(parts[i]) { return (); }
        altered = true;
    }
    let page = " (2019 US catalog p.1425)";
    if family == "YU" { return #{ kind: "not_modelled", message: name + ": 8YU belts are not modeled, only 2GT, 3GT and 5GT" + page }; }
    let double = table("types", typ, "table") == "both";
    let letter = "C";
    if double { letter = "W"; }
    let size = teeth + "GT" + belt;
    let key = letter + size;
    let start = name + ": " + teeth + " teeth GT" + belt;
    if table("sizes", key) == () {
        let other = typ + "W";
        let there = "W" + size;
        let where = "a bearing on both sides";
        if double {
            other = typ.sub_string(0, typ.len() - 1);
            there = "C" + size;
            where = "a center bearing";
        }
        if offered(other, there) {
            let text = start + " is listed only with " + where + page;
            return #{ kind: "invalid", message: text + "; did you mean " + printed(other, there) + "?" };
        }
        let pitch = belt.sub_string(0, 1);
        let items = table("lists", typ + "-" + pitch, "items");
        let found = "no " + pitch + "GT size is offered as " + typ;
        if items != () {
            found = "listed for " + typ + " with " + pitch + "GT belts: ";
            let first = true;
            for item in items.split("|") {
                if item == "" { continue; }
                if !first { found += ", "; }
                found += item;
                first = false;
            }
        }
        return #{ kind: "invalid", message: start + " is not listed" + page + "; " + found };
    }
    if !offered(typ, key) {
        let aluminum = "A" + typ.sub_string(1);
        let text = name + ": this size is not offered as " + typ + ", only as " + aluminum + page;
        return #{ kind: "invalid", message: text + "; did you mean " + printed(aluminum, key) + "?" };
    }
    let good = printed(typ, key);
    let meant = "; did you mean " + good + "?";
    if altered {
        let text = name + ": the alterations FC, NFC, LFC and RFC" + page;
        return #{ kind: "not_modelled", message: text + " are not modeled; without one the code is " + good };
    }
    let d = table("sizes", key, "d").to_int().to_string();
    if !double && shaft != "" { return #{ kind: "invalid", message: name + ": a center bearing code has no shaft diameter" + page + meant }; }
    if double && shaft == "" { return #{ kind: "invalid", message: name + ": the shaft diameter is part of the code" + page + meant }; }
    if double && shaft != d {
        let text = name + ": the shaft diameter of this size is " + d + " mm" + page;
        return #{ kind: "invalid", message: text + meant };
    }
    if spread != double { return #{ kind: "invalid", message: name + ": did you mean " + good + "?" }; }
    #{ ok: true, key: key, code: good }
}
fn suggest(typ, rest) {                 // the code lacks a hyphen: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 0..rest.len() {
        if i == 0 || rest.sub_string(i, 1) == "-" || rest.sub_string(i - 1, 1) == "-" { continue; }
        let text = rest.sub_string(0, i) + "-" + rest.sub_string(i);
        let found = read(typ, text);
        if found == () || found.ok != true { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = found.code;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI toothed idler ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.joined.to_upper();
    if rest.starts_with("-") || rest.starts_with(".") || rest.starts_with("_") || rest.starts_with("/") { rest = rest.sub_string(1); }
    let found = read(typ, rest);
    if found == () { suggest(typ, rest); }
    if found.ok != true { refuse(found.kind, found.message); }

    let key = found.key;
    let number = found.code;
    let pitch = table("sizes", key, "belt").sub_string(2, 1) + " mm";
    let text = "MISUMI " + number + " toothed idler, " + table("sizes", key, "teeth").to_int().to_string() + " teeth, ";
    text += table("sizes", key, "belt") + " belt (pitch " + pitch + "), bearing " + table("sizes", key, "bearings");
    text += ", 2019 US catalog p.1425. O.D., E, F, A, W, d, D and B as printed, P.D. " + table("sizes", key, "pd").to_string() + " mm. ";
    text += "The teeth are not modeled: a plain cylinder at the O.D. (appearance, approximate). The flanges are straight discs and ";
    text += "the bearings plain rings (appearance, approximate). https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let kind = table("types", typ);
    let params = #{ part_type: typ, joined: number.sub_string(typ.len()) };
    let props = #{ part_number: number, material: kind.material, flange_material: kind.flange_material, bearing_material: kind.bearing_material, surface: kind.surface, bearings: table("sizes", key, "bearings"), applicable_belt: table("sizes", key, "belt"), teeth: table("sizes", key, "teeth").to_int(), pitch_diameter: table("sizes", key, "pd").to_string() + " mm", description: text };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.joined }
}
