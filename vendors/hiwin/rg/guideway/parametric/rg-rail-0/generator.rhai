fn tnum(tbl, row, column) {
 let cell = table(tbl, row, column);
 num(cell)
}
fn require_valid(valid, message) {
 if !valid { refuse("invalid", message); }
}
fn require_modeled(valid, message) {
 if !valid { refuse("not_modelled", message); }
}
fn num(value) {
 let value_type = type_of(value);
 let rejected = value_type == "()";
 require_valid(!rejected, "a table value the reader needs is missing (p.165)");
 let rejected = value.to_string() == "";
 require_valid(!rejected, "rail dimension has no value (p.165)");
 let text = value.to_string();
 parse_float(text)
}
// Whole rail ends. S17 p.165 prints no smallest E (note 3: a different E is agreed with HIWIN), so this is geometry, not a
// catalog limit. One hole less would put E above P/2, which p.165 rules out. src/catalogue.py gives the same words.
fn shown(value) {
 let scaled = value * 1000.0 + 0.5;
 let whole = scaled.floor();
 let rounded = whole / 1000.0;
 let text = rounded.to_string();
 if text.ends_with(".0") {
 let kept = text.len() - 2;
 text = text.sub_string(0, kept);
 }
 text
}
fn working_lengths(size, length, diameter, needed) {
 let pitch = tnum("rails", size, "P");
 let ends = 2.0 * tnum("rails", size, "Es");
 let spans = (length - 0.000000001) / pitch;
 let whole = spans.floor();
 let shorter = whole * pitch;
 let standard = shorter + ends % pitch;
 let reach = shorter + diameter;
 let longer = reach.floor();
 longer += 1.0;
 if standard < length { shorter = standard; }
 if standard > length && standard < longer { longer = standard; }
 let near = "";
 if shorter >= 100.0 && shorter >= needed { near = shown(shorter) + " mm"; }
 if longer <= 4000.0 {
 if near != "" { near += " or "; }
 near += shown(longer) + " mm";
 }
 near
}
fn check_end_holes(size, mounting, length, ending, needed) {
 let diameter = tnum("rails", size, "D");
 let hole = shown(diameter) + " mm counterbore";
 if mounting == "T" {
 diameter = tnum("rails", size, "tap");
 hole = "M" + shown(diameter) + " thread";
 }
 let broken = ending <= diameter / 2.0;
 let message = "p.165: on a " + shown(length);
 message += " mm rail the end holes sit E = " + shown(ending);
 message += " mm from the rail ends, so the " + hole;
 message += " runs into the end face; nearest rail length that works: ";
 message += working_lengths(size, length, diameter, needed);
 message += "; any other E is agreed with HIWIN (note 3)";
 require_modeled(!broken, message);
}
// S17 pp.153,165: dimensions by size; length and hole pattern from the code.
fn resolve(fields) {
 let full_code = fields.series + fields.ordering_code;
 let code = full_code.to_upper();
 // Registered refusals retain the catalog rule even when another design
 // is tried first. The shared table is generated from the independent reader.
 let reason = table("refusals", code, "reason");
 if type_of(reason) != "()" {
 refuse("invalid", reason.to_string());
 }
 if code.len() < 7 || code.sub_string(0, 3) != "RGR" {
 refuse("invalid", "Rail prefix must be RGR (p.153)");
 }
 let size = code.sub_string(3, 2);
 let pitch = table("rails", size, "P");
 let rejected = pitch == ();
 require_valid(!rejected, "Rail size must be 15,20,25,30,35,45,55,65 (p.153)");
 pitch = tnum("rails", size, "P");
 let mounting = code.sub_string(5, 1);
 let rejected = mounting != "R" && mounting != "T";
 require_valid(!rejected, "Rail mounting must be R or T (p.153)");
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
 let rejected = length < 100.0 || length > 4000.0;
 require_valid(!rejected, "Rail length must be 100 through 4000 mm (pp.153,165)");
 let consumed = digits.len();
 let suffix = tail.sub_string(consumed);
 let special_rail = suffix.starts_with("E");
 require_modeled(!special_rail, "special rail E (p.152-153) has no printed dimensions: the catalog gives its dimensions on request only, so it is not modeled; order the standard rail without E");
 if suffix.starts_with("H") || suffix.starts_with("P") { suffix = suffix.sub_string(1); }
 let rejected = suffix != "" && suffix != "+RC";
 require_valid(!rejected, "Rail accuracy is H or P; accessory is RC only (p.153)");
 let es = tnum("rails", size, "Es");
 let ends = 2.0 * es;
 let usable = length - ends;
 let standard = usable / pitch;
 let rounded = standard.round();
 let count = rounded.to_int() + 1;
 let ending = es;
 let difference = standard - rounded;
 let error = difference.abs();
 if standard < 1.0 || error > 0.000000001 {
 let intervals = (length - 0.000000001) / pitch;
 let whole = intervals.floor();
 count = whole.to_int() + 1;
 let spans = count - 1;
 let occupied = spans * pitch;
 let unused = length - occupied;
 ending = unused / 2.0;
 }
 check_end_holes(size, mounting, length, ending, 0.0);
 let values = #{};
 values["rail_length"] = length.to_string();
 let cell = table("rails", size, "WR");
 values["rail_width"] = cell.to_string();
 let cell = table("rails", size, "HR");
 values["rail_height"] = cell.to_string();
 values["rail_pitch"] = pitch.to_string();
 values["rail_end"] = ending.to_string();
 values["rail_holes"] = count.to_string();
 let cell = table("rails", size, "d");
 values["rail_d"] = cell.to_string();
 let cell = table("rails", size, "D");
 values["rail_cb"] = cell.to_string();
 let cell = table("rails", size, "h");
 values["rail_cb_depth"] = cell.to_string();
 // S17 p.171: the thread S of depth h from below. The configuration row picks
 // the counterbored holes of R or these tapped holes of T.
 let cell = table("rails", size, "tap");
 values["rail_tap"] = cell.to_string();
 let cell = table("rails", size, "hT");
 values["rail_tap_depth"] = cell.to_string();
 let design_row = "RGR15R160";
 if mounting == "T" { design_row = "RGR25T640"; }
 #{ configuration: design_row, parameters: values, properties: #{ part_number: code,
 description: "HIWIN RG catalog rail envelope; RC and special rail details not modeled (pp.153,165)" } }
}
fn fields(configuration, parameters) {
 let size = "15";
 for candidate in ["15", "20", "25", "30", "35", "45", "55", "65"] {
 let cell = table("rails", candidate, "WR");
 let width = cell.to_string();
 let selected = parameters.rail_width.to_string();
 if width == selected { size = candidate; }
 }
 let prefix = "RGR" + size;
 let row = configuration.to_string();
 let mounting = row.sub_string(5, 1);
 let length_text = parameters.rail_length.to_string();
 let rail_code = prefix + mounting;
 rail_code += length_text;
 #{ series: "RGR", ordering_code: rail_code.sub_string(3) }
}
