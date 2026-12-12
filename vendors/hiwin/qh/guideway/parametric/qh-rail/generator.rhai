// Staged dimensional blank, not a functional guideway. S103 p.103.
fn tnum(tbl, size, column) {
    let cell = table(tbl, size, column);
    if cell == () || cell.to_string() == "NONE" {
        refuse("invalid", "a table value the reader needs is missing: " + tbl + "." + column + " has no value");
    }
    parse_float(cell.to_string())
}

fn resolve(fields) {
    let size = fields.size.to_string();
    let length = parse_int(fields.length.to_string());
    let pitch = tnum("rails", size, "P");
    let end = tnum("rails", size, "E");
    if length < 100 || length > 4000 {
        refuse("invalid", "p.95 table 2-5-3: length must be 100 to 4000 mm");
    }
    if (length - 2*end) % pitch != 0 {
        refuse("unsupported", "p.103: staged rail requires L = 2E + nP; other end cuts are not implemented");
    }
    let params = #{ rail_length: length.to_string(), accuracy_name: fields.accuracy.to_string() };
    let desc = "HIWIN QH rail dimensional blank, S103 p.103. Raceways not modelled; not a functional guideway. No accuracy or preload performance guaranteed. Not made, endorsed or checked by HIWIN.";
    let pn = "HGR" + size + "R" + length.to_string() + fields.accuracy.to_string();
    let props = #{ part_number: pn, description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let length = parameters.rail_length.to_string();
    #{ size: configuration.to_string(), length: length, accuracy: parameters.accuracy_name.to_string() }
}
