use serde_json::Value;
use serde_json_path::JsonPath;
use std::env;
use std::fs;

fn fail(msg: impl std::fmt::Display) -> ! {
    eprintln!("error: {msg}");
    std::process::exit(2);
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 3 {
        fail("usage: rust_serde_json_path QUERY FILE");
    }
    let path = JsonPath::parse(&args[1]).unwrap_or_else(|e| fail(e));
    let text = fs::read_to_string(&args[2]).unwrap_or_else(|e| fail(e));
    let data: Value = serde_json::from_str(&text).unwrap_or_else(|e| fail(e));
    let query = path.query(&data);
    let out: Vec<&Value> = query.all();
    let s = serde_json::to_string(&out).unwrap_or_else(|e| fail(e));
    print!("{s}");
}
