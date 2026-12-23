// MISUMI press-in extrusion end cap HFC5-404020 (L-shaped), 2019 US catalog p.2721.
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
fn resolve(fields) {
    let color = upper(fields.color);
    let wrong = problem("HFC5-404020", "HFC5", "404020", color);
    if wrong != "" { refuse("invalid", wrong); }
    answer("HFC5-404020", color)
}

fn fields(configuration, parameters) {
    #{ family: "HFC5", leg: "404020", color: parameters.color }
}
