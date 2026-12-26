//! VeyrionOS A/B delta update engine — skeleton (v0.3).
//! Design (APPS-SECURITY-UPDATES.md): signed manifest of content-defined
//! chunks; download only changed chunks; reconstruct; verify whole-image
//! hash + signature; reboot into inactive slot; auto-rollback on failure.
//! TODO(v0.3.x): manifest parsing, SHA-256 chunk store, signature verify
//! (ed25519), slot management. No external crates yet so it builds offline
//! once a Rust toolchain is available.
use std::process::ExitCode;

#[derive(Debug)]
struct Chunk { hash: String, offset: u64, len: u64 }

fn plan_delta<'a>(current: &[Chunk], target: &'a [Chunk]) -> Vec<&'a Chunk> {
    target.iter().filter(|c| !current.iter().any(|o| o.hash == c.hash)).collect()
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().collect();
    match args.get(1).map(String::as_str) {
        Some("check") => { println!("veyrion-update: no update channel configured yet"); ExitCode::SUCCESS }
        Some("version") | Some("--version") => { println!("veyrion-update 0.3.0 (skeleton)"); ExitCode::SUCCESS }
        _ => { eprintln!("usage: veyrion-update <check|version>"); ExitCode::from(2) }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn delta_only_changed() {
        let cur = vec![Chunk{hash:"a".into(),offset:0,len:10}];
        let tgt = vec![Chunk{hash:"a".into(),offset:0,len:10},
                       Chunk{hash:"b".into(),offset:10,len:5}];
        assert_eq!(plan_delta(&cur,&tgt).len(), 1);
    }
}
