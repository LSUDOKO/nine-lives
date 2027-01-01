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
