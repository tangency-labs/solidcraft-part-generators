#![allow(dead_code)]
extern crate self as solidcraft_engine;
pub mod recovery {
    pub fn data_dir() -> Option<std::path::PathBuf> { None }
}
mod index;
mod library;
mod link;
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let t = std::time::Instant::now();
    let r = library::install(a[1].as_ref(), a[2].as_ref(), "tangency-labs.part-generators", &a[3]);
    println!("install {} -> {r:?} ({:.1} s)", a[3], t.elapsed().as_secs_f64());
}
