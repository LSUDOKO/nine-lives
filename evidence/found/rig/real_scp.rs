// Added to the tests of ingress/bin/src/gateway/scp.rs. RIG_FROM has the files to send.
    // RIG: OpenSSH's own scp against serve, through socat in ssh's place.
    #[tokio::test]
    #[ignore = "needs scp and socat"]
    async fn rig_real_scp() {
        let from = std::env::var("RIG_FROM").unwrap();
        let root = tempfile::tempdir().unwrap();
        std::fs::create_dir(root.path().join("in")).unwrap();
        let at = root.path().join("rig.sock");
        let listener = tokio::net::UnixListener::bind(&at).unwrap();
        let ssh = root.path().join("ssh");
        std::fs::write(
            &ssh,
            format!("#!/bin/sh\nfor last; do :; done\n(printf '%s\\n' \"$last\"; exec cat) | exec socat - UNIX-CONNECT:{}\n", at.display()),
        )
        .unwrap();
        use std::os::unix::fs::PermissionsExt;
        std::fs::set_permissions(&ssh, std::fs::Permissions::from_mode(0o755)).unwrap();
        let init = init(root.path());
        tokio::spawn(async move {
            let (stream, _) = listener.accept().await.unwrap();
            let (reads, writes) = stream.into_split();
            let mut reads = BufReader::new(reads);
            let mut command = String::new();
            reads.read_line(&mut command).await.unwrap();
            println!("the gateway is asked: {}", command.trim());
            let scp = parse(command.trim()).unwrap();
            println!("the gateway ends with {}", serve(&init, scp, reads, writes).await);
        });
        let mut scp = tokio::process::Command::new("scp");
        scp.args(["-O", "-r", "-S"]).arg(&ssh);
        scp.args(from.split(' ')).arg("m:/in/").kill_on_drop(true);
        let ended = tokio::time::timeout(std::time::Duration::from_secs(20), scp.status()).await;
        match ended {
            Ok(status) => println!("scp ended: {}", status.unwrap()),
            Err(_) => println!("scp has not ended after 20 s"),
        }
        let left = std::process::Command::new("ls").arg("-lR").arg(root.path().join("in")).output();
        println!("{}", String::from_utf8_lossy(&left.unwrap().stdout));
    }
