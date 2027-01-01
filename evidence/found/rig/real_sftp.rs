// Added to the tests of ingress/bin/src/gateway/sftp.rs.
    // RIG: OpenSSH's own scp, which speaks sftp, against serve, through socat in ssh's place.
    #[tokio::test]
    #[ignore = "needs scp and socat"]
    async fn rig_real_sftp() {
        use std::os::unix::ffi::OsStrExt as _;
        let outer = tempfile::tempdir().unwrap();
        let (machine, here) = (outer.path().join("machine"), outer.path().join("here"));
        let name = std::ffi::OsStr::from_bytes(b"caf\xe9.txt");
        for dir in [machine.join("notes"), machine.join("in"), here.join("mine")] {
            std::fs::create_dir_all(dir).unwrap();
        }
        std::fs::write(machine.join("notes").join(name), "coffee").unwrap();
        std::fs::write(machine.join("notes/tea.txt"), "tea").unwrap();
        std::fs::write(here.join("mine").join(name), "coffee").unwrap();
        std::fs::write(here.join("mine").join(std::ffi::OsStr::from_bytes(b"caf\xe8.txt")), "another").unwrap();
        let at = outer.path().join("rig.sock");
        let listener = tokio::net::UnixListener::bind(&at).unwrap();
        let init = Backend::fake(machine.clone())
            .init(&MachineId::from("m"))
            .files(None);
        tokio::spawn(async move {
            while let Ok((stream, _)) = listener.accept().await {
                serve(init.clone(), stream);
            }
        });
        let gateway = outer.path().join("gateway");
        std::fs::write(&gateway, format!("#!/bin/sh\nexec socat - UNIX-CONNECT:{}\n", at.display())).unwrap();
        std::fs::set_permissions(&gateway, std::os::unix::fs::PermissionsExt::from_mode(0o755)).unwrap();
        for (args, then) in [(["m:/notes", "."], here.join("notes")), (["mine", "m:/in"], machine.join("in/mine"))] {
            println!("$ scp -r {}", args.join(" "));
            let mut scp = tokio::process::Command::new("scp");
            scp.args(["-q", "-r", "-D"]).arg(&gateway).args(args).current_dir(&here).kill_on_drop(true);
            let ended = tokio::time::timeout(std::time::Duration::from_secs(20), scp.output()).await.unwrap().unwrap();
            print!("{}", ended.stderr.escape_ascii().to_string().replace("\\r", "").replace("\\n", "\n").replace("\\\\", "\\").replace("\\\"", "\""));
            println!("scp ended with {}", ended.status.code().unwrap());
            println!("$ ls -b {}", if args[0] == "mine" { "/in/mine     # in the machine" } else { "notes" });
            let ls = std::process::Command::new("ls").env("LC_ALL", "C").arg("-b").arg(then).output().unwrap();
            println!("{}", String::from_utf8_lossy(&ls.stdout));
        }
    }
