fn num(value) {
 if value == () { refuse("invalid", "a table value the reader needs is missing (pp.166,168)"); }
 if value.to_string() == "" { refuse("invalid", "dimension has no value (pp.166,168)"); }
 parse_float(value.to_string())
}
fn resolve(fields) {
 let code = fields.code.to_upper();
 if code.len() < 7 || !code.starts_with("RG") { refuse("invalid", "series must be RG (p.152)"); }
 let kind = code.sub_string(2,1);
 if !["H","W","L","S","F"].contains(kind) { refuse("invalid", "block type must be H,W,L,S,F (p.152)"); }
 let size = code.sub_string(3,2);
 if table("rails",size,"P") == () { refuse("invalid", "size must be 15,20,25,30,35,45,55,65 (p.152)"); }
 let load = code.sub_string(5,1);
 if load != "C" && load != "H" { refuse("invalid", "load must be C or H (p.152)"); }
 let mount = code.sub_string(6,1);
 let expected = "A";
 if kind == "W" || kind == "F" { expected = "C"; }
 if mount != expected { refuse("invalid", "mounting must be A for square or C for flange (pp.153,166-170)"); }
 let tail = code.sub_string(7);
 let special_block = "NONE";
 if tail.starts_with("E") { special_block = "E"; tail = tail.sub_string(1); }
 let digits = "";
 for ch in tail.chars() {
 if !"0123456789".contains(ch.to_string()) { break; }
 digits += ch.to_string();
 }
 let assembly = digits != "";
 let count = 1;
 let length = 100.0;
 let special_rail = "NONE";
 if assembly {
 count = parse_int(digits);
 if count < 1 { refuse("invalid", "block count must be positive (p.152)"); }
 tail = tail.sub_string(digits.len());
 if tail.starts_with("T") { refuse("not_modelled", "bottom rail mounting lacks tapped dimensions (pp.166-170)"); }
 if !tail.starts_with("R") { refuse("invalid", "rail mounting must be R or T (p.152)"); }
 tail = tail.sub_string(1);
 let number = "";
 let dots = 0;
 for ch in tail.chars() {
 let token = ch.to_string();
 if "0123456789".contains(token) { number += token; }
 else if token == "." && dots == 0 { number += token; dots += 1; }
 else { break; }
 }
 if number == "" || number == "." || number.ends_with(".") { refuse("invalid", "rail length must be decimal mm (p.152)"); }
 length = parse_float(number);
 if length < 100.0 || length > 4000.0 { refuse("invalid", "rail length must be 100 through 4000 mm (pp.153,165)"); }
 tail = tail.sub_string(number.len());
 if tail.starts_with("E") { special_rail = "E"; tail = tail.sub_string(1); }
 }
 let preload = "NONE";
 for candidate in ["Z0","ZA","ZB"] {
 if tail.starts_with(candidate) { preload = candidate; tail = tail.sub_string(2); break; }
 }
 if !assembly && preload == "ZB" { refuse("invalid", "block preload is Z0 or ZA (p.152)"); }
 let accuracy = "NONE";
 for candidate in ["SP","UP","H","P"] {
 if tail.starts_with(candidate) { accuracy = candidate; tail = tail.sub_string(candidate.len()); break; }
 }
 if !assembly && (accuracy == "SP" || accuracy == "UP") { refuse("invalid", "block accuracy is H or P (p.152)"); }
 let matched = "NONE";
 if assembly && tail != "" && "IVXLCDM".contains(tail.sub_string(0,1)) {
 matched = "";
 while tail != "" && "IVXLCDM".contains(tail.sub_string(0,1)) { matched += tail.sub_string(0,1); tail = tail.sub_string(1); }
 let rest = matched;
 for group in [["M"], ["CM","CD","D","C"], ["XC","XL","L","X"], ["IX","IV","V","I"]] {
 let repeats = 0;
 for token in group {
 if rest.starts_with(token) {
 let maximum = 1;
 if token == "M" { maximum = matched.len(); }
 if token == "C" || token == "X" || token == "I" { maximum = 3; }
 while repeats < maximum && rest.starts_with(token) { rest = rest.sub_string(token.len()); repeats += 1; }
 if token.len() == 2 { break; }
 repeats = 0;
 }
 }
 }
 if rest != "" { refuse("invalid", "matched rails require canonical Roman numerals (p.152)"); }
 }
 let dust = "NONE";
 let accessory = "NONE";
 let seen = [];
 if tail.starts_with("+") {
 tail = tail.sub_string(1);
 tail.replace("/", "+");
 for token in tail.split("+") {
 if !["ZZ","DD","KK","E2","RC"].contains(token) { refuse("invalid", "accessory must be ZZ,DD,KK,E2,RC (p.152)"); }
 if seen.contains(token) { refuse("invalid", "accessory cannot repeat (p.152)"); }
 seen.push(token);
 if ["ZZ","DD","KK"].contains(token) {
 if dust != "NONE" { refuse("invalid", "choose one dust seal (p.152)"); }
 dust = token;
 }
 if token == "RC" && !assembly { refuse("invalid", "RC requires a rail (pp.152-153)"); }
 if token == "E2" && (kind == "S" || kind == "F") { refuse("invalid", "E2 does not apply to RGS/RGF (p.152 note 4)"); }
 }
 accessory = tail;
 tail = "";
 }
 if tail != "" { refuse("invalid", "preload, accuracy or suffix violates model number field order (p.152)"); }
 if ["L","S","F"].contains(kind) { refuse("not_modelled", "block type dimensions are not modeled (pp.167,169-170)"); }
 let key = code.sub_string(2,5);
 if dust != "NONE" { key += "+" + dust; }
 let values = #{};
 for name in ["block_width","block_height","block_bottom","block_length","body_length","hole_b","hole_c","hole_axis","thread_d","thread_depth"] {
 let value = table("dimensions",key,name);
 if value == () { refuse("invalid", "load/size has no dimension row (pp.166,168)"); }
 values[name] = value.to_string();
 }
 let pitch = num(table("rails",size,"P"));
 let es = num(table("rails", size, "Es"));
 let standard = (length - 2.0 * es) / pitch;
 let hole_count = standard.round().to_int() + 1;
 let ending = es;
 if standard < 1.0 || (standard - standard.round()).abs() > 0.000000001 {
 hole_count = ((length - 0.000000001) / pitch).floor().to_int() + 1;
 ending = (length - (hole_count - 1) * pitch) / 2.0;
 }
 let rail_values = #{ rail_length: length.to_string(), rail_width: table("rails", size, "WR").to_string(),
 rail_height: table("rails", size, "HR").to_string(), rail_pitch: pitch.to_string(),
 rail_end: ending.to_string(), rail_holes: hole_count.to_string(), rail_d: table("rails", size, "d").to_string(),
 rail_cb: table("rails", size, "D").to_string(), rail_cb_depth: table("rails", size, "h").to_string() };
 for name in rail_values.keys() { values[name] = rail_values[name]; }
 let metadata = #{ part_number: code, preload: preload, accuracy: accuracy,
 dust: dust, accessories: accessory, special_block: special_block, special_rail: special_rail,
 matched_rails: matched, block_count: count.to_string(), block_type: kind, load_class: load };
 if !assembly || count == 2 { refuse("not_modelled", "code belongs to another design (p.152)"); }
 values["block_count"] = count.to_string();
 #{ configuration: "RGH15CA1R340ZAP", parameters: values, properties: metadata }
}
fn fields(configuration, parameters) { #{ code: configuration.to_string() } }
