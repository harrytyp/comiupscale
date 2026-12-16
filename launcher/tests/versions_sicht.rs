use comi_hd_launcher::services::catalog;

#[test]
fn delta_list_for_versions_screen() {
    let catalog = catalog::demo_catalog();
    let rows = catalog::version_rows(&catalog, Some("1.0.10"), None);
    let mut seen = 0usize;
    for row in rows {
        let version = row.version.version.as_str();
        match catalog::delta_packages(row.version, Some("1.0.10"), &[]) {
            Ok((kind, packages)) => {
                let names = packages
                    .iter()
                    .map(|package| package.filename.as_str())
                    .collect::<Vec<_>>()
                    .join(",");
                let names = if names.is_empty() {
                    "keine".to_owned()
                } else {
                    names
                };
                println!("DELTA\t{version}\t{}\t{names}", kind.id());
            }
            Err(error) => {
                println!("DELTA\t{version}\terror\t{error}");
            }
        }
        seen += 1;
    }
    assert_eq!(seen, 9, "demo catalog must expose 9 HD versions");
}
