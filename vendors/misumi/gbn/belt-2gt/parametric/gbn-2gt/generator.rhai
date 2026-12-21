// GBN 2GT endless timing belts: MISUMI 2019 US catalog p.1430, one printed length list, three printed nominal widths.
fn resolve(fields) {
    let page = table("belts", "2GT", "page").to_string();
    let width = fields.width.to_string();
    let wkey = "W" + width;
    let wmm = table("widths", wkey, "width_mm");
    if wmm == () {
        let wtext = "GBN" + fields.belt_len.to_string() + "-2GT-" + width;
        wtext += ": width code " + width + " is not printed; listed: 40 (4 mm), 60 (6 mm), 90 (9 mm)";
        wtext += " (2019 US catalog p." + page + ")";
        refuse("invalid", wtext);
    }
    let requested = fields.belt_len.to_string();
    let listed = "";
    let found = false;
    let all = table("belts", "2GT", "lengths1").to_string() + "|" + table("belts", "2GT", "lengths2").to_string();
    all += "|" + table("belts", "2GT", "lengths3").to_string();
    for item in all.split("|") {
        if item == requested { found = true; }
        if listed != "" { listed += ", "; }
        listed += item;
    }
    if !found {
        let text = "GBN" + requested + "-2GT-" + width + ": " + requested + " mm is not a listed 2GT belt length";
        text += " (2019 US catalog p." + page + "); listed: " + listed;
        refuse("invalid", text);
    }
    let desc = "MISUMI GBN 2GT (GT2) endless timing belt, pitch 2 mm, 2019 US catalog p." + page;
    desc += ". Printed circumferential length, nominal width and total thickness H; drawn as a straight solid strip, teeth and loop are appearance, approximate. Chloroprene rubber with glass fiber core wire and nylon tooth fabric. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ belt_len: fields.belt_len, width: width };
    let number = "GBN" + requested;
    number += "-2GT-" + width;
    let props = #{ part_number: number, description: desc };
    #{ configuration: wkey, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ belt_len: parameters.belt_len, width: parameters.width }
}
