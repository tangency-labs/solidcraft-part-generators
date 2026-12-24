fn is_roman_head(tail) {
 let head = tail.sub_string(0,1);
 head != "" && "IVXLCDM".contains(head)
}
fn tnum(tbl, row, column) {
 let cell = table(tbl, row, column);
 num(cell)
}
fn roman_limit(token, count_limit) {
 if token == "M" { return count_limit; }
 let repeatable = ["C", "X", "I"];
 if repeatable.contains(token) { return 3; }
 1
}
fn roman_consume(rest, token, maximum) {
 let remaining = rest;
 let repeats = 0;
 let consumed = token.len();
 while repeats < maximum {
 let present = remaining.starts_with(token);
 if !present { break; }
 remaining = remaining.sub_string(consumed);
 repeats += 1;
 }
 remaining
}
fn roman_group(rest, group, count_limit) {
 let remaining = rest;
 for token in group {
 let maximum = roman_limit(token, count_limit);
 let previous = remaining;
 remaining = roman_consume(remaining, token, maximum);
 let changed = remaining != previous;
 let paired = token.len() == 2;
 if changed && paired { break; }
 }
 remaining
}
fn canonical_matched(matched) {
 let maximum = matched.len();
 let rest = roman_group(matched, ["M"], maximum);
 rest = roman_group(rest, ["CM","CD","D","C"], maximum);
 rest = roman_group(rest, ["XC","XL","L","X"], maximum);
 rest = roman_group(rest, ["IX","IV","V","I"], maximum);
 let rejected = rest != "";
 require_valid(!rejected, "matched rails require canonical Roman numerals (p.152)");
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
 require_valid(!rejected, "a table value the reader needs is missing (pp.166,168)");
 let rejected = value.to_string() == "";
 require_valid(!rejected, "dimension has no value (pp.166,168)");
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
fn resolve(fields) {
 let full_code = fields.series + fields.ordering_code;
 let code = full_code.to_upper();
 // Registered refusals retain the catalog rule even when another design
 // is tried first. The shared table is generated from the independent reader.
 let reason = table("refusals", code, "reason");
 if type_of(reason) != "()" {
 refuse("invalid", reason.to_string());
 }
 let rejected = code.len() < 7 || !code.starts_with("RG");
 require_valid(!rejected, "series must be RG (p.152)");
 let kind = code.sub_string(2,1);
 let rejected = !["H","W"].contains(kind);
 require_valid(!rejected, "block type must be H,W (p.152)");
 let size = code.sub_string(3,2);
 let pitch_cell = table("rails",size,"P");
 let pitch_type = type_of(pitch_cell);
 let rejected = pitch_type == "()";
 require_valid(!rejected, "size must be 15,20,25,30,35,45,55,65 (p.152)");
 let load = code.sub_string(5,1);
 let rejected = load != "C" && load != "H";
 require_valid(!rejected, "load must be C or H (p.152)");
 let mount = code.sub_string(6,1);
 let expected = "A";
 if kind == "W" || kind == "F" { expected = "C"; }
 let rejected = mount != expected;
 require_valid(!rejected, "mounting must be A for square or C for flange (pp.153,166-170)");
 let tail = code.sub_string(7);
 let special_block = "NONE";
 if tail.starts_with("E") { special_block = "E"; tail = tail.sub_string(1); }
 require_modeled(special_block == "NONE", "special block E (p.152-153) has no printed dimensions: the catalog gives its dimensions on request only, so it is not modeled; order the standard block without E");
 let digits = "";
 for ch in tail.chars() {
 let digit = ch.to_string();
 if !"0123456789".contains(digit) { break; }
 digits += ch.to_string();
 }
 let assembly = digits != "";
 let count = 1;
 let length = 100.0;
 let special_rail = "NONE";
 let rail_mount = "R";
 if assembly {
 count = parse_int(digits);
 let rejected = count < 1;
 require_valid(!rejected, "block count must be positive (p.152)");
 let consumed = digits.len();
 tail = tail.sub_string(consumed);
 if tail.starts_with("T") { rail_mount = "T"; }
 let rejected = !tail.starts_with("R") && rail_mount != "T";
 require_valid(!rejected, "rail mounting must be R or T (p.152)");
 tail = tail.sub_string(1);
 let number = "";
 let dots = 0;
 for ch in tail.chars() {
 let token = ch.to_string();
 let decimal_dot = token == "." && dots == 0;
 if "0123456789".contains(token) { number += token; }
 else if decimal_dot { number += token; dots += 1; }
 else { break; }
 }
 let rejected = number == "" || number == "." || number.ends_with(".");
 require_valid(!rejected, "rail length must be decimal mm (p.152)");
 length = parse_float(number);
 let rejected = length < 100.0 || length > 4000.0;
 require_valid(!rejected, "rail length must be 100 through 4000 mm (pp.153,165)");
 let consumed = number.len();
 tail = tail.sub_string(consumed);
 if tail.starts_with("E") { special_rail = "E"; tail = tail.sub_string(1); }
 require_modeled(special_rail == "NONE", "special rail E (p.152-153) has no printed dimensions: the catalog gives its dimensions on request only, so it is not modeled; order the standard rail without E");
 }
 let preload = "NONE";
 for candidate in ["Z0","ZA","ZB"] {
 if tail.starts_with(candidate) { preload = candidate; tail = tail.sub_string(2); break; }
 }
 let rejected = !assembly && preload == "ZB";
 require_valid(!rejected, "block preload is Z0 or ZA (p.152)");
 let accuracy = "NONE";
 for candidate in ["SP","UP","H","P"] {
 if tail.starts_with(candidate) { accuracy = candidate; let consumed = candidate.len(); tail = tail.sub_string(consumed); break; }
 }
 let rejected = !assembly && (accuracy == "SP" || accuracy == "UP");
 require_valid(!rejected, "block accuracy is H or P (p.152)");
 let rejected = accuracy == "NONE" && tail.starts_with("C");
 require_valid(!rejected, "accuracy class C does not exist for RG; use H, P, SP or UP (p.152)");
 let matched = "NONE";
 if assembly && tail != "" && is_roman_head(tail) {
 let kept = code.len() - tail.len();
 let prefix = code.sub_string(0, kept);
 matched = "";
 let roman = is_roman_head(tail);
 while roman {
 let head = tail.sub_string(0,1);
 matched += head;
 tail = tail.sub_string(1);
 roman = is_roman_head(tail);
 }
 canonical_matched(matched);
 let letters = matched.contains("M") || matched.contains("L") || matched.contains("C") || matched.contains("D");
 require_valid(!letters, "the matched-rail numeral uses I, V and X only: L, C, D and M are not offered for RG (p.152)");
 let single = matched == "I";
 require_valid(!single, "a single rail has no numeral: order " + prefix + tail + " (p.152)");
 }
 let dust = "NONE";
 let accessory = "NONE";
 let seen = [];
 if tail.starts_with("+") {
 tail = tail.sub_string(1);
 tail.replace("/", "+");
 for token in tail.split("+") {
 let allowed = ["ZZ","DD","KK","E2","RC"];
 let accepted = allowed.contains(token);
 let rejected = !accepted;
 require_valid(!rejected, "accessory must be ZZ,DD,KK,E2,RC (p.152)");
 let rejected = seen.contains(token);
 require_valid(!rejected, "accessory cannot repeat (p.152)");
 seen.push(token);
 let is_dust = ["ZZ","DD","KK"].contains(token);
 let rejected = is_dust && dust != "NONE";
 require_valid(!rejected, "choose one dust seal (p.152)");
 if is_dust { dust = token; }
 let rejected = token == "RC" && !assembly;
 require_valid(!rejected, "RC requires a rail (pp.152-153)");
 let unsupported_e2 = kind == "S" || kind == "F";
 let rejected = token == "E2" && unsupported_e2;
 require_valid(!rejected, "E2 does not apply to RGS/RGF (p.152 note 4)");
 }
 accessory = tail;
 tail = "";
 }
 let rejected = tail != "";
 require_valid(!rejected, "preload, accuracy or suffix violates model number field order (p.152)");
 let key = code.sub_string(2,5);
 if dust != "NONE" { key += "+" + dust; }
 let values = #{};
 for name in ["block_width","block_height","block_bottom","block_length","body_length","hole_b","hole_c","hole_axis","thread_d","thread_depth","center_depth","center_roof","aux_k1","aux_k2","aux_g","aux_h2","aux_h3","side_t","flange_in","underside_pad","pocket_d","pocket_roof","cap_width","cap_top"] {
 let value = table("dimensions",key,name);
 let value_type = type_of(value);
 let rejected = value_type == "()";
 require_valid(!rejected, "load/size has no dimension row (pp.166,168)");
 values[name] = value.to_string();
 }
 let pitch = tnum("rails",size,"P");
 let es = tnum("rails", size, "Es");
 let ends = 2.0 * es;
 let usable = length - ends;
 let standard = usable / pitch;
 let rounded = standard.round();
 let hole_count = rounded.to_int() + 1;
 let ending = es;
 let difference = standard - rounded;
 let error = difference.abs();
 if standard < 1.0 || error > 0.000000001 {
 let intervals = (length - 0.000000001) / pitch;
 let whole = intervals.floor();
 hole_count = whole.to_int() + 1;
 let spans = hole_count - 1;
 let occupied = spans * pitch;
 let unused = length - occupied;
 ending = unused / 2.0;
 }
 let rail_values = #{};
 rail_values["rail_length"] = length.to_string();
 let cell = table("rails", size, "WR");
 rail_values["rail_width"] = cell.to_string();
 let cell = table("rails", size, "HR");
 rail_values["rail_height"] = cell.to_string();
 rail_values["rail_pitch"] = pitch.to_string();
 rail_values["rail_end"] = ending.to_string();
 rail_values["rail_holes"] = hole_count.to_string();
 let cell = table("rails", size, "d");
 rail_values["rail_d"] = cell.to_string();
 let cell = table("rails", size, "D");
 rail_values["rail_cb"] = cell.to_string();
 let cell = table("rails", size, "h");
 rail_values["rail_cb_depth"] = cell.to_string();
 // S17 p.171: the thread S of depth h from below. The configuration row picks
 // the counterbored holes of R or these tapped holes of T.
 let cell = table("rails", size, "tap");
 rail_values["rail_tap"] = cell.to_string();
 let cell = table("rails", size, "hT");
 rail_values["rail_tap_depth"] = cell.to_string();
 for name in rail_values.keys() { values[name] = rail_values[name]; }
 if assembly {
 let too_many = count > 4;
 require_modeled(!too_many, count.to_string() + " blocks on one rail is not modeled: the designs cover 1 to 4 blocks (p.152)");
 let block_len = tnum("dimensions", key, "block_length");
 let grease = tnum("dimensions", key, "aux_g");
 let needed = count.to_float() * block_len + (count.to_float() - 1.0) * (grease + 5.0) + 2.0 * grease;
 let rejected = needed > length;
 require_valid(!rejected, "the ordered blocks with their grease fittings and the gaps between blocks do not fit on the rail: order fewer blocks or a longer rail (p.152; grease fitting G, p.166, 168)");
 check_end_holes(size, rail_mount, length, ending, needed);
 }
 let metadata = #{ part_number: code, preload: preload, accuracy: accuracy,
 dust: dust, accessories: accessory, special_block: special_block, special_rail: special_rail,
 matched_rails: matched, block_count: count.to_string(), block_type: kind, rail_mounting: rail_mount, load_class: load };
 let rejected = !assembly || count != 4;
 require_modeled(!rejected, "code belongs to another design (p.152)");
 let design_row = "RGH25CA4R1021.5ZBSPIII+KK/E2+RC";
 if rail_mount == "T" { design_row = "RGW45CC4T1500ZBP"; }
 #{ configuration: design_row, parameters: values, properties: metadata }
}
fn fields(configuration, parameters) {
 let code = configuration.to_string();
 // Saved parts find their row by its name, so the row keeps it. Its own rail length is refused now: editing starts from a
 // standard length instead.
 if code == "RGH25CA4R1021.5ZBSPIII+KK/E2+RC" { code = "RGH25CA4R1000ZBSPIII+KK/E2+RC"; }
 #{ series: code.sub_string(0,3), ordering_code: code.sub_string(3) }
}
