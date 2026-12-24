fn main() {
    napi_build::setup();
    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("macos") {
        // The default Mach-O install name contains Cargo's absolute build directory.
        println!("cargo::rustc-link-arg-cdylib=-Wl,-install_name,@rpath/logveil.node");
    }
}
