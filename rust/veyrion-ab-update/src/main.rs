//! VeyrionOS signed A/B delta update engine (v0.5).
//!
//! Model (APPS-SECURITY-UPDATES.md): a release image is split into fixed
//! 64 KiB chunks. A JSON manifest lists every chunk's SHA-256 plus the
//! whole-image SHA-256, and is signed with ed25519. A client downloads
//! only chunks whose hash is not already present in the current slot,
//! reconstructs the target image into the inactive slot, verifies the
//! whole-image hash, then marks the new slot pending. If the pending
//! slot fails to boot `max_attempts` times it is abandoned and the
//! previous slot becomes active again (automatic rollback).
//!
//! No external crates: SHA-256 and JSON are implemented in-tree;
//! ed25519 sign/verify is delegated to the `openssl` CLI (present in
//! the VeyrionOS rootfs). The production signing key belongs to Ahmed
//! and must never ship in an ISO; only the public key ships. `keygen`
//! here exists solely to mint throwaway test keys.
//!
//! Commands:
//!   make-manifest <image> <manifest.json> [--version V] [--chunk-size N]
//!   export-chunks <image> <mirror-dir> [--chunk-size N]
//!   keygen <private.pem> <public.pem>          (TEST KEYS ONLY)
//!   sign <manifest.json> <private.pem> <sig>
//!   verify <manifest.json> <public.pem> <sig> [--image <image>]
//!   plan <current-manifest.json> <target-manifest.json>
//!   apply --current-image <img> --target-manifest <m.json>
//!         --mirror <dir> --out <img> [--public-key <pub.pem> --sig <sig>]
//!   init <state.json> [--slot A|B] [--version V] [--max-attempts N]
//!   set-pending <state.json> <A|B> [--version V]
//!   boot-ok <state.json>
//!   boot-fail <state.json>
//!   status <state.json>
//!   version | help

mod json;
mod sha256;

use json::Value;
use sha256::{is_sha256_hex, sha256_hex, to_hex, Sha256};
use std::collections::{HashMap, HashSet};
use std::fs::File;
use std::io::{self, Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::process::{Command, ExitCode};

const DEFAULT_CHUNK_SIZE: u64 = 64 * 1024;
const MANIFEST_FORMAT: &str = "veyrion-ab-manifest/1";
const STATE_FORMAT: &str = "veyrion-ab-state/1";

type Res<T> = Result<T, String>;

fn io_err(ctx: &str, e: io::Error) -> String {
    format!("{}: {}", ctx, e)
}

// ---------------------------------------------------------------- manifest

#[derive(Debug, Clone, PartialEq)]
struct Chunk {
    offset: u64,
    len: u64,
    sha256: String,
}

#[derive(Debug, Clone, PartialEq)]
struct Manifest {
    version: String,
    image_size: u64,
    image_sha256: String,
    chunk_size: u64,
    chunks: Vec<Chunk>,
}

impl Manifest {
    fn to_value(&self) -> Value {
        Value::Obj(vec![
            ("format".into(), json::string(MANIFEST_FORMAT)),
            ("version".into(), json::string(&self.version)),
            ("image_size".into(), json::num(self.image_size)),
            ("image_sha256".into(), json::string(&self.image_sha256)),
            ("chunk_size".into(), json::num(self.chunk_size)),
            (
                "chunks".into(),
                Value::Arr(
                    self.chunks
                        .iter()
                        .map(|c| {
                            Value::Obj(vec![
                                ("offset".into(), json::num(c.offset)),
                                ("len".into(), json::num(c.len)),
                                ("sha256".into(), json::string(&c.sha256)),
                            ])
                        })
                        .collect(),
                ),
            ),
        ])
    }

    fn from_value(v: &Value) -> Res<Manifest> {
        let get = |k: &str| v.get(k).ok_or_else(|| format!("manifest missing '{}'", k));
        if get("format")?.as_str() != Some(MANIFEST_FORMAT) {
            return Err("manifest format is not veyrion-ab-manifest/1".into());
        }
        let version = get("version")?.as_str().ok_or("manifest version not a string")?.to_string();
        let image_size = get("image_size")?.as_u64().ok_or("manifest image_size not a u64")?;
        let image_sha256 = get("image_sha256")?.as_str().ok_or("manifest image_sha256 not a string")?.to_string();
        let chunk_size = get("chunk_size")?.as_u64().ok_or("manifest chunk_size not a u64")?;
        let raw_chunks = get("chunks")?.as_arr().ok_or("manifest chunks not an array")?;
        let mut chunks = Vec::with_capacity(raw_chunks.len());
        for c in raw_chunks {
            chunks.push(Chunk {
                offset: c.get("offset").and_then(Value::as_u64).ok_or("chunk offset missing")?,
                len: c.get("len").and_then(Value::as_u64).ok_or("chunk len missing")?,
                sha256: c
                    .get("sha256")
                    .and_then(Value::as_str)
                    .ok_or("chunk sha256 missing")?
                    .to_string(),
            });
        }
        let m = Manifest { version, image_size, image_sha256, chunk_size, chunks };
        m.validate()?;
        Ok(m)
    }

    fn validate(&self) -> Res<()> {
        if self.chunk_size == 0 {
            return Err("manifest chunk_size is 0".into());
        }
        if !is_sha256_hex(&self.image_sha256) {
            return Err("manifest image_sha256 is not a SHA-256 hex digest".into());
        }
        let mut expected_offset: u64 = 0;
        for (i, c) in self.chunks.iter().enumerate() {
            if c.offset != expected_offset {
                return Err(format!("chunk {} offset {} != expected {}", i, c.offset, expected_offset));
            }
            if c.len == 0 || c.len > self.chunk_size {
                return Err(format!("chunk {} len {} out of range", i, c.len));
            }
            if i + 1 < self.chunks.len() && c.len != self.chunk_size {
                return Err(format!("non-final chunk {} is short ({} != {})", i, c.len, self.chunk_size));
            }
            if !is_sha256_hex(&c.sha256) {
                return Err(format!("chunk {} sha256 is not a SHA-256 hex digest", i));
            }
            expected_offset = expected_offset.checked_add(c.len).ok_or("manifest size overflow")?;
        }
        if expected_offset != self.image_size {
            return Err(format!(
                "manifest chunks cover {} bytes but image_size is {}",
                expected_offset, self.image_size
            ));
        }
        Ok(())
    }
}

fn load_manifest(path: &Path) -> Res<Manifest> {
    let text = std::fs::read_to_string(path).map_err(|e| io_err(&format!("read {}", path.display()), e))?;
    let value = json::parse(&text).map_err(|e| format!("parse {}: {}", path.display(), e))?;
    Manifest::from_value(&value)
}

/// Stream an image in fixed-size chunks, calling `f(offset, bytes)` per chunk.
/// Returns (image_size, whole-image sha256 hex).
fn scan_image<F: FnMut(u64, &[u8]) -> Res<()>>(path: &Path, chunk_size: u64, mut f: F) -> Res<(u64, String)> {
    let mut file = File::open(path).map_err(|e| io_err(&format!("open {}", path.display()), e))?;
    let mut whole = Sha256::new();
    let mut offset: u64 = 0;
    let mut buf = vec![0u8; chunk_size as usize];
    loop {
        let mut filled = 0usize;
        while filled < buf.len() {
            let n = file
                .read(&mut buf[filled..])
                .map_err(|e| io_err(&format!("read {}", path.display()), e))?;
            if n == 0 {
                break;
            }
            filled += n;
        }
        if filled == 0 {
            break;
        }
        whole.update(&buf[..filled]);
        f(offset, &buf[..filled])?;
        offset += filled as u64;
        if filled < buf.len() {
            break;
        }
    }
    Ok((offset, to_hex(&whole.finalize())))
}

fn build_manifest(image: &Path, version: &str, chunk_size: u64) -> Res<Manifest> {
    let mut chunks = Vec::new();
    let (image_size, image_sha256) = scan_image(image, chunk_size, |offset, bytes| {
        chunks.push(Chunk { offset, len: bytes.len() as u64, sha256: sha256_hex(bytes) });
        Ok(())
    })?;
    Ok(Manifest { version: version.to_string(), image_size, image_sha256, chunk_size, chunks })
}

/// Unique target chunks not present (by hash) in the current manifest,
/// in first-appearance order. This is exactly the download set.
fn plan_delta(current: &Manifest, target: &Manifest) -> Vec<Chunk> {
    let have: HashSet<&str> = current.chunks.iter().map(|c| c.sha256.as_str()).collect();
    let mut seen: HashSet<&str> = HashSet::new();
    let mut out = Vec::new();
    for c in &target.chunks {
        if !have.contains(c.sha256.as_str()) && seen.insert(c.sha256.as_str()) {
            out.push(c.clone());
        }
    }
    out
}

// ------------------------------------------------------------------- state

#[derive(Debug, Clone, PartialEq)]
struct State {
    active: String,
    pending: Option<String>,
    previous: Option<String>,
    attempts_left: u64,
    max_attempts: u64,
    version_active: Option<String>,
    version_pending: Option<String>,
}

impl State {
    fn to_value(&self) -> Value {
        Value::Obj(vec![
            ("format".into(), json::string(STATE_FORMAT)),
            ("active".into(), json::string(&self.active)),
            ("pending".into(), json::opt_string(&self.pending)),
            ("previous".into(), json::opt_string(&self.previous)),
            ("attempts_left".into(), json::num(self.attempts_left)),
            ("max_attempts".into(), json::num(self.max_attempts)),
            ("version_active".into(), json::opt_string(&self.version_active)),
            ("version_pending".into(), json::opt_string(&self.version_pending)),
        ])
    }
    fn from_value(v: &Value) -> Res<State> {
        if v.get("format").and_then(Value::as_str) != Some(STATE_FORMAT) {
            return Err("state format is not veyrion-ab-state/1".into());
        }
        let opt_str = |k: &str| -> Option<String> {
            v.get(k).and_then(Value::as_str).map(|s| s.to_string())
        };
        let active = opt_str("active").ok_or("state missing active slot")?;
        check_slot(&active)?;
        if let Some(p) = &opt_str("pending") {
            check_slot(p)?;
        }
        Ok(State {
            active,
            pending: opt_str("pending"),
            previous: opt_str("previous"),
            attempts_left: v.get("attempts_left").and_then(Value::as_u64).unwrap_or(0),
            max_attempts: v.get("max_attempts").and_then(Value::as_u64).unwrap_or(3),
            version_active: opt_str("version_active"),
            version_pending: opt_str("version_pending"),
        })
    }
    fn save(&self, path: &Path) -> Res<()> {
        write_atomic(path, format!("{}\n", self.to_value().to_json()).as_bytes())
    }
    fn load(path: &Path) -> Res<State> {
        let text = std::fs::read_to_string(path).map_err(|e| io_err(&format!("read {}", path.display()), e))?;
        let value = json::parse(&text).map_err(|e| format!("parse {}: {}", path.display(), e))?;
        State::from_value(&value)
    }
}

fn check_slot(s: &str) -> Res<()> {
    if s == "A" || s == "B" {
        Ok(())
    } else {
        Err(format!("slot must be A or B, got '{}'", s))
    }
}

/// Outcome of a failed boot of the pending slot.
#[derive(Debug, PartialEq)]
enum BootFail {
    /// Attempts remain; the pending slot will be tried again.
    Retry { attempts_left: u64 },
    /// Attempts exhausted; rolled back to the previous slot.
    RolledBack { active: String },
}

fn apply_boot_fail(state: &mut State) -> Res<BootFail> {
    if state.pending.is_none() {
        return Err("boot-fail with no pending slot".into());
    }
    state.attempts_left = state.attempts_left.saturating_sub(1);
    if state.attempts_left > 0 {
        return Ok(BootFail::Retry { attempts_left: state.attempts_left });
    }
    // Exhausted: abandon the pending slot, restore the previous one.
    if let Some(prev) = state.previous.take() {
        state.active = prev;
    }
    state.pending = None;
    state.version_pending = None;
    state.attempts_left = state.max_attempts;
    Ok(BootFail::RolledBack { active: state.active.clone() })
}

fn apply_boot_ok(state: &mut State) -> bool {
    match state.pending.take() {
        Some(slot) => {
            state.previous = Some(std::mem::replace(&mut state.active, slot));
            if state.version_pending.is_some() {
                state.version_active = state.version_pending.take();
            }
            state.attempts_left = state.max_attempts;
            true
        }
        None => false,
    }
}

// ------------------------------------------------------------------ helpers

fn write_atomic(path: &Path, bytes: &[u8]) -> Res<()> {
    let tmp = tmp_path(path);
    {
        let mut f = File::create(&tmp).map_err(|e| io_err(&format!("create {}", tmp.display()), e))?;
        f.write_all(bytes).map_err(|e| io_err("write temp file", e))?;
        f.sync_all().map_err(|e| io_err("fsync temp file", e))?;
    }
    std::fs::rename(&tmp, path).map_err(|e| io_err(&format!("rename to {}", path.display()), e))
}

fn tmp_path(path: &Path) -> PathBuf {
    let mut s = path.as_os_str().to_os_string();
    s.push(".tmp");
    PathBuf::from(s)
}

fn openssl_bin() -> String {
    std::env::var("VEYRION_OPENSSL").unwrap_or_else(|_| "openssl".to_string())
}

fn run_openssl(args: &[&str]) -> Res<()> {
    let out = Command::new(openssl_bin())
        .args(args)
        .output()
        .map_err(|e| format!("run openssl: {}", e))?;
    if out.status.success() {
        Ok(())
    } else {
        let stderr = String::from_utf8_lossy(&out.stderr).trim().to_string();
        Err(format!("openssl {} failed: {}", args.first().unwrap_or(&""), stderr))
    }
}

fn sign_manifest(manifest: &Path, private_key: &Path, sig: &Path) -> Res<()> {
    run_openssl(&[
        "pkeyutl", "-sign", "-inkey", &private_key.to_string_lossy(),
        "-rawin", "-in", &manifest.to_string_lossy(), "-out", &sig.to_string_lossy(),
    ])
}

fn verify_signature(manifest: &Path, public_key: &Path, sig: &Path) -> Res<()> {
    run_openssl(&[
        "pkeyutl", "-verify", "-pubin", "-inkey", &public_key.to_string_lossy(),
        "-rawin", "-in", &manifest.to_string_lossy(), "-sigfile", &sig.to_string_lossy(),
    ])
    .map_err(|_| "signature verification failed".to_string())
}

/// Verify an image file byte-for-byte against a manifest.
fn verify_image(image: &Path, manifest: &Manifest) -> Res<()> {
    let mut idx = 0usize;
    let (size, hash) = scan_image(image, manifest.chunk_size, |offset, bytes| {
        let expected = manifest
            .chunks
            .get(idx)
            .ok_or_else(|| "image has more chunks than manifest".to_string())?;
        if expected.offset != offset || expected.len != bytes.len() as u64 {
            return Err(format!("chunk {} geometry mismatch", idx));
        }
        if sha256_hex(bytes) != expected.sha256 {
            return Err(format!("chunk {} hash mismatch", idx));
        }
        idx += 1;
        Ok(())
    })?;
    if idx != manifest.chunks.len() || size != manifest.image_size || hash != manifest.image_sha256 {
        return Err("image does not match manifest (size or whole-image hash)".into());
    }
    Ok(())
}

// ----------------------------------------------------------------- commands

struct Args {
    positional: Vec<String>,
    flags: HashMap<String, String>,
}

fn parse_args(raw: &[String]) -> Args {
    let mut positional = Vec::new();
    let mut flags = HashMap::new();
    let mut i = 0;
    while i < raw.len() {
        let a = &raw[i];
        if let Some(name) = a.strip_prefix("--") {
            if let Some((k, v)) = name.split_once('=') {
                flags.insert(k.to_string(), v.to_string());
            } else if i + 1 < raw.len() && !raw[i + 1].starts_with("--") {
                flags.insert(name.to_string(), raw[i + 1].clone());
                i += 1;
            } else {
                flags.insert(name.to_string(), "true".to_string());
            }
        } else {
            positional.push(a.clone());
        }
        i += 1;
    }
    Args { positional, flags }
}

impl Args {
    fn pos(&self, i: usize, what: &str) -> Res<&str> {
        self.positional.get(i).map(|s| s.as_str()).ok_or_else(|| format!("missing {}", what))
    }
    fn flag(&self, name: &str) -> Option<&str> {
        self.flags.get(name).map(|s| s.as_str())
    }
    fn chunk_size(&self) -> Res<u64> {
        match self.flag("chunk-size") {
            Some(v) => {
                let n: u64 = v.parse().map_err(|_| format!("bad --chunk-size '{}'", v))?;
                if n == 0 {
                    return Err("--chunk-size must be > 0".into());
                }
                Ok(n)
            }
            None => Ok(DEFAULT_CHUNK_SIZE),
        }
    }
}

fn cmd_make_manifest(args: &Args) -> Res<()> {
    let image = Path::new(args.pos(0, "image path")?);
    let out = Path::new(args.pos(1, "manifest output path")?);
    let version = args.flag("version").unwrap_or("0.0.0");
    let manifest = build_manifest(image, version, args.chunk_size()?)?;
    write_atomic(out, format!("{}\n", manifest.to_value().to_json()).as_bytes())?;
    println!(
        "{}",
        Value::Obj(vec![
            ("version".into(), json::string(&manifest.version)),
            ("image_size".into(), json::num(manifest.image_size)),
            ("image_sha256".into(), json::string(&manifest.image_sha256)),
            ("chunk_size".into(), json::num(manifest.chunk_size)),
            ("chunks".into(), json::num(manifest.chunks.len() as u64)),
        ])
        .to_json()
    );
    Ok(())
}

fn cmd_export_chunks(args: &Args) -> Res<()> {
    let image = Path::new(args.pos(0, "image path")?);
    let mirror = Path::new(args.pos(1, "mirror directory")?);
    std::fs::create_dir_all(mirror).map_err(|e| io_err("create mirror dir", e))?;
    let mut written = 0u64;
    let mut present = 0u64;
    scan_image(image, args.chunk_size()?, |_offset, bytes| {
        let hash = sha256_hex(bytes);
        let dest = mirror.join(&hash);
        if dest.exists() {
            present += 1;
        } else {
            write_atomic(&dest, bytes)?;
            written += 1;
        }
        Ok(())
    })?;
    println!(
        "{}",
        Value::Obj(vec![
            ("chunks_written".into(), json::num(written)),
            ("chunks_already_present".into(), json::num(present)),
        ])
        .to_json()
    );
    Ok(())
}

fn cmd_keygen(args: &Args) -> Res<()> {
    let private_key = Path::new(args.pos(0, "private key output path")?);
    let public_key = Path::new(args.pos(1, "public key output path")?);
    if private_key.exists() || public_key.exists() {
        return Err("refusing to overwrite an existing key file".into());
    }
    eprintln!("warning: keygen mints a TEST key. The production signing key is Ahmed's, kept offline, and its private half must never ship in an ISO.");
    run_openssl(&["genpkey", "-algorithm", "ED25519", "-out", &private_key.to_string_lossy()])?;
    run_openssl(&[
        "pkey", "-in", &private_key.to_string_lossy(),
        "-pubout", "-out", &public_key.to_string_lossy(),
    ])?;
    println!("{{\"key\":\"ed25519-test\"}}");
    Ok(())
}

fn cmd_sign(args: &Args) -> Res<()> {
    let manifest = Path::new(args.pos(0, "manifest path")?);
    // Refuse to sign a structurally invalid manifest.
    load_manifest(manifest)?;
    sign_manifest(manifest, Path::new(args.pos(1, "private key path")?), Path::new(args.pos(2, "signature output path")?))?;
    println!("{{\"signed\":true}}");
    Ok(())
}

fn cmd_verify(args: &Args) -> Res<()> {
    let manifest_path = Path::new(args.pos(0, "manifest path")?);
    let manifest = load_manifest(manifest_path)?;
    verify_signature(
        manifest_path,
        Path::new(args.pos(1, "public key path")?),
        Path::new(args.pos(2, "signature path")?),
    )?;
    if let Some(image) = args.flag("image") {
        verify_image(Path::new(image), &manifest)?;
    }
    println!(
        "{}",
        Value::Obj(vec![
            ("verified".into(), Value::Bool(true)),
            ("version".into(), json::string(&manifest.version)),
            ("image_sha256".into(), json::string(&manifest.image_sha256)),
        ])
        .to_json()
    );
    Ok(())
}

fn cmd_plan(args: &Args) -> Res<()> {
    let current = load_manifest(Path::new(args.pos(0, "current manifest path")?))?;
    let target = load_manifest(Path::new(args.pos(1, "target manifest path")?))?;
    let download = plan_delta(&current, &target);
    let changed_bytes: u64 = download.iter().map(|c| c.len).sum();
    let unique_target: HashSet<&str> = target.chunks.iter().map(|c| c.sha256.as_str()).collect();
    println!(
        "{}",
        Value::Obj(vec![
            ("from_version".into(), json::string(&current.version)),
            ("to_version".into(), json::string(&target.version)),
            ("total_chunks".into(), json::num(target.chunks.len() as u64)),
            ("unique_chunks".into(), json::num(unique_target.len() as u64)),
            ("changed_chunks".into(), json::num(download.len() as u64)),
            ("changed_bytes".into(), json::num(changed_bytes)),
            ("image_size".into(), json::num(target.image_size)),
            (
                "download".into(),
                Value::Arr(
                    download
                        .iter()
                        .map(|c| {
                            Value::Obj(vec![
                                ("sha256".into(), json::string(&c.sha256)),
                                ("len".into(), json::num(c.len)),
                            ])
                        })
                        .collect(),
                ),
            ),
        ])
        .to_json()
    );
    Ok(())
}

fn cmd_apply(args: &Args) -> Res<()> {
    let current_image = Path::new(args.flag("current-image").ok_or("missing --current-image")?);
    let manifest_path = Path::new(args.flag("target-manifest").ok_or("missing --target-manifest")?);
    let mirror = Path::new(args.flag("mirror").ok_or("missing --mirror")?);
    let out = Path::new(args.flag("out").ok_or("missing --out")?);

    // Signature first: never reconstruct from an unauthenticated manifest
    // when a key/signature pair is supplied (the production path).
    match (args.flag("public-key"), args.flag("sig")) {
        (Some(pubkey), Some(sig)) => verify_signature(manifest_path, Path::new(pubkey), Path::new(sig))?,
        (None, None) => eprintln!("warning: applying WITHOUT signature verification (no --public-key/--sig)"),
        _ => return Err("--public-key and --sig must be given together".into()),
    }
    let target = load_manifest(manifest_path)?;

    // Index reusable chunks of the current image by hash.
    let mut reusable: HashMap<String, (u64, u64)> = HashMap::new();
    scan_image(current_image, target.chunk_size, |offset, bytes| {
        reusable.entry(sha256_hex(bytes)).or_insert((offset, bytes.len() as u64));
        Ok(())
    })?;
    let mut current_file = File::open(current_image).map_err(|e| io_err("open current image", e))?;

    let tmp = tmp_path(out);
    let result = (|| -> Res<(u64, u64, u64)> {
        let mut out_file = File::create(&tmp).map_err(|e| io_err("create output temp", e))?;
        let mut whole = Sha256::new();
        let mut reused = 0u64;
        let mut fetched: HashSet<String> = HashSet::new();
        let mut fetched_bytes = 0u64;
        let mut buf = vec![0u8; target.chunk_size as usize];
        for chunk in &target.chunks {
            let bytes: Vec<u8> = match reusable.get(&chunk.sha256) {
                Some(&(offset, len)) if len == chunk.len => {
                    current_file
                        .seek(SeekFrom::Start(offset))
                        .map_err(|e| io_err("seek current image", e))?;
                    let slice = &mut buf[..chunk.len as usize];
                    current_file.read_exact(slice).map_err(|e| io_err("read current chunk", e))?;
                    reused += 1;
                    slice.to_vec()
                }
                _ => {
                    let chunk_path = mirror.join(&chunk.sha256);
                    let data = std::fs::read(&chunk_path).map_err(|e| {
                        io_err(&format!("read mirror chunk {}", chunk.sha256), e)
                    })?;
                    if fetched.insert(chunk.sha256.clone()) {
                        fetched_bytes += data.len() as u64;
                    }
                    data
                }
            };
            if bytes.len() as u64 != chunk.len {
                return Err(format!("chunk {} has wrong length {}", chunk.sha256, bytes.len()));
            }
            if sha256_hex(&bytes) != chunk.sha256 {
                return Err(format!("chunk {} hash mismatch (corrupt source)", chunk.sha256));
            }
            whole.update(&bytes);
            out_file.write_all(&bytes).map_err(|e| io_err("write output", e))?;
        }
        out_file.sync_all().map_err(|e| io_err("fsync output", e))?;
        if to_hex(&whole.finalize()) != target.image_sha256 {
            return Err("reconstructed image hash does not match manifest".into());
        }
        Ok((reused, fetched.len() as u64, fetched_bytes))
    })();
    match result {
        Ok((reused, fetched_chunks, fetched_bytes)) => {
            std::fs::rename(&tmp, out).map_err(|e| io_err("rename output into place", e))?;
            println!(
                "{}",
                Value::Obj(vec![
                    ("applied".into(), Value::Bool(true)),
                    ("version".into(), json::string(&target.version)),
                    ("image_size".into(), json::num(target.image_size)),
                    ("image_sha256".into(), json::string(&target.image_sha256)),
                    ("total_chunks".into(), json::num(target.chunks.len() as u64)),
                    ("reused_chunks".into(), json::num(reused)),
                    ("fetched_chunks".into(), json::num(fetched_chunks)),
                    ("fetched_bytes".into(), json::num(fetched_bytes)),
                ])
                .to_json()
            );
            Ok(())
        }
        Err(e) => {
            // Never leave a partial image where a slot image is expected.
            let _ = std::fs::remove_file(&tmp);
            Err(e)
        }
    }
}

fn print_state(state: &State, extra: Vec<(String, Value)>) {
    let mut pairs = match state.to_value() {
        Value::Obj(p) => p,
        _ => unreachable!(),
    };
    pairs.extend(extra);
    println!("{}", Value::Obj(pairs).to_json());
}

fn cmd_init(args: &Args) -> Res<()> {
    let path = Path::new(args.pos(0, "state path")?);
    let slot = args.flag("slot").unwrap_or("A");
    check_slot(slot)?;
    let max_attempts: u64 = args
        .flag("max-attempts")
        .map(|v| v.parse().map_err(|_| format!("bad --max-attempts '{}'", v)))
        .transpose()?
        .unwrap_or(3);
    if max_attempts == 0 {
        return Err("--max-attempts must be >= 1".into());
    }
    let state = State {
        active: slot.to_string(),
        pending: None,
        previous: None,
        attempts_left: max_attempts,
        max_attempts,
        version_active: args.flag("version").map(|s| s.to_string()),
        version_pending: None,
    };
    state.save(path)?;
    print_state(&state, vec![]);
    Ok(())
}

fn cmd_set_pending(args: &Args) -> Res<()> {
    let path = Path::new(args.pos(0, "state path")?);
    let slot = args.pos(1, "pending slot (A|B)")?;
    check_slot(slot)?;
    let mut state = State::load(path)?;
    if slot == state.active {
        return Err("pending slot must differ from the active slot".into());
    }
    state.previous = Some(state.active.clone());
    state.pending = Some(slot.to_string());
    state.version_pending = args.flag("version").map(|s| s.to_string());
    state.attempts_left = state.max_attempts;
    state.save(path)?;
    print_state(&state, vec![]);
    Ok(())
}

fn cmd_boot_ok(args: &Args) -> Res<()> {
    let path = Path::new(args.pos(0, "state path")?);
    let mut state = State::load(path)?;
    let promoted = apply_boot_ok(&mut state);
    state.save(path)?;
    print_state(&state, vec![("promoted".into(), Value::Bool(promoted))]);
    Ok(())
}

fn cmd_boot_fail(args: &Args) -> Res<()> {
    let path = Path::new(args.pos(0, "state path")?);
    let mut state = State::load(path)?;
    let outcome = apply_boot_fail(&mut state)?;
    state.save(path)?;
    let rolled_back = matches!(outcome, BootFail::RolledBack { .. });
    print_state(&state, vec![("rolled_back".into(), Value::Bool(rolled_back))]);
    Ok(())
}

fn cmd_status(args: &Args) -> Res<()> {
    let state = State::load(Path::new(args.pos(0, "state path")?))?;
    print_state(&state, vec![]);
    Ok(())
}

const USAGE: &str = "\
veyrion-ab-update 0.5.0 — VeyrionOS signed A/B delta update engine
usage:
  veyrion-ab-update make-manifest <image> <manifest.json> [--version V] [--chunk-size N]
  veyrion-ab-update export-chunks <image> <mirror-dir> [--chunk-size N]
  veyrion-ab-update keygen <private.pem> <public.pem>   (TEST KEYS ONLY)
  veyrion-ab-update sign <manifest.json> <private.pem> <sig>
  veyrion-ab-update verify <manifest.json> <public.pem> <sig> [--image <image>]
  veyrion-ab-update plan <current-manifest.json> <target-manifest.json>
  veyrion-ab-update apply --current-image <img> --target-manifest <m.json> --mirror <dir> --out <img> [--public-key <pub.pem> --sig <sig>]
  veyrion-ab-update init <state.json> [--slot A|B] [--version V] [--max-attempts N]
  veyrion-ab-update set-pending <state.json> <A|B> [--version V]
  veyrion-ab-update boot-ok <state.json>
  veyrion-ab-update boot-fail <state.json>
  veyrion-ab-update status <state.json>
  veyrion-ab-update version";

fn run() -> Res<()> {
    let raw: Vec<String> = std::env::args().skip(1).collect();
    let (cmd, rest) = raw.split_first().ok_or_else(|| USAGE.to_string())?;
    let args = parse_args(rest);
    match cmd.as_str() {
        "make-manifest" => cmd_make_manifest(&args),
        "export-chunks" => cmd_export_chunks(&args),
        "keygen" => cmd_keygen(&args),
        "sign" => cmd_sign(&args),
        "verify" => cmd_verify(&args),
        "plan" => cmd_plan(&args),
        "apply" => cmd_apply(&args),
        "init" => cmd_init(&args),
        "set-pending" => cmd_set_pending(&args),
        "boot-ok" => cmd_boot_ok(&args),
        "boot-fail" => cmd_boot_fail(&args),
        "status" => cmd_status(&args),
        "version" | "--version" => {
            println!("veyrion-ab-update 0.5.0");
            Ok(())
        }
        "help" | "--help" | "-h" => {
            println!("{}", USAGE);
            Ok(())
        }
        other => Err(format!("unknown command '{}'\n{}", other, USAGE)),
    }
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("error: {}", e);
            ExitCode::FAILURE
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn chunk(hash: &str, offset: u64, len: u64) -> Chunk {
        Chunk { offset, len, sha256: hash.repeat(64 / hash.len()) }
    }

    fn manifest(chunks: Vec<Chunk>) -> Manifest {
        let size: u64 = chunks.iter().map(|c| c.len).sum();
        Manifest {
            version: "t".into(),
            image_size: size,
            image_sha256: "0".repeat(64),
            chunk_size: 10,
            chunks,
        }
    }

    #[test]
    fn plan_only_changed_and_deduped() {
        let cur = manifest(vec![chunk("a", 0, 10), chunk("b", 10, 10)]);
        let tgt = manifest(vec![chunk("a", 0, 10), chunk("c", 10, 10), chunk("c", 20, 10), chunk("d", 30, 5)]);
        let plan = plan_delta(&cur, &tgt);
        assert_eq!(plan.len(), 2);
        assert_eq!(plan.iter().map(|c| c.len).sum::<u64>(), 15);
    }

    #[test]
    fn manifest_validation_rejects_tampering() {
        let good = manifest(vec![chunk("a", 0, 10), chunk("b", 10, 4)]);
        assert!(good.validate().is_ok());
        let mut bad = good.clone();
        bad.chunks[1].offset = 11;
        assert!(bad.validate().is_err());
        let mut bad = good.clone();
        bad.image_size += 1;
        assert!(bad.validate().is_err());
        let mut bad = good;
        bad.chunks[0].sha256 = "zz".into();
        assert!(bad.validate().is_err());
        // JSON round-trip preserves the manifest exactly.
        let m = manifest(vec![chunk("a", 0, 10), chunk("b", 10, 4)]);
        let parsed = Manifest::from_value(&json::parse(&m.to_value().to_json()).unwrap()).unwrap();
        assert_eq!(parsed, m);
    }

    #[test]
    fn boot_fail_rolls_back_after_max_attempts() {
        let mut s = State {
            active: "A".into(),
            pending: Some("B".into()),
            previous: Some("A".into()),
            attempts_left: 3,
            max_attempts: 3,
            version_active: Some("0.4".into()),
            version_pending: Some("0.5".into()),
        };
        assert_eq!(apply_boot_fail(&mut s).unwrap(), BootFail::Retry { attempts_left: 2 });
        assert_eq!(s.pending.as_deref(), Some("B"));
        assert_eq!(apply_boot_fail(&mut s).unwrap(), BootFail::Retry { attempts_left: 1 });
        assert_eq!(
            apply_boot_fail(&mut s).unwrap(),
            BootFail::RolledBack { active: "A".into() }
        );
        assert_eq!(s.active, "A");
        assert_eq!(s.pending, None);
        assert_eq!(s.version_active.as_deref(), Some("0.4"));
        assert!(apply_boot_fail(&mut s).is_err());
    }

    #[test]
    fn boot_ok_promotes_pending() {
        let mut s = State {
            active: "A".into(),
            pending: Some("B".into()),
            previous: Some("A".into()),
            attempts_left: 2,
            max_attempts: 3,
            version_active: Some("0.4".into()),
            version_pending: Some("0.5".into()),
        };
        assert!(apply_boot_ok(&mut s));
        assert_eq!(s.active, "B");
        assert_eq!(s.previous.as_deref(), Some("A"));
        assert_eq!(s.pending, None);
        assert_eq!(s.version_active.as_deref(), Some("0.5"));
        assert!(!apply_boot_ok(&mut s)); // normal boot, nothing pending
    }
}
