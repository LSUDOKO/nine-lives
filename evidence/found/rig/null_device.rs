// Added to cli/tests/machine.rs.
// RIG: a null device of its own stands for /dev/null. Needs root.
#[tokio::test(flavor = "multi_thread")]
#[ignore = "needs root"]
async fn rig_null_device() {
    let api = serve(85).await;
    let directory = home("null-device");
    std::fs::create_dir_all(&directory).unwrap();
    let null = directory.join("null");
    let sh = |line: String| {
        let said = std::process::Command::new("sh").arg("-c").arg(&line).output().unwrap();
        println!("$ {line}\n{}{}", text(&said.stdout), text(&said.stderr));
    };
    sh(format!("mknod -m 666 {0} c 1 3; ls -l {0}", null.display()));
    let to = null.to_str().unwrap();
    let output = vx(api, &["machine", "fs", "read", "m-1", "hello.txt", "--output", to], b"").await;
    println!("$ vx machine fs read m-1 hello.txt --output {to}\n{}", text(&output.stdout));
    sh(format!("ls -l {to}"));
}
