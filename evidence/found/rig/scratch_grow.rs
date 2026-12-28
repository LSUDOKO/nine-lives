#![allow(dead_code, unused_imports)]
//! A block whose link to the storage server goes down is joined again before
//! its machine's processors next run, and goes on from where its requests
//! stood; one that cannot be had back is never left silent.

use std::fs::File;
use std::net::Shutdown;
use std::os::unix::fs::FileExt;
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Condvar, Mutex};
use std::time::{Duration, Instant};

use tokio::sync::mpsc;
use tokio_util::sync::CancellationToken;
use tonic::transport::Server;
use tonic::{Request, Response, Status};
use virtax_machine::{
    Block, BlockName, Blocks, Boot, By, Bytes, Machine, MachineId, Most, VolumeName,
};
use virtax_storage::storage_server::{self, StorageServer};
use virtax_storage::vhost;
use virtax_storage::{AttachAnswer, AttachRequest, DetachAnswer, DetachRequest};
use virtax_vmm::fitting::{self, Fittings};
use virtax_vmm::proto::saved;
use virtax_vmm::storage::Storage;
use virtax_vmm::vm::{Backing, Beginning, Ending, Prepared, Setup, Shape, Vm, memory};

const BOOT: Duration = Duration::from_secs(60);
const UP: &str = "virtax-guest: up";
const VOLUME: &str = "virtax-try-rejoin";
const NEEDS_RESET: u32 = 0x40;
const RING_EVENT_IDX: u64 = 1 << 29;
/// The machine writes only when its programs ask it to: no periodic
/// writeback and no periodic journal commit, so that nothing but what it was
/// told can wake a machine waiting on its disk.
const QUIET: &str = "console=ttyS0 root=/dev/vda rw rootflags=commit=600 sysctl.vm.dirty_writeback_centisecs=0 init=/init panic=-1";
/// How far ahead of the used ring the machine is made to ask for its next
/// interrupt, so that what is answered meanwhile is not told.
const UNTOLD: u16 = 0x4000;
const WRITER: &str = "(i=0; while true; do dd if=/dev/urandom of=/w.$i bs=64k count=8 conv=fsync 2>/dev/null && sha256sum /w.$i >> /sums; i=$((i + 1)); done) & echo $! > /writer";

fn wanted(name: &str) -> String {
    std::env::var(name).unwrap_or_else(|_| panic!("{name} is not set"))
}

/// Whether the storage server's answers are held back.
#[derive(Default)]
struct Gate {
    held: Mutex<bool>,
    freed: Condvar,
}

impl Gate {
    fn pass(&self) {
        let mut held = self.held.lock().expect("the lock is not poisoned");
        while *held {
            held = self.freed.wait(held).expect("the lock is not poisoned");
        }
    }

    fn hold(&self, held: bool) {
        *self.held.lock().expect("the lock is not poisoned") = held;
        self.freed.notify_all();
    }
}

/// The volume's blocks in a file, as one link of the storage server serves
/// them: a request it takes is answered once its gate lets it pass.
struct FileBlock {
    file: Arc<File>,
    size: u64,
    gate: Arc<Gate>,
}

impl vhost::Block for FileBlock {
    type Error = std::io::Error;

    fn size(&self) -> u64 {
        self.size
    }

    fn read(&self, at: u64, into: &mut [u8]) -> std::io::Result<()> {
        self.gate.pass();
        self.file.read_exact_at(into, at)
    }

    fn write(&self, at: u64, data: &[u8]) -> std::io::Result<()> {
        self.gate.pass();
        self.file.write_all_at(data, at)
    }

    fn write_zeroes(&self, at: u64, len: u64) -> std::io::Result<()> {
        self.gate.pass();
        let zeroes = vec![0u8; usize::try_from(len).map_err(std::io::Error::other)?];
        self.file.write_all_at(&zeroes, at)
    }

    fn discard(&self, _at: u64, _len: u64) -> std::io::Result<()> {
        self.gate.pass();
        Ok(())
    }

    fn flush(&self) -> std::io::Result<()> {
        self.gate.pass();
        self.file.sync_data()
    }
}

/// Room enough for every write the try makes, whatever the disk under it
/// holds.
struct Plenty;

impl vhost::Room for Plenty {
    fn free(&self) -> std::io::Result<vhost::Free> {
        Ok(vhost::Free {
            free: 1 << 40,
            total: 1 << 40,
        })
    }
}

/// One link the volume is served on: its end of the vmm's connection and the
/// gate of its answers.
struct Serving {
    stream: Option<UnixStream>,
    gate: Arc<Gate>,
}

/// The storage server as the vmm sees it: it serves the volume again
/// whenever it is attached, with the storage server's own vhost-user server,
/// and can be told to refuse it.
#[derive(Clone)]
struct StandIn {
    disk: Arc<File>,
    socket: PathBuf,
    watcher: Arc<vhost::Watcher>,
    serving: Arc<Mutex<Option<Arc<Mutex<Serving>>>>>,
    refusing: Arc<AtomicBool>,
    attached: Arc<Mutex<usize>>,
    /// Holds each attach unanswered while set, as a wedged storage server.
    stalling: Arc<AtomicBool>,
    detached: Arc<Mutex<usize>>,
    /// The volume is served by a process of its own (helper_link_to_kill),
    /// which the test kills and starts again: an attach only answers.
    outside: Arc<AtomicBool>,
}

impl StandIn {
    fn serving(&self) -> Arc<Mutex<Serving>> {
        self.serving
            .lock()
            .expect("the lock is not poisoned")
            .clone()
            .expect("the volume is served")
    }

    /// Holds back the answers to what the link takes from now on, or lets
    /// them go.
    fn hold(&self, held: bool) {
        let gate = self
            .serving()
            .lock()
            .expect("the lock is not poisoned")
            .gate
            .clone();
        gate.hold(held);
    }

    /// Lets the volume go, as the storage server does when its worker lets a
    /// moving machine's disks go: the link to the vmm is closed, and what it
    /// held back is never answered.
    fn let_go(&self) {
        let Some(serving) = self
            .serving
            .lock()
            .expect("the lock is not poisoned")
            .take()
        else {
            return;
        };
        let stream = serving
            .lock()
            .expect("the lock is not poisoned")
            .stream
            .take();
        if let Some(stream) = stream {
            let _ = stream.shutdown(Shutdown::Both);
        }
    }

    /// Listens for the vmm on the volume's socket and serves each connection
    /// in turn on a link of its own, until the volume is let go.
    fn listen(&self) -> Arc<Mutex<Serving>> {
        let _ = std::fs::remove_file(&self.socket);
        let listener = UnixListener::bind(&self.socket).expect("the stand-in listens");
        let gate = Arc::new(Gate::default());
        let serving = Arc::new(Mutex::new(Serving {
            stream: None,
            gate: gate.clone(),
        }));
        let block = Arc::new(FileBlock {
            size: self.disk.metadata().expect("the disk is there").len(),
            file: self.disk.clone(),
            gate,
        });
        let (watcher, kept) = (self.watcher.clone(), serving.clone());
        std::thread::spawn(move || {
            while let Ok((stream, _)) = listener.accept() {
                let block = {
                    let mut kept = kept.lock().expect("the lock is not poisoned");
                    kept.stream = Some(stream.try_clone().expect("the stream is kept"));
                    kept.gate = Arc::new(Gate::default());
                    Arc::new(FileBlock {
                        file: block.file.clone(),
                        size: block.size,
                        gate: kept.gate.clone(),
                    })
                };
                let mapped = Arc::new(vhost::Mapped::default());
                let around = vhost::Around {
                    channel: &vhost::Channel::default(),
                    watcher: &watcher,
                    volume: VOLUME,
                    mapped: &mapped,
                };
                let _ = vhost::serve(stream, block, [7; vhost::ID_BYTES], 2, around);
                if kept
                    .lock()
                    .expect("the lock is not poisoned")
                    .stream
                    .is_none()
                {
                    return;
                }
            }
        });
        serving
    }
}

#[tonic::async_trait]
impl storage_server::Storage for StandIn {
    async fn attach(
        &self,
        request: Request<AttachRequest>,
    ) -> Result<Response<AttachAnswer>, Status> {
        let volume = request.into_inner().volume;
        if volume != VOLUME {
            return Err(Status::not_found("no such volume"));
        }
        if self.refusing.load(Ordering::SeqCst) {
            return Err(Status::unavailable("the volume is held by another worker"));
        }
        while self.stalling.load(Ordering::SeqCst) {
            tokio::time::sleep(Duration::from_millis(5)).await;
        }
        if !self.outside.load(Ordering::SeqCst) {
            let stand_in = self.clone();
            tokio::task::spawn_blocking(move || {
                let mut serving = stand_in.serving.lock().expect("the lock is not poisoned");
                if serving.is_none() {
                    *serving = Some(stand_in.listen());
                }
            })
            .await
            .expect("the try is set up");
        }
        *self.attached.lock().expect("the lock is not poisoned") += 1;
        Ok(Response::new(AttachAnswer {
            attached: volume,
            ..Default::default()
        }))
    }

    async fn detach(
        &self,
        request: Request<DetachRequest>,
    ) -> Result<Response<DetachAnswer>, Status> {
        *self.detached.lock().expect("the lock is not poisoned") += 1;
        Ok(Response::new(DetachAnswer {
            detached: request.into_inner().volume,
            ..Default::default()
        }))
    }
}

struct Console {
    seen: Arc<Mutex<String>>,
    cursor: usize,
}

impl Console {
    fn open() -> (Self, virtax_vmm::vm::serial::Output) {
        let (out, mut written) = virtax_vmm::vm::serial::output();
        let seen = Arc::new(Mutex::new(String::new()));
        let filling = seen.clone();
        tokio::spawn(async move {
            while let Some(bytes) = written.recv().await {
                let text = String::from_utf8_lossy(&bytes).into_owned();
                print!("{text}");
                filling
                    .lock()
                    .expect("the lock is not poisoned")
                    .push_str(&text);
            }
        });
        (Self { seen, cursor: 0 }, out)
    }

    fn find(&mut self, wanted: &str) -> Option<String> {
        let seen = self.seen.lock().expect("the lock is not poisoned");
        let at = seen[self.cursor..].find(wanted)?;
        let end = self.cursor + at + seen[self.cursor + at..].find('\n')?;
        let line = seen[self.cursor + at..end].trim_end().to_owned();
        self.cursor = end;
        Some(line)
    }

    async fn wait(&mut self, wanted: &str) -> String {
        let started = Instant::now();
        loop {
            if let Some(line) = self.find(wanted) {
                return line;
            }
            assert!(
                started.elapsed() < BOOT,
                "the machine never wrote {wanted:?}"
            );
            tokio::time::sleep(Duration::from_millis(20)).await;
        }
    }

    async fn run(&mut self, vm: &Vm, command: &str, mark: &str) -> String {
        type_line(
            vm,
            &format!("echo virtax-try: {mark}-$((40 + 2)) $({command})"),
        )
        .await;
        self.wait(&format!("virtax-try: {mark}-42")).await
    }
}

async fn type_line(vm: &Vm, line: &str) {
    let line = format!("{line}\n");
    let mut rest = line.as_bytes();
    while !rest.is_empty() {
        rest = &rest[vm.type_in(rest)..];
        if !rest.is_empty() {
            tokio::time::sleep(Duration::from_millis(2)).await;
        }
    }
}

fn number(line: &str) -> u64 {
    line.split_whitespace()
        .nth(2)
        .and_then(|count| count.parse().ok())
        .unwrap_or_else(|| panic!("no number in {line:?}"))
}

/// A machine whose root disk is the stand-in's volume, and what it needs.
struct Try {
    _directory: tempfile::TempDir,
    machine: Machine,
    fittings: Fittings,
    backing: Backing,
    storage: Storage,
    stand_in: StandIn,
    stop: CancellationToken,
}

impl Try {
    async fn new() -> Self {
        let directory = tempfile::tempdir().expect("the try is set up");
        let disk = directory.path().join("root.ext4");
        std::fs::File::create(&disk).unwrap().set_len(64 << 20).unwrap();
        let blocks = directory.path().join("blocks.sock");
        let vhost = directory.path().join("vhost");
        std::fs::create_dir(&vhost).expect("the try is set up");
        let stand_in = StandIn {
            socket: virtax_vmm::storage::socket(&vhost, &VolumeName::from(VOLUME)),
            disk: Arc::new(
                std::fs::OpenOptions::new()
                    .read(true)
                    .write(true)
                    .open(&disk)
                    .expect("the try is set up"),
            ),
            watcher: vhost::Watcher::start(Arc::new(Plenty), vhost::BUDGET)
                .expect("the try is set up"),
            serving: Arc::default(),
            refusing: Arc::default(),
            stalling: Arc::default(),
            detached: Arc::default(),
            attached: Arc::default(),
            outside: Arc::default(),
        };
        let stop = CancellationToken::new();
        {
            let (blocks, stop) = (blocks.clone(), stop.clone());
            let router = Server::builder().add_service(StorageServer::new(stand_in.clone()));
            tokio::spawn(async move { virtax_program::serve_unix(router, &blocks, stop).await });
        }
        while !blocks.exists() {
            tokio::time::sleep(Duration::from_millis(10)).await;
        }
        let storage = Storage::new(&blocks, tokio::runtime::Handle::current());
        let size = 512 << 20;
        let root = BlockName::from("root");
        let machine = Machine {
            id: MachineId::from("virtax-try-rejoin"),
            cpus: 2,
            memory: Bytes(size),
            most: Most {
                cpus: 2,
                memory: Bytes(size),
            },
            blocks: Blocks {
                first: Block {
                    name: root.clone(),
                    volume: VolumeName::from(VOLUME),
                },
                rest: Vec::new(),
            },
            boot: Boot {
                by: By::Kernel,
                block: root,
            },
            nets: Vec::new(),
        };
        let fittings = Fittings {
            interrupt_controller: fitting::InterruptController::GicV3,
            seen: None,
            boot: fitting::Boot::Kernel {
                kernel: wanted("VIRTAX_TRY_KERNEL").into(),
                command_line: "console=ttyS0 quiet rdinit=/init panic=-1".into(),
                initramfs: Some(wanted("SCRATCH_INITRAMFS").into()),
            },
            taps: Default::default(),
            memory: None,
            files: Default::default(),
            state: None,
            assets: None,
        };
        Self {
            _directory: directory,
            machine,
            fittings,
            backing: Backing::File(Arc::new(memory::plain(size).expect("the try is set up"))),
            storage,
            stand_in,
            stop,
        }
    }

    async fn start(&self, state: Option<saved::State>) -> anyhow::Result<(Vm, Console)> {
        let (console, out) = Console::open();
        let (machine, fittings, backing, storage) = (
            self.machine.clone(),
            self.fittings.clone(),
            self.backing.clone(),
            self.storage.clone(),
        );
        let vm = tokio::task::spawn_blocking(move || {
            let (endings, _ended) = mpsc::unbounded_channel::<Ending>();
            let setup = Setup {
                machine: &machine,
                fittings: &fittings,
                memory: &backing,
                storage: &storage,
                assets: None,
                out,
                endings,
            };
            match &state {
                Some(state) => Vm::start(setup, Beginning::Carry(state)),
                None => Vm::start(setup, Beginning::Boot),
            }
        })
        .await
        .expect("the try is set up")?;
        Ok((vm, console))
    }

    fn memory(&self) -> &File {
        match &self.backing {
            Backing::File(file) => file,
            _ => unreachable!("the try's memory is a file"),
        }
    }

    fn read16(&self, at: u64) -> u16 {
        let mut bytes = [0u8; 2];
        self.memory()
            .read_exact_at(&mut bytes, at)
            .expect("the machine's memory reads");
        u16::from_le_bytes(bytes)
    }

    fn write16(&self, at: u64, value: u16) {
        self.memory()
            .write_all_at(&value.to_le_bytes(), at)
            .expect("the machine's memory is written");
    }

    async fn booted_and_writing(&self) -> (Vm, Console) {
        let (vm, mut console) = self.start(None).await.expect("the machine boots");
        console.wait(UP).await;
        type_line(&vm, WRITER).await;
        tokio::time::sleep(Duration::from_millis(1500)).await;
        (vm, console)
    }
}


#[tokio::test(flavor = "multi_thread")]
#[ignore = "scratch"]
async fn a_disk_grown_while_its_storage_server_is_away_is_seen_at_its_new_size() {
    virtax_program::logs();
    let machine = Try::new().await;
    let (vm, mut console) = machine.start(None).await.expect("the machine boots");
    console.wait(UP).await;
    console.wait("guest: size 2 ").await;
    let grown = 128u64 << 20;
    println!("--- the storage server goes; the disk grows from 64 MiB (131072 sectors) to 128 MiB (262144); the server is back");
    machine.stand_in.disk.set_len(grown).unwrap();
    machine.stand_in.let_go();
    tokio::time::sleep(Duration::from_secs(10)).await;
    let seen = console.seen.lock().unwrap().clone();
    let last = seen.lines().rev().find(|line| line.starts_with("guest: size") && line.split_whitespace().count() == 4).unwrap().to_owned();
    let sectors: u64 = last.split_whitespace().last().unwrap().parse().unwrap();
    println!("--- lost blocks: {:?}", vm.lost());
    tokio::task::spawn_blocking(move || drop(vm)).await.unwrap();
    machine.stop.cancel();
    assert_eq!(sectors * 512, grown, "the bytes the machine sees 10 s after its block was joined again");
}
