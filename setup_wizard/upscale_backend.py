"""Pick where the object upscale runs.

The upscale code itself stays in :mod:`setup_wizard.alpha_bleed`. This module
only moves the same call to a local worker pool or to a Kaggle GPU, and returns
the same stats dictionary for both. Credentials are read from the environment
only; nothing here writes a key to disk or to a log.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL_NAME = "RealESRGAN_x4plus_anime_6B"
KAGGLE_API = "https://www.kaggle.com/api/v1"


def default_model_path():
    return os.path.join(ROOT, "models", MODEL_NAME + ".pth")


def backend_settings(cfg=None):
    """Return (backend, kaggle dict) from a config, defaulting to local."""
    if cfg is None:
        from setup_wizard import config
        cfg = config.load()
    upscale = cfg.get("upscale", {})
    backend = upscale.get("backend", "local") or "local"
    kaggle = {
        "dataset_slug": "",
        "kernel_slug": "",
        "accelerator": "NvidiaTeslaT4",
        "timeout_min": 60,
    }
    kaggle.update(upscale.get("kaggle", {}) or {})
    return backend, kaggle


def upscale_dir(src_dir, dst_dir, model_path, workers=2, reference_dir=None,
                alpha_interp="bilinear", backend=None, kaggle=None,
                progress=None, keyfill=True, key_distance=20,
                key_transparent=True):
    """Upscale every PNG in ``src_dir`` into ``dst_dir``.

    ``backend`` and ``kaggle`` default to the values in ``config.yaml``. The
    function returns the alpha_bleed stats for local runs, extended with the
    backend name and, for Kaggle, the remote stats and the measured wall time.
    ``keyfill``, ``key_distance`` and ``key_transparent`` are forwarded to the
    local worker only; the Kaggle kernel runs the plain bleed.
    """
    backend = backend or backend_settings()[0]
    if backend == "local":
        return _upscale_local(src_dir, dst_dir, model_path, workers,
                              reference_dir, alpha_interp, progress,
                              keyfill, key_distance, key_transparent)
    if backend == "kaggle":
        settings = dict(backend_settings()[1] if kaggle is None else kaggle)
        return _upscale_kaggle(src_dir, dst_dir, model_path, workers,
                               reference_dir, alpha_interp, settings, progress)
    raise ValueError("unknown upscale backend %r (expected local or kaggle)"
                     % backend)


def _upscale_local(src_dir, dst_dir, model_path, workers, reference_dir,
                   alpha_interp, progress, keyfill=True, key_distance=20,
                   key_transparent=True):
    if not os.path.isfile(model_path):
        raise FileNotFoundError("model weights not found: " + model_path)
    if not os.path.isdir(src_dir):
        raise FileNotFoundError("source directory not found: " + src_dir)
    os.environ["COMI_MODEL_PATH"] = os.path.abspath(model_path)
    from setup_wizard import alpha_bleed
    reference = reference_dir if reference_dir and os.path.isdir(reference_dir) else src_dir
    stats = alpha_bleed.upscale_objects(
        src_dir, reference, dst_dir, alpha_interp=alpha_interp,
        workers=workers, progress=progress,
        keyfill=keyfill, key_distance=key_distance,
        key_transparent=key_transparent)
    stats["backend"] = "local"
    stats["model_path"] = os.path.abspath(model_path)
    return stats


def _kaggle_env(owner, tmpdir=None):
    env = dict(os.environ)
    key = env.get("KAGGLE_KEY")
    if key:
        env["KAGGLE_API_TOKEN"] = key
        env["KAGGLE_KEY"] = key
    env.setdefault("KAGGLE_USERNAME", owner)
    if tmpdir:
        os.makedirs(tmpdir, mode=0o700, exist_ok=True)
        os.chmod(tmpdir, 0o700)
        env["TMPDIR"] = tmpdir
        env["TEMP"] = tmpdir
        env["TMP"] = tmpdir
    return env


def _run_cli(args, owner, timeout=900, tmpdir=None):
    exe = shutil.which("kaggle")
    if not exe:
        raise RuntimeError("kaggle CLI not found on PATH; install it with pip install kaggle")
    proc = subprocess.run([exe] + args, capture_output=True, text=True,
                          timeout=timeout, env=_kaggle_env(owner, tmpdir))
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if proc.returncode != 0:
        raise RuntimeError("kaggle %s failed (exit %d): %s %s"
                           % (args[0], proc.returncode, out[-1200:], err[-1200:]))
    return out


def _split_slug(slug, what):
    if not slug or "/" not in slug:
        raise ValueError("%s must be owner/name, got %r" % (what, slug))
    owner, name = slug.split("/", 1)
    if not owner or not name:
        raise ValueError("%s must be owner/name, got %r" % (what, slug))
    return owner, name


def _kaggle_get(path, key):
    req = urllib.request.Request(KAGGLE_API + path,
                                 headers={"Authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode("utf-8", "replace")
            return resp.status, body
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


def _dataset_exists(dataset_slug, key):
    status, body = _kaggle_get("/datasets/view/" + dataset_slug, key)
    if status == 200:
        return True
    if status in (403, 404):
        return False
    raise RuntimeError("dataset lookup for %s returned HTTP %d: %s"
                       % (dataset_slug, status, body[-1200:]))


def _png_names(src_dir):
    return sorted(n for n in os.listdir(src_dir) if n.endswith(".png"))


def _write_zip(src_dir, zip_path, names=None, prefix=""):
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in (names or _png_names(src_dir)):
            zf.write(os.path.join(src_dir, name), prefix + name)


def _write_code_zip(zip_path):
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        wizard = os.path.join(ROOT, "setup_wizard")
        for name in sorted(os.listdir(wizard)):
            if name.endswith(".py"):
                zf.write(os.path.join(wizard, name), "setup_wizard/" + name)
        scripts = os.path.join(ROOT, "scripts")
        for name in ("upscale_esrgan.py", "mask_detect.py"):
            path = os.path.join(scripts, name)
            if os.path.isfile(path):
                zf.write(path, "scripts/" + name)


def _kernel_script(dataset_name, model_name, workers, has_reference):
    reference = ('os.path.join(CODE_ROOT, "reference")' if has_reference else
                 'os.path.join(CODE_ROOT, "source")')
    return '''import json
import os
import sys
import zipfile

DATA = "/kaggle/input/%s"
BASE = "/kaggle/working/input"
if not os.path.isdir(DATA):
    for root, dirs, files in os.walk("/kaggle/input"):
        if ("code" in dirs and "source" in dirs) or "code.zip" in files:
            DATA = root
            break
print("DATA", DATA)
CODE_ROOT = DATA
if not os.path.isdir(os.path.join(DATA, "code")):
    os.makedirs(BASE, exist_ok=True)
    for archive, target in (("source.zip", "source"), ("reference.zip", "reference"),
                            ("code.zip", "code")):
        path = os.path.join(DATA, archive)
        if not os.path.isfile(path):
            continue
        dest = os.path.join(BASE, target)
        os.makedirs(dest, exist_ok=True)
        with zipfile.ZipFile(path) as zf:
            zf.extractall(dest)
    CODE_ROOT = BASE
sys.path.insert(0, os.path.join(CODE_ROOT, "code"))
os.environ["COMI_MODEL_PATH"] = os.path.join(DATA, "%s")

from setup_wizard.upscale_backend import upscale_dir

stats = upscale_dir(
    os.path.join(CODE_ROOT, "source"),
    "/kaggle/working",
    os.environ["COMI_MODEL_PATH"],
    workers=%d,
    reference_dir=%s,
    backend="local",
)
with open("/kaggle/working/stats.json", "w") as fh:
    json.dump(stats, fh, indent=2)
print(json.dumps(stats, indent=2))
''' % (dataset_name, model_name, workers, reference)


def _prepare_workspace(src_dir, reference_dir, model_path, dataset_slug,
                       kernel_slug, workers):
    owner, dataset_name = _split_slug(dataset_slug, "dataset_slug")
    kernel_owner, kernel_name = _split_slug(kernel_slug, "kernel_slug")
    if owner != kernel_owner:
        raise ValueError("dataset and kernel must belong to the same owner")
    work = tempfile.mkdtemp(prefix="comi-kaggle-")
    dataset_dir = os.path.join(work, "dataset")
    kernel_dir = os.path.join(work, "kernel")
    os.makedirs(dataset_dir, exist_ok=True)
    os.makedirs(kernel_dir, exist_ok=True)

    names = _png_names(src_dir)
    has_reference = bool(reference_dir and os.path.isdir(reference_dir))
    _write_zip(src_dir, os.path.join(dataset_dir, "source.zip"), names)
    if has_reference:
        _write_zip(reference_dir, os.path.join(dataset_dir, "reference.zip"),
                   [n for n in names if os.path.isfile(os.path.join(reference_dir, n))])
    shutil.copy2(model_path, os.path.join(dataset_dir, os.path.basename(model_path)))
    _write_code_zip(os.path.join(dataset_dir, "code.zip"))

    with open(os.path.join(dataset_dir, "dataset-metadata.json"), "w") as fh:
        json.dump({
            "title": dataset_name.replace("-", " ").title(),
            "id": dataset_slug,
            "licenses": [{"name": "other"}],
        }, fh, indent=2)

    script = _kernel_script(dataset_name, os.path.basename(model_path),
                            workers, has_reference)
    with open(os.path.join(kernel_dir, "run_upscale.py"), "w") as fh:
        fh.write(script)
    with open(os.path.join(kernel_dir, "kernel-metadata.json"), "w") as fh:
        json.dump({
            "id": kernel_slug,
            "title": kernel_name.replace("-", " ").title(),
            "code_file": "run_upscale.py",
            "language": "python",
            "kernel_type": "script",
            "is_private": True,
            "enable_gpu": True,
            "enable_internet": False,
            "dataset_sources": [dataset_slug],
            "competition_sources": [],
            "kernel_sources": [],
        }, fh, indent=2)
    return owner, work, dataset_dir, kernel_dir, names


def _push_dataset(owner, dataset_dir, dataset_slug, key, tmpdir):
    exists = _dataset_exists(dataset_slug, key)
    if exists:
        try:
            out = _run_cli(["datasets", "version", "-p", dataset_dir, "-q",
                            "-m", "comi-upscale input snapshot"], owner,
                           tmpdir=tmpdir)
        except RuntimeError as exc:
            text = str(exc).lower()
            if any(word in text for word in
                   ("no changes", "already up-to-date", "already up to date",
                    "nothing new")):
                return "dataset version unchanged"
            raise
    else:
        out = _run_cli(["datasets", "create", "-p", dataset_dir, "-q"], owner,
                       tmpdir=tmpdir)
    return out


def _kernel_status(kernel_slug, key):
    owner, name = _split_slug(kernel_slug, "kernel_slug")
    path = ("/kernels/status?userName=%s&kernelSlug=%s"
            % (urllib.parse.quote(owner), urllib.parse.quote(name)))
    status, body = _kaggle_get(path, key)
    if status != 200:
        raise RuntimeError("kernel status for %s returned HTTP %d: %s"
                           % (kernel_slug, status, body[-1200:]))
    try:
        data = json.loads(body)
    except ValueError:
        data = {"status": "", "failureMessage": body}
    return data.get("status", ""), data.get("failureMessage", "")


def _wait_for_kernel(kernel_slug, key, timeout_min, progress):
    deadline = time.time() + timeout_min * 60 + 120
    terminal_ok = {"complete"}
    terminal_bad = {"error", "failed", "cancelled", "canceled"}
    last = None
    while time.time() < deadline:
        status, message = _kernel_status(kernel_slug, key)
        last = (status, message)
        if progress:
            progress(status, message)
        if status in terminal_ok:
            return time.time()
        if status in terminal_bad:
            raise RuntimeError(
                "Kaggle kernel %s ended with status %r (HTTP 200): %s"
                % (kernel_slug, status, message or "no failure message"))
        time.sleep(20)
    raise RuntimeError(
        "Kaggle kernel %s did not finish within %d min, last status %r (HTTP 200)"
        % (kernel_slug, timeout_min, last[0] if last else "unknown"))


def _upscale_kaggle(src_dir, dst_dir, model_path, workers, reference_dir,
                    alpha_interp, settings, progress):
    key = os.environ.get("KAGGLE_KEY")
    if not key:
        raise RuntimeError("KAGGLE_KEY is not set; cannot use the kaggle backend")
    if not os.path.isfile(model_path):
        raise FileNotFoundError("model weights not found: " + model_path)
    if not os.path.isdir(src_dir):
        raise FileNotFoundError("source directory not found: " + src_dir)
    dataset_slug = settings.get("dataset_slug", "")
    kernel_slug = settings.get("kernel_slug", "")
    accelerator = settings.get("accelerator", "NvidiaTeslaT4")
    timeout_min = int(settings.get("timeout_min", 60))

    started = time.time()
    owner, work, dataset_dir, kernel_dir, names = _prepare_workspace(
        src_dir, reference_dir, model_path, dataset_slug, kernel_slug, workers)
    cli_tmp = tempfile.mkdtemp(prefix="comi-kaggle-cli-",
                               dir="/tmp" if os.path.isdir("/tmp") else None)
    os.chmod(cli_tmp, 0o700)
    try:
        dataset_out = _push_dataset(owner, dataset_dir, dataset_slug, key, cli_tmp)
        push = _run_cli(["kernels", "push", "-p", kernel_dir,
                         "--timeout", str(timeout_min * 60),
                         "--accelerator", accelerator], owner, tmpdir=cli_tmp)
        try:
            _wait_for_kernel(kernel_slug, key, timeout_min, progress)
        except RuntimeError as exc:
            try:
                logs = _run_cli(["kernels", "logs", kernel_slug], owner,
                                tmpdir=cli_tmp)
            except Exception as log_exc:
                logs = "logs unavailable: %s" % log_exc
            raise RuntimeError("%s\nKaggle logs:\n%s" % (exc, logs[-4000:]))
        out_dir = os.path.join(work, "output")
        os.makedirs(out_dir, exist_ok=True)
        _run_cli(["kernels", "output", kernel_slug, "-p", out_dir, "-o", "-q"],
                 owner, tmpdir=cli_tmp)
        remote_stats = {}
        stats_path = os.path.join(out_dir, "stats.json")
        if os.path.isfile(stats_path):
            with open(stats_path) as fh:
                remote_stats = json.load(fh)
        os.makedirs(dst_dir, exist_ok=True)
        received = []
        for name in sorted(os.listdir(out_dir)):
            if name.endswith(".png"):
                shutil.copy2(os.path.join(out_dir, name),
                             os.path.join(dst_dir, name))
                received.append(name)
        missing = sorted(set(names) - set(received))
        if missing:
            raise RuntimeError(
                "Kaggle returned %d of %d PNGs, missing: %s"
                % (len(received), len(names), ", ".join(missing[:10])))
        stats = dict(remote_stats)
        stats.update({
            "backend": "kaggle",
            "model_path": os.path.abspath(model_path),
            "dataset_slug": dataset_slug,
            "kernel_slug": kernel_slug,
            "accelerator": accelerator,
            "files": len(names),
            "received": len(received),
            "seconds": time.time() - started,
            "push": push[-500:],
            "dataset_push": dataset_out[-500:],
        })
        return stats
    finally:
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(cli_tmp, ignore_errors=True)
