//! The runs of evidence/found/kept-links-*.txt and rooted-names-*.txt, added to
//! worker/images/src/served_tests.rs and run with --ignored: DOCKER_SAVED is an
//! unpacked `docker save`, and DISK the file its disk is written to.

#[test]
#[ignore = "a run on Docker's own layers"]
fn zz_dockers_own_layers() {
    let from = std::path::PathBuf::from(std::env::var("DOCKER_SAVED").expect("a saved image"));
    let said: serde_json::Value =
        serde_json::from_slice(&std::fs::read(from.join("manifest.json")).unwrap()).unwrap();
    let layers = said[0]["Layers"].as_array().unwrap().iter();
    let layers = layers
        .map(|layer| Layer::tar(std::fs::read(from.join(layer.as_str().unwrap())).unwrap()))
        .collect();
    let (image, digest) = served(a_config(), layers);
    let mut file = std::fs::File::create_new(std::env::var("DISK").unwrap()).expect("a file");
    match convert(&image, &digest, None, &known(&image), &mut file) {
        Ok(_) => println!("converted"),
        Err(error) => println!("{error}"),
    }
}

#[test]
#[ignore = "a run on Docker's own layers"]
fn zz_unpacked_with_a_hard_link_from_the_root() {
    let mut tar = tar::Builder::new(Vec::new());
    let mut header = tar::Header::new_gnu();
    header.set_size(4);
    header.set_mode(0o644);
    tar.append_data(&mut header, "etc/config", &b"same"[..]).unwrap();
    let mut header = tar::Header::new_gnu();
    header.set_size(0);
    header.set_entry_type(tar::EntryType::Link);
    tar.append_link(&mut header, "etc/alias", "/etc/config").unwrap();
    let (image, digest) = served(a_config(), vec![Layer::tar(tar.into_inner().unwrap())]);
    let into = tempfile::tempdir().unwrap();
    match crate::unpack(&image, &digest, None, &known(&image), into.path()) {
        Ok(_) => println!("etc/alias: {}", std::fs::read_to_string(into.path().join("etc/alias")).unwrap()),
        Err(error) => println!("{error}: {:?}", std::error::Error::source(&error).map(ToString::to_string)),
    }
}
