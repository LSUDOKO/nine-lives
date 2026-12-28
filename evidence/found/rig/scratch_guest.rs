use std::path::Path;
use std::sync::Arc;
use std::time::{Duration, Instant};

use tokio::sync::mpsc;
use virtax_machine::{
    Block, BlockName, Blocks, Boot, By, Bytes, Machine, MachineId, Most, Net, NetName, VolumeName,
};
use virtax_vmm::fitting::{self, Fittings};
use virtax_vmm::storage::Storage;
use virtax_vmm::vm::{Backing, Beginning, Ending, Setup, Vm, memory};

const SIZE: u64 = 512 << 20;

#[tokio::test(flavor = "multi_thread")]
#[ignore = "boots a guest kernel"]
async fn guest() {
    virtax_program::logs();
    let env = |name: &str| std::env::var(name).unwrap_or_else(|_| panic!("{name}"));
    let directory = tempfile::tempdir().unwrap();
    let disk = directory.path().join("boot.img");
    std::fs::write(&disk, vec![0u8; 4 << 20]).unwrap();
    let machine = Machine {
        id: MachineId::from("scratch"),
        cpus: 2,
        memory: Bytes(SIZE),
        most: Most {
            cpus: 2,
            memory: Bytes(SIZE),
        },
        blocks: Blocks {
            first: Block {
                name: BlockName::from("boot"),
                volume: VolumeName::from("scratch"),
            },
            rest: Vec::new(),
        },
        boot: Boot {
            by: By::Kernel,
            block: BlockName::from("boot"),
        },
        nets: vec![Net {
            name: NetName::from("main"),
            address: "10.64.0.2".to_owned().into(),
        }],
    };
    let fittings = Fittings {
        interrupt_controller: fitting::InterruptController::GicV3,
        seen: None,
        boot: fitting::Boot::Kernel {
            kernel: env("SCRATCH_KERNEL").into(),
            command_line: "console=ttyS0 quiet panic=-1 rdinit=/init net.ifnames=0".into(),
            initramfs: Some(env("SCRATCH_INITRAMFS").into()),
        },
        taps: [(
            NetName::from("main"),
            fitting::Tap {
                tap: fitting::TapName::from("vxn0".to_owned()),
                largest: fitting::Largest::USUAL,
            },
        )]
        .into_iter()
        .collect(),
        memory: None,
        files: [(BlockName::from("boot"), disk.into())]
            .into_iter()
            .collect(),
        state: None,
        assets: None,
    };
    let storage = Storage::new(
        Path::new("/nowhere/no-storage.sock"),
        tokio::runtime::Handle::current(),
    );
    let backing = Backing::File(Arc::new(memory::plain(SIZE).unwrap()));
    tokio::task::spawn_blocking(move || {
        let (out, mut written) = virtax_vmm::vm::serial::output();
        let (endings, _ended) = mpsc::unbounded_channel::<Ending>();
        let vm = Vm::start(
            Setup {
                machine: &machine,
                fittings: &fittings,
                memory: &backing,
                storage: &storage,
                assets: None,
                out,
                endings,
            },
            Beginning::Boot,
        )
        .expect("the machine starts");
        let (said, heard) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            while let Some(bytes) = written.blocking_recv() {
                let _ = said.send(bytes);
            }
        });
        let began = Instant::now();
        let mut all = String::new();
        while began.elapsed() < Duration::from_secs(60) && !all.contains("guest: end") {
            if let Ok(bytes) = heard.recv_timeout(Duration::from_millis(200)) {
                all.push_str(&String::from_utf8_lossy(&bytes));
            }
        }
        println!("--- the guest's console ---\n{all}\n---");
        drop(vm);
        assert!(all.contains("guest: end"), "the guest got to its end");
        assert!(!all.contains("STILL NOT DONE"), "a guest's command hangs");
    })
    .await
    .unwrap();
}
