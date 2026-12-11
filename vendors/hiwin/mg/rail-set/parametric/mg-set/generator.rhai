fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () { refuse("invalid", "a table value the reader needs is missing: " + tbl + "/" + row + "/" + col + " has no value"); }
    value.to_string().to_float()
}
fn resolve(fields) {
    let size = fields.size.to_string();
    let key = size + fields.block_type;
    let length = fields.length.to_float();
    let count = fields.blocks.to_int();
    if count < 1 || count > 4 { refuse("invalid", "one to four blocks supported"); }
    let maximum = tnum("rails", size, "max_len");
    if length > maximum { refuse("invalid", "p.85 maximum single rail length exceeded"); }
    let pitch = tnum("rails", size, "P");
    let end_min = tnum("rails", size, "Es");
    let holes = floor((length-2*end_min)/pitch)+1;
    if holes < 1 { refuse("invalid", "p.85 rail must accommodate mounting holes"); }
    let end_dist = (length-(holes-1)*pitch)/2;
    let suffix = fields.suffix;
    if suffix == () { suffix = "NONE"; }
    let standard_suffix = suffix == "NONE";
    for preload in ["", "ZF", "Z0", "Z1"] {
        for precision in ["", "C", "H", "P"] {
            for material in ["", "M", "HC", "NC"] {
                for rail_axis in ["", "I"] {
                    if suffix == preload+precision+material+rail_axis { standard_suffix = true; }
                }
            }
        }
    }
    if !standard_suffix { refuse("unsupported", "p.78 special rail, block, accessories or multiple rails are not modelled"); }
    let bl = tnum("blocks", key, "L");
    if count*bl+(count-1)*10 > length { refuse("invalid", "blocks do not fit on rail"); }
    let params = #{rail_length: length, block_count: count, hole_count: holes, end_distance: end_dist};
    let props = #{part_number: "MGN"+key+fields.blocks+"R"+fields.length, description: "HIWIN MGN, G99TE24-2410 pp.78,85,88. Simplified envelope; raceways, seals and nipples not modelled. Not made, endorsed or checked by HIWIN."};
    #{configuration: key.to_string(), parameters: params, properties: props}
}
