fn main() {
    cc::Build::new().file("../../emu/lib.c").opt_level(3).warnings(false).compile("nescore");
    println!("cargo:rerun-if-changed=../../emu/lib.c");
    println!("cargo:rerun-if-changed=../../emu/nes.h");
}
