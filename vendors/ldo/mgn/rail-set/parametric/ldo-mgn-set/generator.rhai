fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    // Numeric table cells already carry a number; preserve its runtime type.
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn resolve(fields) {
    let series = fields.series.to_string();
    let size = fields.size.to_string();
    let block = fields.block_type.to_string();
    let key = size + block;
    let order = fields.options;
    if type_of(order) == "map" { if order.caps == true { refuse("invalid", "the LDO drawings show no bolt caps"); } }
    if fields.wide == true { refuse("not_modelled", "SLRW" + key + ": LDO's wide SLRW rails are not modeled"); }
    if size != "9" && size != "12" { refuse("not_modelled", series + key + " is not modeled: this generator is built from LDO's MGN9 and MGN12 drawings"); }
    let preload = "";
    if fields.preload != () { preload = fields.preload.to_string(); }
    let known_preload = preload == "" || preload == "Z0" || preload == "Z1";
    if preload != "" && series != "SLR" { known_preload = false; }
    if !known_preload { refuse("invalid", "LDO names preload Z0 or Z1 on SLR rails only; the MGN drawings print one light-clearance preload"); }
    let count = 1;
    if fields.blocks != () { count = fields.blocks; }
    if count != 1 { refuse("invalid", "LDO lists its size 9 and 12 rails with one carriage (1R)"); }
    let length = fields.rail_mm.to_float();
    let maximum = tnum("rails", size, "max_len");
    if length > maximum { refuse("invalid", "this generator builds " + series + size + " rails up to " + maximum.to_int().to_string() + " mm; LDO prints no maximum"); }
    let pitch = tnum("rails", size, "P");
    let end_min = tnum("rails", size, "Es");
    let holes = ((length-2*end_min)/pitch).floor()+1;
    if holes < 1 { refuse("invalid", "the rail must hold at least one mounting hole"); }
    let end_dist = (length-(holes-1)*pitch)/2;
    if tnum("blocks", key, "L") > length { refuse("invalid", "the carriage is longer than the rail"); }
    let prefix = "";
    if series == "MGN" { prefix = "LDO-"; }
    let number = prefix + series + key;
    number += "-1R-" + fields.rail_mm.to_string() + preload;
    let material = "Gr15 bearing steel rail.";
    if series == "SLR" { material = "Stainless steel by LDO's name; the drawing it is built from shows bearing steel."; }
    let params = #{rail_length: length, hole_count: holes, end_distance: end_dist,
                  shape_revision: "2"};      // the newest shape (docs/designs.md "Shape revisions"); a part saved before it keeps the recipe's 1
    let text = "LDO " + series + key;
    text += " rail with one carriage. " + material;
    text += " Dimensions from LDO drawing LDO-MGN" + size;
    text += "H/C rev. A; end distance and block clearance are appearance, approximate. Not made, endorsed or checked by LDO Motors.";
    let props = #{part_number: number, description: text};
    #{configuration: key, parameters: params, properties: props}
}
