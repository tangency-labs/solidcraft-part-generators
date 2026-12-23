// MISUMI press-in extrusion end caps, 2019 US catalog p.2721: every cap but the L-shaped 404020.
fn upper(value) {
    if value == () { return ""; }
    value.to_string().to_upper()
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn unknown(text) {
    "`" + text + "` is not a MISUMI extrusion end cap ordering code"
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(key, family, number, color) {
    let page = "(2019 US catalog p.2721)";
    let name = key;
    if color != "" { name += "-" + color; }
    if table("caps", key, "extrusion") == () {
        if family == "HFCR5" { return name + ": the only R cap listed is HFCR5-2020 " + page; }
        if number == "2080" {
            return name + ": no 2080 cap is listed; the page says to use two HFC5-2040 on HFS5-2080 " + page;
        }
        let text = name + ": size " + number + " is not listed ";
        return text + page + "; listed: " + spelled(table("lists", "numbers", "items"));
    }
    if color == "" {
        let text = name + ": the color is part of the code: " + key;
        return text + "-B (black) or " + key + "-S (light gray) " + page;
    }
    if table("colors", color, "color") == () {
        let text = name + ": color " + color + " is not listed " + page;
        return text + "; listed: B (black), S (light gray)";
    }
    ""
}
fn answer(key, color) {
    let number = key + "-" + color;
    let extrusion = table("caps", key, "extrusion");
    let desc = "MISUMI " + number + " press-in extrusion end cap for " + extrusion;
    desc += ", 2019 US catalog p.2721. The press-in pins are approximate: their shape, size and place are not printed.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ family: key, color: color };
    let props = #{ part_number: number, material: "Polyamide", color: table("colors", color, "color"), applicable_extrusion: extrusion, description: desc };
    #{ configuration: key, parameters: params, properties: props }
}
fn angled_cap(key) { key == "HFC30A5" || key == "HFC45A5" || key == "HFC60A5" }
fn meant(text, name) { refuse("invalid", text + ": did you mean " + name + "?"); }
fn listed(key) { table("caps", key, "extrusion") != () }
fn color_stuck_on(text, stem, joined, letter) {     // the hyphen before the color is missing
    if angled_cap(stem) {
        if joined == letter { meant(text, stem + "-" + letter); }
        return;
    }
    if joined.len() < 2 || !joined.ends_with(letter) { return; }
    let key = stem + "-" + joined.sub_string(0, joined.len() - 1);
    if listed(key) { meant(text, key + "-" + letter); }
}
fn missing_hyphen(stem, joined, color) {        // always refuses
    let text = stem + joined;
    if color != "" { text += "-" + color; }
    if color == "" { color_stuck_on(text, stem, joined, "B"); }
    if color == "" { color_stuck_on(text, stem, joined, "S"); }
    let key = stem + "-" + joined;
    if !angled_cap(stem) && listed(key) {
        let shown = color;
        if shown == "" { shown = "B"; }
        meant(text, key + "-" + shown);
    }
    refuse("invalid", unknown(text));
}
fn number_with_color(text, family, number, letter) {     // HFC5-2020B
    if number.len() < 2 || !number.ends_with(letter) { return; }
    let key = family + "-" + number.sub_string(0, number.len() - 1);
    if listed(key) { meant(text, key + "-" + letter); }
}
fn checked(key, family, number, color) {
    let wrong = problem(key, family, number, color);
    if wrong != "" { refuse("invalid", wrong); }
    answer(key, color)
}
fn plain(family, number, color) {
    let key = family + "-" + number;
    let text = key;
    if color != "" { text += "-" + color; }
    if color == "" { number_with_color(text, family, number, "B"); }
    if color == "" { number_with_color(text, family, number, "S"); }
    if key == "HFC5-404020" { refuse("invalid", unknown(text)); }     // the other design draws it
    checked(key, family, number, color)
}
fn stuck(fields, color) {
    let stem = upper(fields.angled);
    if stem == "" { stem = upper(fields.family); }
    missing_hyphen(stem, upper(fields.joined), color);
}
fn resolve(fields) {
    let color = upper(fields.color);
    if fields.joined != () { stuck(fields, color); }
    if fields.angled != () {
        let key = upper(fields.angled);
        return checked(key, key, "", color);
    }
    plain(upper(fields.family), upper(fields.number), color)
}

fn fields(configuration, parameters) {
    let color = parameters.color;
    if angled_cap(configuration) { return #{ angled: configuration, color: color }; }
    let parts = configuration.split("-");
    #{ family: parts[0], number: parts[1], color: color }
}
