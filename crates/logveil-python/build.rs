fn main() {
    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("macos") {
        // Keep the checkout directory out of the Mach-O library identifier.
        println!("cargo::rustc-link-arg-cdylib=-Wl,-install_name,@rpath/_native.so");
    }
}
