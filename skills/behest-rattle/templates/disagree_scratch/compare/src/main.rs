// Scratch disagreement check, in the Rust dialect (a .rs file): unproved, so it can print.
// Run: bazel run //behest_scratch/compare
// Each line it prints is an input where two implementations of the same contract differ,
// which means a missing example. Exit status 0: no disagreement in RUNS inputs.

const RUNS: u32 = 100_000;

/// Mostly ordinary values, sometimes ones near the edges.
fn pick(bits: u64) -> u32 {
    let low = (bits & 0xFFFF_FFFF) as u32;
    match bits >> 61 {
        0 => u32::MAX - (low & 0xFF),
        1 => low & 0xFF,
        _ => low & 0xFFFF,
    }
}

fn main() -> u8 {
    let mut state: u64 = 0x9E37_79B9_7F4A_7C15;   // fixed seed: same inputs every run
    let mut found = 0u32;
    let mut i = 0u32;
    while i < RUNS && found < 20 {
        state = state.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        let a = pick(state);
        state = state.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        let b = pick(state);
        let (mine, other) = (midpoint::midpoint(a, b), alternative::midpoint(a, b));
        if mine != other {
            println!("midpoint({}, {}): implementation {}, alternative {}", a, b, mine, other);
            found += 1;
        }
        i += 1;
    }
    if found == 0 { 0 } else { 1 }
}
