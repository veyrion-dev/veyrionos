//! VeyrionOS installer core — skeleton (v0.3).
//! The shipping v0.3 installer engine is the audited shell script
//! /usr/lib/veyrionos/veyrion-install-engine; this crate will replace its
//! partitioning logic (GPT layout planning, free-space search, safety
//! checks: refuse live medium, never touch existing partitions in dual
//! mode) with memory-safe Rust. Python GTK UI calls either engine.
use std::process::ExitCode;

#[derive(Debug, PartialEq)]
enum Mode { Erase, Dual }

fn plan(mode: &Mode, free_sectors: u64) -> Result<(u64, u64), &'static str> {
    const ESP_SECTORS: u64 = 1_048_576; // 512 MiB
    match mode {
        Mode::Erase => Ok((ESP_SECTORS, 0)),
        Mode::Dual if free_sectors > 16_777_216 => Ok((ESP_SECTORS, free_sectors - ESP_SECTORS)),
        Mode::Dual => Err("free space too small (need 8 GB+)"),
    }
}

fn main() -> ExitCode {
    println!("veyrion-installer-core 0.3.0 (skeleton)");
    ExitCode::SUCCESS
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn dual_needs_space() {
        assert!(plan(&Mode::Dual, 100).is_err());
        assert!(plan(&Mode::Dual, 33_554_432).is_ok());
    }
}
