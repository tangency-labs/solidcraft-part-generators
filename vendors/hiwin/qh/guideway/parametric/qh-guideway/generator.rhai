// HIWIN QH model number reader. Grammar: HIWIN p.94. Dimensions: pp.99-106.
fn missing(tbl, key, column) {
    let path = tbl + "/" + key + "/" + column;
    invalid("a table value the reader needs is missing: " + path + " has no value");
}

fn tnum(tbl, key, column) {
    let cell = table(tbl, key, column);
    if cell == () { missing(tbl, key, column); };
    let text = cell.to_string();
    if text == "NONE" { missing(tbl, key, column); };
    parse_float(text)
}

fn drawn(key) {
    tnum("drawn", key, "value")
}

fn invalid(rule) {
    refuse("invalid", rule);
}

fn not_modeled(rule) {
    refuse("not_modelled", rule);
}

fn resolve(fields) {
    let code = (fields.series + fields.ordering_code).to_upper();
    code.trim();
    if code.starts_with("QHR") {
        invalid("p.94: the QH rail is ordered as HGR: insert HGR" + code.sub_string(3) + " with hiwin.hg.guideway (the same catalog rail)");
    };
    let groups = code.split("+");
    let options = read_options(groups);
    let order = read_base(groups[0]);
    order.options = options.text;
    order.tokens = options.tokens;
    check_order(order);
    build(code, order)
}

// Since 0.1.7 new HGR rails are inserted with hiwin.hg.guideway (same catalog rail): the template reads only QH.
// An HGR rail a design already holds keeps building exactly as in 0.1.6: its link rebuilds from the stored
// row and parameters, and the series parameter and read_base still read HGR the 0.1.6 way.
// Since 0.1.8 new QHR rails are refused: p.94 prints the QH rail as HGR. A QHR rail a design already holds
// rebuilds unchanged, and its code is read as the HGR code of the same rail when the part is edited.
fn fields(configuration, parameters) {
    let code = parameters.ordering_code.to_upper();
    if code.starts_with("HGR") || code.starts_with("QHR") {
        #{ series: "HGR", ordering_code: code.sub_string(3) }
    } else {
        #{ series: "QH", ordering_code: code.sub_string(2) }
    }
}

// Accessory groups: +ZZ, +KK/E2, +KK/E2+RC.
fn read_options(groups) {
    if groups.len() > 3 { invalid("p.94: empty or excess accessory group"); };
    for group in groups {
        if group == "" { invalid("p.94: empty or excess accessory group"); }
    };
    let text = "";
    let tokens = [];
    if groups.len() > 1 {
        text = groups[1];
        tokens = text.split("/");
        check_tokens(tokens);
    };
    if groups.len() == 3 {
        if groups[2] != "RC" || text == "RC" { invalid("p.94: final accessory group must be +RC once"); };
        tokens.push("RC");
    };
    #{ text: text, tokens: tokens }
}

fn check_tokens(tokens) {
    let seen = [];
    let dust = 0;
    for token in tokens {
        let known = ["ZZ", "KK", "DD", "E2", "RC"].contains(token);
        if !known || seen.contains(token) { invalid("p.94: unknown or repeated dust/lubrication/cap option"); };
        if ["ZZ", "KK", "DD"].contains(token) { dust += 1; };
        seen.push(token);
    };
    if dust > 1 { invalid("p.94: choose one dust-protection option"); };
    if tokens.contains("RC") && tokens.len() > 1 { invalid("p.94: RC requires a separate +RC group"); }
}

fn digits_at(text, pos) {
    let out = "";
    while pos < text.len() {
        let ch = text.sub_string(pos, 1);
        if !"0123456789".contains(ch) { break; };
        out += ch;
        pos += 1;
    }
    out
}

fn one_of(text, values) {
    for value in values {
        if text.starts_with(value) { return value; }
    };
    ""
}

fn empty_order() {
    #{ kind: "", size: "", block: "", length: 0, count: 0, preload: "", accuracy: "", material: "",
       special: false, mounting: "", axes: "", options: "", tokens: [] }
}

fn is_size(size) {
    ["15", "20", "25", "30", "35", "45"].contains(size)
}

fn read_base(base) {
    if base.starts_with("HGR") || base.starts_with("QHR") { return read_rail(base); };
    read_block(base)
}

fn read_rail(base) {
    let order = empty_order();
    order.kind = "rail";
    let grammar = "p.94: expected QHH/QHW block or QHR rail with a listed size";
    order.size = base.sub_string(3, 2);
    if !is_size(order.size) { invalid(grammar); };
    order.mounting = base.sub_string(5, 1);
    if order.mounting != "R" && order.mounting != "T" { invalid(grammar); };
    let length = digits_at(base, 6);
    if length == "" || length.starts_with("0") || length.len() > 6 { invalid(grammar); };
    order.length = parse_int(length);
    let tail = base.sub_string(6 + length.len());
    if tail.starts_with("E") { order.special = true; tail = tail.sub_string(1); };
    order.accuracy = one_of(tail, ["C", "H", "P"]);
    if order.accuracy == "" { invalid(grammar); };
    tail = tail.sub_string(1);
    if tail == "M" { order.material = "M"; tail = ""; };
    if tail != "" { invalid(grammar); };
    order
}

fn read_block(base) {
    let order = empty_order();
    let grammar = "p.94: expected a QHH or QHW block with a listed size";
    order.block = base.sub_string(0, 7);
    let series = base.sub_string(0, 3);
    order.size = base.sub_string(3, 2);
    let load = base.sub_string(5, 1);
    let mount = base.sub_string(6, 1);
    if series != "QHH" && series != "QHW" { invalid(grammar); };
    if !is_size(order.size) { invalid(grammar); };
    if load != "C" && load != "H" { invalid(grammar); };
    if !["A", "B", "C"].contains(mount) { invalid(grammar); };
    if table("blocks", order.block, "H") == () { invalid("pp.103-106: this block/load/mounting combination is not listed"); };
    let tail = base.sub_string(7);
    if tail.starts_with("E") { order.special = true; tail = tail.sub_string(1); };
    let count = digits_at(tail, 0);
    if count == "" { return read_interchangeable(order, tail); };
    read_assembly(order, tail, count)
}

fn read_interchangeable(order, tail) {
    let rule = "p.94: interchangeable block requires Z0/ZA and C/H/P; assembly requires count, mounting, length, preload and accuracy";
    order.kind = "block";
    order.preload = one_of(tail, ["Z0", "ZA"]);
    if order.preload == "" { invalid(rule); };
    tail = tail.sub_string(2);
    order.accuracy = one_of(tail, ["C", "H", "P"]);
    if order.accuracy == "" { invalid(rule); };
    tail = tail.sub_string(1);
    if tail == "M" { order.material = "M"; tail = ""; };
    if tail != "" { invalid(rule); };
    order
}

fn read_assembly(order, tail, count) {
    let rule = "p.94: interchangeable block requires Z0/ZA and C/H/P; assembly requires count, mounting, length, preload and accuracy";
    order.kind = "assembly";
    if count.starts_with("0") || count.len() > 6 { invalid(rule); };
    order.count = parse_int(count);
    tail = tail.sub_string(count.len());
    order.mounting = tail.sub_string(0, 1);
    if order.mounting != "R" && order.mounting != "T" { invalid(rule); };
    let length = digits_at(tail, 1);
    if length == "" || length.starts_with("0") || length.len() > 6 { invalid(rule); };
    order.length = parse_int(length);
    tail = tail.sub_string(1 + length.len());
    if tail.starts_with("E") { order.special = true; tail = tail.sub_string(1); };
    order.preload = one_of(tail, ["Z0", "ZA", "ZB"]);
    if order.preload == "" { invalid(rule); };
    tail = tail.sub_string(2);
    order.accuracy = one_of(tail, ["SP", "UP", "C", "H", "P"]);
    if order.accuracy == "" { invalid(rule); };
    tail = tail.sub_string(order.accuracy.len());
    if tail.starts_with("M") { order.material = "M"; tail = tail.sub_string(1); };
    if tail == "I" { invalid("p.94 note 1: a single rail has no symbol, so the numeral I is not a code"); };
    let letters = tail;
    for letter in ["I", "V", "X"] { letters.replace(letter, ""); }
    if letters == "" { order.axes = tail; tail = ""; };
    if tail != "" { invalid(rule); };
    order
}

// Same order of rules as the checker's reader: catalog rules first, then design limits.
fn check_order(order) {
    if order.kind == "rail" {
        if order.tokens.len() > 0 && order.options != "RC" { invalid("p.94: interchangeable rail option is RC only"); };
        if order.tokens.len() > 1 { invalid("p.94: interchangeable rail option is RC only"); }
    };
    if order.kind == "block" && order.tokens.contains("RC") { invalid("p.94: RC is a rail option, not an interchangeable block option"); };
    if order.kind == "assembly" && order.size == "15" && order.preload == "ZB" { invalid("p.101 tables 2-5-19/20: QH15 has no ZB entry"); };
    if order.kind != "block" {
        if order.length < 100 || order.length > 4000 { invalid("p.95 table 2-5-3: rail length must be 100-4000 mm"); }
    };
    let stainless = ["15", "20", "25"].contains(order.size);
    if order.material == "M" && !stainless { invalid("p.94 note 4: stainless steel is available only for QH15/20/25"); };
    if order.special { not_modeled("p.94: special block or rail E has no printed dimensions; not modeled"); };
    if order.mounting == "T" { not_modeled("p.94: rail mounting T: chapter 2-5 prints no bottom-mounted hole dimensions; not modeled"); };
    if order.axes != "" { not_modeled("p.94 note 1: matched multi-rail axis sets are not modeled"); };
    if order.tokens.contains("E2") { not_modeled("p.94: E2 self-lubrication unit: chapter 2-5 prints no dimensions; not modeled"); };
    if order.tokens.contains("RC") { not_modeled("p.94: RC reinforced cap is not modeled"); }
}

// p.100 table 2-5-17.
fn overall_length(order) {
    let column = "SS";
    for token in order.tokens {
        if ["ZZ", "KK", "DD"].contains(token) { column = token; }
    };
    let key = order.size + order.block.sub_string(5, 1);
    tnum("lengths", key, column)
}

fn rail_params(params, order) {
    let size = order.size;
    let width = tnum("rails", size, "WR");
    let pitch = tnum("rails", size, "P");
    let end = tnum("rails", size, "E");
    params.rail_w = width.to_string();
    params.rail_h = tnum("rails", size, "HR").to_string();
    params.bore_d = tnum("rails", size, "d").to_string();
    params.cb_d = tnum("rails", size, "D").to_string();
    params.cb_h = tnum("rails", size, "h").to_string();
    params.pitch = pitch.to_string();
    params.end_dist = end.to_string();
    if order.kind == "block" { return params; };
    let span = order.length.to_float() - 2.0 * end;
    let odd = span % pitch;
    if span < 0.0 || odd > 0.000001 { not_modeled("p.103: rail length must be 2E + nP; other end cuts are not modeled"); };
    let holes = (span / pitch).to_int() + 1;
    params.rail_length = order.length.to_string();
    params.hole_count = holes.to_string();
    params
}

// Printed block dimensions.
fn block_params(params, key) {
    let width = tnum("blocks", key, "W");
    let height = tnum("blocks", key, "H");
    params.block_w = width.to_string();
    params.block_h = height.to_string();
    params.h1 = tnum("blocks", key, "H1").to_string();
    params.l1 = tnum("blocks", key, "L1").to_string();
    params.t_step = tnum("blocks", key, "T").to_string();
    params.hole_b = tnum("blocks", key, "B").to_string();
    params.hole_c = tnum("blocks", key, "C").to_string();
    params.k1 = tnum("blocks", key, "K1").to_string();
    params.k2 = tnum("blocks", key, "K2").to_string();
    params.g_len = tnum("blocks", key, "G").to_string();
    let drop = tnum("blocks", key, "H2");
    params.nipple_z = (height - drop).to_string();
    let side = tnum("blocks", key, "H3");
    params.side_z = (height - side).to_string();
    let size = key.sub_string(3, 2);
    params.seal_t = tnum("seals", size, "end_seal_t").to_string();
    params.port_d = tnum("lubrication", size, "o_ring_d").to_string();
    params.port_depth = drawn("port_depth").to_string();
    params.side_d = drawn("side_port_d").to_string();
    let ratio = drawn("nipple_ratio");
    params.nipple_d = (ratio * tnum("rails", size, "WR")).to_string();
    params
}

// Square blocks: tapped holes of depth l. The flange values only keep the suppressed relief sketch valid.
fn square_params(params, key) {
    let width = tnum("blocks", key, "W");
    let height = tnum("blocks", key, "H");
    let step = tnum("blocks", key, "T");
    let inset = drawn("notch_h") * width;
    let drop = drawn("cap_drop_h") * height;
    let cap = width / 2.0 - drawn("cap_inset_h") * width;
    params.notch_in = inset.to_string();
    params.cap_half = cap.to_string();
    params.cap_top = (height - drop).to_string();
    params.relief_extension = "1";
    params.flange_t = (step + 1.0).to_string();
    params.body_top = (width / 2.0 - inset - 0.5).to_string();
    params.body_bot = (width / 2.0 - inset - 1.0).to_string();
    params.hole_d = tnum("blocks", key, "nominal_hole").to_string();
    params.hole_depth = tnum("square", key, "thread_depth").to_string();
    params.pocket_d = (tnum("blocks", key, "nominal_hole") + 1.0).to_string();
    params.pocket_h = step.to_string();
    params.hole_ext = "0";
    params
}

// Flange blocks: T1 flange; B and C types carry T2 at the hole with an underside relief.
fn flange_params(params, key) {
    let width = tnum("blocks", key, "W");
    let height = tnum("blocks", key, "H");
    let hole = tnum("blocks", key, "nominal_hole");
    let flange = tnum("flange", key, "T1");
    let pitch = tnum("blocks", key, "B");
    let edge = tnum("blocks", key, "B1");
    let inset = drawn("notch_w") * width;
    let drop = drawn("cap_drop_w") * height;
    let cap = drawn("cap_ratio_w") * width / 2.0;
    let top = drawn("body_top_w") * width / 2.0;
    let limit = pitch / 2.0 - hole / 2.0 - 0.5;
    if top > limit { top = limit; };
    let bottom = drawn("body_bot_w") * width / 2.0;
    if bottom > top - 0.1 { bottom = top - 0.1; };
    let relief = drawn("pocket_ratio") * hole;
    let room = 2.0 * (edge - inset - 0.5);
    if relief > room { relief = room; };
    let depth = flange;
    let face = key.sub_string(6, 1);
    if face != "A" { depth = tnum("relief", key, "T2"); };
    params.notch_in = inset.to_string();
    params.cap_half = cap.to_string();
    params.cap_top = (height - drop).to_string();
    params.relief_extension = "1";
    params.flange_t = flange.to_string();
    params.body_top = top.to_string();
    params.body_bot = bottom.to_string();
    params.hole_d = hole.to_string();
    params.hole_depth = depth.to_string();
    params.pocket_d = relief.to_string();
    params.pocket_h = depth.to_string();
    params.hole_ext = "1";
    params
}

fn family_of(key) {
    if key.starts_with("QHH") { return "h"; };
    if key.sub_string(6, 1) == "A" { return "wa"; };
    "wp"
}

fn place_blocks(params, order, overall) {
    if order.count > 4 { not_modeled("p.94: the design models at most 4 blocks per rail"); };
    let nipple = tnum("blocks", order.block, "G");
    let gap = nipple + drawn("block_gap");
    let count = order.count;
    let used = count * overall + (count - 1) * gap + 2.0 * nipple;
    if used > order.length { invalid("p.94: the ordered blocks with their grease nipples do not fit on the rail"); };
    let step = overall + gap;
    let middle = order.length.to_float() / 2.0;
    let half = (count - 1).to_float() / 2.0;
    for i in 0..count {
        let shift = i.to_float() - half;
        let name = "xc" + (i + 1).to_string();
        params[name] = (middle + shift * step).to_string();
    };
    params
}

fn set_name(family, count) {
    let number = count.to_string();
    "set-" + family + number
}

fn build(code, order) {
    let key = order.block;
    if order.kind == "rail" { key = "QHH" + order.size + "CA"; };
    let family = family_of(key);
    let params = #{ ordering_code: code };
    params = rail_params(params, order);
    params = block_params(params, key);
    if family == "h" { params = square_params(params, key); };
    if family != "h" { params = flange_params(params, key); };
    let config = "rail";
    if order.kind == "rail" {
        params.l_over = tnum("blocks", key, "L").to_string();
    } else {
        let overall = overall_length(order);
        params.l_over = overall.to_string();
        // the newest shape (docs/designs.md "Shape revisions"); a block saved before it keeps the recipe's 1
        params.shape_revision = "2";
        if order.kind == "block" {
            config = "block-" + family;
            params.xc1 = "0";
        } else {
            config = set_name(family, order.count);
            params = place_blocks(params, order, overall);
        }
    }
    let text = "HIWIN QH guideway, G99TE24-2410 pp.99-106. Raceways, end caps, seals, nipples and ports are approximate. Accuracy and preload not guaranteed. Not made, endorsed or checked by HIWIN.";
    let props = #{ part_number: code, description: text };
    #{ configuration: config, parameters: params, properties: props }
}
