use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::thread;
use std::time::Duration;

use comi_hd_launcher::services::pipeline::{
    BridgeRequest, Event, PreflightFacts, RunPhase, RunState, check_preflight, parse_config,
    parse_event, start_run,
};
use comi_hd_launcher::services::state::read_upscaler_result;

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-upscaler-it-{tag}-{}",
        std::process::id()
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).expect("temp dir");
    dir
}

fn rabbit_delay() {
    thread::sleep(Duration::from_millis(20));
}

struct Fixture {
    root: PathBuf,
    script: PathBuf,
    request: BridgeRequest,
    facts: PreflightFacts,
}

fn fixture(tag: &str, script_body: &str) -> Fixture {
    let root = temp_dir(tag);
    let script = root.join("helper.sh");
    fs::write(&script, script_body).expect("write fake helper");
    let config_path = root.join("config.yaml");
    fs::write(&config_path, "mode: \"full\"\n").expect("write config");
    let target_dir = root.join("hd");
    fs::create_dir_all(&target_dir).expect("target dir");
    let state_path = root.join("engine").join("comi-hd-state.json");
    let request = BridgeRequest {
        program: PathBuf::from("/bin/sh"),
        args: vec![script.to_string_lossy().into_owned()],
        config_path,
        target_dir,
        resume: false,
        lock_path: root.join("upscaler.lock"),
        cancel_file: root.join("upscaler.cancel"),
        log_path: Some(root.join("logs").join("upscaler.log")),
        state_path,
    };
    Fixture {
        root,
        script,
        request,
        facts: PreflightFacts::healthy(),
    }
}

fn binary() -> &'static str {
    env!("CARGO_BIN_EXE_comi-hd-launcher")
}

fn dump_tree(state: &str) -> String {
    let output = Command::new(binary())
        .args([
            "--dump-tree",
            "--page",
            "upscaler",
            "--state",
            state,
            "--size",
            "800x600",
        ])
        .output()
        .expect("run upscaler dump-tree");
    assert!(
        output.status.success(),
        "upscaler dump-tree {state} failed: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    String::from_utf8_lossy(&output.stdout).into_owned()
}

fn pid_alive(pid: u32) -> bool {
    let proc_root = Path::new("/proc");
    if proc_root.is_dir() {
        return proc_root.join(pid.to_string()).exists();
    }
    Command::new("kill")
        .args(["-0", &pid.to_string()])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()
        .map(|status| status.success())
        .unwrap_or(false)
}

#[test]
fn event_contract_parses_and_ui_states_follow_events() {
    let step_start = parse_event(
        r#"{"type":"step_start","index":0,"name":"Extraktion","total":13}"#,
    )
    .expect("step_start");
    assert_eq!(
        step_start,
        Event::StepStart {
            index: 0,
            name: "Extraktion".to_owned(),
            total: 13,
        }
    );
    let progress = parse_event(r#"{"type":"progress","index":0,"fraction":0.42}"#)
        .expect("progress");
    match progress {
        Event::Progress { index, fraction } => {
            assert_eq!(index, 0);
            assert!((fraction - 0.42).abs() < 0.0001);
        }
        other => panic!("unexpected event: {other:?}"),
    }
    assert_eq!(
        parse_event(r#"{"type":"result","index":0,"status":"ok"}"#).unwrap(),
        Event::Result {
            index: 0,
            status: "ok".to_owned(),
        }
    );
    assert_eq!(
        parse_event(r#"{"type":"result","index":1,"status":"skipped"}"#).unwrap(),
        Event::Result {
            index: 1,
            status: "skipped".to_owned(),
        }
    );
    assert_eq!(
        parse_event(r#"{"type":"log","message":"Hallo"}"#).unwrap(),
        Event::Log {
            message: "Hallo".to_owned(),
        }
    );
    assert_eq!(
        parse_event(r#"{"type":"error","message":"kaputt","step":"Upscale"}"#).unwrap(),
        Event::Error {
            message: "kaputt".to_owned(),
            step: Some("Upscale".to_owned()),
        }
    );
    assert_eq!(
        parse_event(r#"{"type":"done","status":"ok","exit":0}"#).unwrap(),
        Event::Done {
            status: "ok".to_owned(),
            exit: 0,
        }
    );
    assert!(parse_event(r#"{"type":"progress","index":0,"fraction":"x"}"#).is_err());
    assert!(parse_event(r#"{"type":"result","index":0,"status":"vielleicht"}"#).is_err());
    assert!(parse_event(r#"{"type":"done","status":"ok"}"#).is_err());
    assert!(parse_event(r#"{"type":"unbekannt"}"#).is_err());

    let mut run = RunState::ready("hd/", false);
    assert_eq!(run.phase, RunPhase::Ready);
    run.apply(&Event::StepStart {
        index: 0,
        name: "Extraktion".to_owned(),
        total: 2,
    });
    assert_eq!(run.phase, RunPhase::Running);
    assert_eq!(run.total, 2);
    run.apply(&Event::Progress {
        index: 0,
        fraction: 0.42,
    });
    assert_eq!(run.phase, RunPhase::Running);
    assert!((run.steps[0].fraction - 0.42).abs() < 0.0001);
    assert!(run.percent > 0.0 && run.percent < 1.0);
    run.apply(&Event::Result {
        index: 0,
        status: "ok".to_owned(),
    });
    run.apply(&Event::StepStart {
        index: 1,
        name: "Packcheck".to_owned(),
        total: 2,
    });
    run.apply(&Event::Progress {
        index: 1,
        fraction: 1.0,
    });
    run.apply(&Event::Result {
        index: 1,
        status: "skipped".to_owned(),
    });
    run.apply(&Event::Done {
        status: "ok".to_owned(),
        exit: 0,
    });
    assert_eq!(run.phase, RunPhase::Success);
    assert!((run.percent - 1.0).abs() < 0.0001);
    assert_eq!(run.steps[1].status, "skipped");

    let mut failed = RunState::ready("hd/", false);
    failed.apply(&Event::StepStart {
        index: 0,
        name: "Hochskalieren".to_owned(),
        total: 1,
    });
    failed.apply(&Event::Error {
        message: "Plattenplatz fehlt".to_owned(),
        step: Some("Hochskalieren".to_owned()),
    });
    assert_eq!(failed.phase, RunPhase::Failed);
    assert_eq!(failed.error.as_deref(), Some("Plattenplatz fehlt"));
    assert_eq!(failed.steps[0].status, "fehler");

    let mut aborted = RunState::ready("hd/", true);
    aborted.apply(&Event::Done {
        status: "aborted".to_owned(),
        exit: 130,
    });
    assert_eq!(aborted.phase, RunPhase::Aborted);
    assert_eq!(aborted.exit, Some(130));
}

#[test]
fn fake_helper_events_reach_state_and_result_lands_in_state() {
    let script = r#"#!/bin/sh
printf '%s\n' \
'{"type":"step_start","index":0,"name":"Extraktion","total":2}' \
'{"type":"progress","index":0,"fraction":0.5}' \
'{"type":"log","message":"Extraktion laeuft"}' \
'{"type":"result","index":0,"status":"ok"}' \
'{"type":"step_start","index":1,"name":"Packcheck","total":2}' \
'{"type":"progress","index":1,"fraction":1.0}' \
'{"type":"result","index":1,"status":"skipped"}' \
'{"type":"log","message":"Fertig"}' \
'{"type":"done","status":"ok","exit":0}'
"#;
    let fx = fixture("events", script);
    let mut run = start_run(&fx.request, &fx.facts).expect("start fake helper");
    assert!(run.lock_held());
    assert!(fx.request.lock_path.exists());
    let events = run.drain_events().expect("drain fake events");
    assert_eq!(events.len(), 9);
    let state = run.finish().expect("finish fake helper");
    assert_eq!(state.phase, RunPhase::Success);
    assert_eq!(state.total, 2);
    assert_eq!(state.steps.len(), 2);
    assert_eq!(state.steps[0].status, "ok");
    assert_eq!(state.steps[1].status, "skipped");
    assert!(state.logs.iter().any(|line| line.contains("Extraktion laeuft")));
    assert_eq!(state.exit, Some(0));
    assert!(!run.lock_held());
    assert!(!fx.request.lock_path.exists());

    let result = read_upscaler_result(&fx.request.state_path)
        .expect("read upscaler result")
        .expect("result exists");
    assert_eq!(result.status, "ok");
    assert_eq!(
        result.target,
        fx.request.target_dir.to_string_lossy().into_owned()
    );
    assert_eq!(result.steps_total, 2);
    assert_eq!(result.steps_done, 2);
    assert_eq!(result.exit_code, 0);
    let log = fs::read_to_string(fx.request.log_path.as_ref().unwrap()).expect("log file");
    assert!(log.contains("Extraktion laeuft"));
    let _ = fs::remove_dir_all(&fx.root);
}

#[test]
fn second_start_is_blocked_and_cancel_frees_lock_and_only_own_tree() {
    let script = r#"#!/bin/sh
DIR=$(dirname "$0")
printf '%s\n' '{"type":"step_start","index":0,"name":"Hochskalieren","total":1}' '{"type":"progress","index":0,"fraction":0.1}'
sleep 60 &
echo $! > "$DIR/grandchild.pid"
sleep 60
"#;
    let fx = fixture("cancel", script);
    let mut outsider = Command::new("sleep")
        .arg("60")
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .expect("spawn unrelated process");

    let mut first = start_run(&fx.request, &fx.facts).expect("first run");
    let blocked = start_run(&fx.request, &fx.facts);
    assert!(blocked.is_err(), "second start must be blocked by the machine lock");
    let err = blocked.err().unwrap();
    assert!(
        err.contains("lock") || err.contains("held by another instance"),
        "unexpected lock error: {err}"
    );

    let first_event = first.next_event().expect("first event").expect("event present");
    assert!(matches!(first_event, Event::StepStart { .. }));
    let pid_file = fx.root.join("grandchild.pid");
    for _ in 0..100 {
        if pid_file.is_file() {
            break;
        }
        rabbit_delay();
    }
    let grandchild: u32 = fs::read_to_string(&pid_file)
        .expect("grandchild pid file")
        .trim()
        .parse()
        .expect("pid");
    assert!(pid_alive(grandchild), "grandchild should be alive before cancel");

    first.cancel().expect("cancel run");
    assert!(fx.request.cancel_file.exists(), "cancel sentinel must be written");
    let state = first.finish().expect("finish cancelled run");
    assert_eq!(state.phase, RunPhase::Aborted);
    assert_eq!(state.steps[0].status, "laeuft");
    assert!(!fx.request.lock_path.exists(), "lock must be released after cancel");
    assert!(!first.lock_held());

    for _ in 0..100 {
        if !pid_alive(grandchild) {
            break;
        }
        rabbit_delay();
    }
    assert!(!pid_alive(grandchild), "child process tree must be terminated");
    assert!(
        outsider.try_wait().expect("poll outsider").is_none(),
        "unrelated process must not be touched"
    );
    let _ = outsider.kill();
    let _ = outsider.wait();

    let result = read_upscaler_result(&fx.request.state_path)
        .expect("read aborted result")
        .expect("result exists");
    assert_eq!(result.status, "aborted");

    let mut again = start_run(&fx.request, &fx.facts).expect("lock is free after cancel");
    again.cancel().expect("cancel second run");
    let state = again.finish().expect("finish second run");
    assert_eq!(state.phase, RunPhase::Aborted);
    assert!(!fx.request.lock_path.exists());

    let _ = fs::remove_dir_all(&fx.root);
}

#[test]
fn preflight_errors_appear_before_helper_is_started() {
    let script = r#"#!/bin/sh
DIR=$(dirname "$0")
echo started > "$DIR/started.txt"
printf '%s\n' '{"type":"done","status":"ok","exit":0}'
"#;
    let fx = fixture("preflight", script);
    let marker = fx.root.join("started.txt");

    let mut no_disk = fx.facts.clone();
    no_disk.disk_free_bytes = 1024 * 1024 * 1024;
    assert!(!check_preflight(&no_disk).ok);
    let err = start_run(&fx.request, &no_disk).err().expect("disk error");
    assert!(err.contains("Plattenplatz"), "{err}");
    assert!(!marker.exists(), "helper must not start on disk preflight error");
    assert!(!fx.request.lock_path.exists());

    let mut no_ram = fx.facts.clone();
    no_ram.ram_available_bytes = 1024 * 1024 * 1024;
    let err = start_run(&fx.request, &no_ram).err().expect("ram error");
    assert!(err.contains("RAM"), "{err}");
    assert!(!marker.exists(), "helper must not start on RAM preflight error");
    assert!(!fx.request.lock_path.exists());

    let mut no_components = fx.facts.clone();
    no_components.missing_components = vec!["full-pipeline".to_owned(), "alpha-bleed".to_owned()];
    let err = start_run(&fx.request, &no_components)
        .err()
        .expect("components error");
    assert!(err.contains("Komponenten"), "{err}");
    assert!(err.contains("full-pipeline"), "{err}");
    assert!(!marker.exists(), "helper must not start on component preflight error");
    assert!(!fx.request.lock_path.exists());

    let mut no_vulkan = fx.facts.clone();
    no_vulkan.vulkan_available = false;
    let err = start_run(&fx.request, &no_vulkan).err().expect("vulkan error");
    assert!(err.contains("Vulkan"), "{err}");
    assert!(!marker.exists(), "helper must not start on Vulkan preflight error");
    assert!(!fx.request.lock_path.exists());

    let report = check_preflight(&fx.facts);
    assert!(report.ok);
    assert_eq!(report.checks.len(), 5);
    assert_eq!(
        report
            .checks
            .iter()
            .map(|check| check.id.as_str())
            .collect::<Vec<_>>(),
        vec!["platform", "gpu", "ram", "disk", "components"]
    );
    let _ = fs::remove_dir_all(&fx.root);
}

#[test]
fn unsupported_platform_fails_and_offers_express() {
    let mut facts = PreflightFacts::healthy();
    facts.platform = "linux-arm64".to_owned();
    let report = check_preflight(&facts);
    assert!(!report.ok);
    assert!(report.express_offered);
    let platform_check = report
        .checks
        .iter()
        .find(|check| check.id == "platform")
        .expect("platform check");
    assert_eq!(platform_check.label, "Betriebssystem/Architektur");
    assert!(!platform_check.ok);
    assert!(platform_check.detail.contains("linux-arm64"), "{}", platform_check.detail);
    for supported in ["linux-x64", "windows-x64", "macos-arm64"] {
        assert!(
            platform_check.detail.contains(supported),
            "missing supported platform {supported} in {}",
            platform_check.detail
        );
    }
    assert!(
        report
            .errors
            .iter()
            .any(|error| error.starts_with("Vorflug: nicht unterstuetzte Plattform")),
        "{:?}",
        report.errors
    );
    assert_eq!(report.checks[0].id, "platform");
    let message = report.message();
    assert!(message.contains("Stattdessen Express anbieten."), "{message}");
}

#[test]
fn healthy_platform_check_is_ok() {
    let facts = PreflightFacts::healthy();
    assert_eq!(facts.platform, "linux-x64");
    let report = check_preflight(&facts);
    assert!(report.ok);
    assert!(!report.express_offered);
    let platform_check = report
        .checks
        .iter()
        .find(|check| check.id == "platform")
        .expect("platform check");
    assert_eq!(platform_check.label, "Betriebssystem/Architektur");
    assert!(platform_check.ok);
    assert!(platform_check.detail.contains("linux-x64"), "{}", platform_check.detail);
    assert_eq!(report.message(), "Vorflug ok: GPU/Vulkan, RAM, Plattenplatz und Komponenten bereit.");
}

#[test]
fn resume_and_bridge_arguments_use_argument_list() {
    let script = r#"#!/bin/sh
DIR=$(dirname "$0")
printf '%s\n' "$@" > "$DIR/args.txt"
printf '%s\n' '{"type":"done","status":"ok","exit":0}'
"#;
    let fx = fixture("args", script);
    let mut request = fx.request.clone();
    request.resume = true;
    let mut run = start_run(&request, &fx.facts).expect("start resume helper");
    let state = run.finish().expect("finish resume helper");
    assert_eq!(state.phase, RunPhase::Success);
    assert!(state.resume);
    let args_text = fs::read_to_string(fx.root.join("args.txt")).expect("args log");
    let args: Vec<&str> = args_text.lines().collect();
    for expected in ["--config", "--target", "--json-events", "--abort-file", "--resume"] {
        assert!(
            args.contains(&expected),
            "missing argument {expected} in {args:?}"
        );
    }
    let config = request.config_path.to_string_lossy().into_owned();
    let target = request.target_dir.to_string_lossy().into_owned();
    assert!(args.contains(&config.as_str()), "config path missing: {args:?}");
    assert!(args.contains(&target.as_str()), "target path missing: {args:?}");
    let _ = fs::remove_dir_all(&fx.root);
}

#[test]
fn config_options_are_fully_mapped() {
    let text = r#"
mode: "full"
game:
  path: "/games/COMI"
install:
  ziel: "/games/COMI/hd"
upscale:
  enabled: true
  engine: "realesrgan-ncnn-vulkan"
  model: "realesrgan-x4plus"
  scale: 4
  gpu: "0,1"
  tile_size: 256
  backend: "local"
  kaggle:
    dataset_slug: "owner/dataset"
    kernel_slug: "owner/kernel"
    accelerator: "NvidiaTeslaT4"
    timeout_min: 90
alpha:
  enabled: true
  filter: "bilinear"
  edge: "bleed"
  keyfill: false
  key_distance: 27
  key_transparent: false
"#;
    let cfg = parse_config(text);
    assert_eq!(cfg.mode, "full");
    assert_eq!(cfg.game_path, "/games/COMI");
    assert_eq!(cfg.install_ziel, "/games/COMI/hd");
    assert!(cfg.upscale_enabled);
    assert_eq!(cfg.engine, "realesrgan-ncnn-vulkan");
    assert_eq!(cfg.model, "realesrgan-x4plus");
    assert_eq!(cfg.scale, 4);
    assert_eq!(cfg.gpu, "0,1");
    assert_eq!(cfg.tile_size, 256);
    assert_eq!(cfg.backend, "local");
    assert_eq!(cfg.kaggle_dataset_slug, "owner/dataset");
    assert_eq!(cfg.kaggle_kernel_slug, "owner/kernel");
    assert_eq!(cfg.kaggle_accelerator, "NvidiaTeslaT4");
    assert_eq!(cfg.kaggle_timeout_min, 90);
    assert!(cfg.alpha_enabled);
    assert_eq!(cfg.alpha_filter, "bilinear");
    assert_eq!(cfg.alpha_edge, "bleed");
    assert!(!cfg.keyfill);
    assert_eq!(cfg.key_distance, 27);
    assert!(!cfg.key_transparent);

    let defaults = parse_config("mode: \"express\"\n");
    assert_eq!(defaults.backend, "local");
    assert_eq!(defaults.engine, "realesrgan-ncnn-vulkan");
    assert_eq!(defaults.model, "realesrgan-x4plus-anime");
    assert_eq!(defaults.alpha_filter, "lanczos");
    assert_eq!(defaults.alpha_edge, "filter");
    assert_eq!(defaults.key_distance, 20);
    assert!(defaults.keyfill);
    assert!(defaults.key_transparent);
}

#[test]
fn upscaler_screen_shows_states_options_preflight_and_hides_kaggle() {
    let ready = dump_tree("empty");
    for key in [
        "nav-upscaler",
        "state-message",
        "status-badge",
        "upscaler-phase",
        "upscaler-start-button",
        "upscaler-option-engine",
        "upscaler-option-gpu",
        "upscaler-option-backend",
        "upscaler-option-alpha",
        "upscaler-option-target",
        "upscaler-option-config",
        "upscaler-preflight-gpu",
        "upscaler-preflight-ram",
        "upscaler-preflight-disk",
        "upscaler-preflight-components",
        "upscaler-steps-scroll",
        "upscaler-log-scroll",
    ] {
        assert!(ready.contains(key), "ready tree missing {key}: {ready}");
    }
    assert!(ready.contains("Full-Lauf starten"), "{ready}");
    assert!(ready.contains("Backend: lokal"), "{ready}");
    assert!(ready.contains("Noch kein Lauf gestartet"), "{ready}");
    assert!(ready.contains("Phase: ready"), "{ready}");
    assert!(
        !ready.to_ascii_lowercase().contains("kaggle"),
        "Kaggle must not be a visible main path: {ready}"
    );
    assert!(!ready.contains("nav-kaggle"), "{ready}");

    let running = dump_tree("running");
    for key in [
        "state-message",
        "upscaler-progress",
        "progress-label",
        "progress-track",
        "progress-fill",
        "upscaler-step-0",
        "upscaler-step-4",
        "upscaler-cancel-button",
        "upscaler-log-scroll",
        "log-line-0",
    ] {
        assert!(running.contains(key), "running tree missing {key}: {running}");
    }
    assert!(running.contains("Phase: running"), "{running}");
    assert!(running.contains("42 % im Schritt"), "{running}");
    assert!(running.contains("Abbrechen"), "{running}");

    let success = dump_tree("success");
    assert!(success.contains("Phase: success"), "{success}");
    assert!(success.contains("100 %"), "{success}");
    assert!(success.contains("Full-Lauf beendet"), "{success}");
    assert!(success.contains("status-badge-text"), "{success}");

    let error = dump_tree("error");
    assert!(error.contains("Phase: failed"), "{error}");
    assert!(error.contains("Plattenplatz"), "{error}");
    assert!(error.contains("upscaler-resume-button"), "{error}");
    assert!(error.contains("Wiederaufnehmen"), "{error}");
    assert!(error.contains("FEHLER"), "{error}");

    let aborted = dump_tree("aborted");
    assert!(aborted.contains("Phase: aborted"), "{aborted}");
    assert!(aborted.contains("abgebrochen"), "{aborted}");
    assert!(aborted.contains("upscaler-resume-button"), "{aborted}");
    assert!(aborted.contains("Abgebrochen"), "{aborted}");
    assert!(aborted.contains("upscaler-start-button"), "{aborted}");
}

#[test]
fn pipeline_events_are_not_shell_concatenated() {
    let fx = fixture("args-unit", "#!/bin/sh\nexit 0\n");
    let mut request = fx.request.clone();
    request.resume = true;
    let args = request.command_args();
    assert_eq!(args[0], fx.script.to_string_lossy().into_owned());
    let config = request.config_path.to_string_lossy().into_owned();
    let target = request.target_dir.to_string_lossy().into_owned();
    assert!(args.windows(2).any(|pair| pair[0].as_str() == "--config" && pair[1].as_str() == config.as_str()));
    assert!(args.windows(2).any(|pair| pair[0].as_str() == "--target" && pair[1].as_str() == target.as_str()));
    assert!(args.contains(&"--json-events".to_owned()));
    assert!(args.contains(&"--resume".to_owned()));
    assert!(
        !args.iter().any(|arg| arg.contains("--config ") || arg.contains("--target ")),
        "flags and paths must stay separate arguments: {args:?}"
    );
    let _ = fs::remove_dir_all(&fx.root);
}
