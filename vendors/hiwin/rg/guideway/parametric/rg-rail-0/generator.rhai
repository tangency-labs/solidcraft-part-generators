fn num(value) {
 if value == () { refuse("invalid", "a table value the reader needs is missing (p.165)"); }
 if value.to_string() == "" { refuse("invalid", "rail dimension has no value (p.165)"); }
 parse_float(value.to_string())
}
// S17 pp.153,165: dimensions by size; length and hole pattern from the code.
fn resolve(fields) {
 let code = fields.code.to_upper();
 if code.len() < 7 || code.sub_string(0, 3) != "RGR" {
 refuse("invalid", "Rail prefix must be RGR (p.153)");
 }
 let size = code.sub_string(3, 2);
 let pitch = table("rails", size, "P");
 if pitch == () { refuse("invalid", "Rail size must be 15,20,25,30,35,45,55,65 (p.153)"); }
 pitch = num(table("rails", size, "P"));
 let mounting = code.sub_string(5, 1);
 if mounting == "T" { refuse("not_modelled", "Bottom rail mounting T has no printed tapped-hole dimensions (pp.153,166-170)"); }
 if mounting != "R" { refuse("invalid", "Rail mounting must be R or T (p.153)"); }
 let tail = code.sub_string(6);
 let digits = "";
 let dots = 0;
 for ch in tail.chars() {
 let token = ch.to_string();
 if "0123456789".contains(token) { digits += token; }
 else if token == "." && dots == 0 { digits += token; dots += 1; }
 else { break; }
 }
 if digits == "" || digits == "." || digits.ends_with(".") {
 refuse("invalid", "Rail length must be a positive decimal in mm (p.153)");
 }
 let length = parse_float(digits);
 if length < 100.0 || length > 4000.0 { refuse("invalid", "Rail length must be 100 through 4000 mm (pp.153,165)"); }
 let suffix = tail.sub_string(digits.len());
 if suffix.starts_with("E") { suffix = suffix.sub_string(1); }
 if suffix.starts_with("H") || suffix.starts_with("P") { suffix = suffix.sub_string(1); }
 if suffix != "" && suffix != "+RC" { refuse("invalid", "Rail accuracy is H or P; accessory is RC only (p.153)"); }
 let es = num(table("rails", size, "Es"));
 let standard = (length - 2.0 * es) / pitch;
 let count = standard.round().to_int() + 1;
 let ending = es;
 if standard < 1.0 || (standard - standard.round()).abs() > 0.000000001 {
 count = ((length - 0.000000001) / pitch).floor().to_int() + 1;
 ending = (length - (count - 1) * pitch) / 2.0;
 }
 let values = #{ rail_length: length.to_string(), rail_width: table("rails", size, "WR").to_string(),
 rail_height: table("rails", size, "HR").to_string(), rail_pitch: pitch.to_string(),
 rail_end: ending.to_string(), rail_holes: count.to_string(), rail_d: table("rails", size, "d").to_string(),
 rail_cb: table("rails", size, "D").to_string(), rail_cb_depth: table("rails", size, "h").to_string() };
 #{ configuration: "RGR15R160", parameters: values, properties: #{ part_number: code,
 description: "HIWIN RG catalog rail envelope; RC and special rail details not modeled (pp.153,165)" } }
}
fn fields(configuration, parameters) {
 let size = "15";
 for candidate in ["15", "20", "25", "30", "35", "45", "55", "65"] {
 if table("rails", candidate, "WR").to_string() == parameters.rail_width.to_string() { size = candidate; }
 }
 #{ code: "RGR" + size + "R" + parameters.rail_length.to_string() }
}
