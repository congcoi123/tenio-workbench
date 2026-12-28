#!/usr/bin/env python3
"""Build genuine starter ZIPs and verify two headless peers across all five server modes."""
import argparse
import hashlib
import json
import os
import socket
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROBES = ROOT / "scripts/verification"
MODES = ("standalone", "spring-boot", "micronaut", "quarkus", "vertx")
CORE_MODULES = ("tenio-api", "tenio-services", "tenio-transport-spi", "tenio-transport-nio",
                "tenio-transport-websocket", "tenio-http", "tenio-runtime", "tenio-cluster")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--maven-repo", type=Path, required=True, help="existing isolated Maven cache with matching Core, adapters and SDK")
parser.add_argument("--maven", default="mvn.cmd" if os.name == "nt" else "mvn")
parser.add_argument("--node", default="node")
parser.add_argument("--output", type=Path, help="new results directory; default is a unique temporary directory")
parser.add_argument("--core-receipt", type=Path, help="optional passed Core release gate; verify exact JARs before and after")
args = parser.parse_args()
repo = args.maven_repo.resolve(strict=True)
if not repo.is_dir() or repo.is_relative_to(Path.home() / ".m2"):
    parser.error("use an isolated Maven repository outside the usual .m2 directory")
if args.output is None:
    f = Path(tempfile.mkdtemp(prefix="tenio-workbench-live-"))
else:
    f = args.output.resolve()
    f.mkdir(parents=True, exist_ok=False)
java_home = Path(os.environ["JAVA_HOME"])
java = java_home / "bin" / ("java.exe" if os.name == "nt" else "java")
javac = java.with_name("javac.exe" if os.name == "nt" else "javac")
node = args.node
no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
group = repo / "io/github/congcoi123"

def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()

def artifact_hashes():
    pins = {name: "2.0.0" for name in CORE_MODULES}
    pins.update({name: "2.0.0" for name in ("tenio-spring-boot-starter", "tenio-micronaut", "tenio-quarkus", "tenio-vertx")})
    pins["tenio-client"] = "1.0.1"
    return {name: sha256(group / name / version / f"{name}-{version}.jar") for name, version in pins.items()}

before = artifact_hashes()
if args.core_receipt:
    receipt = json.loads(args.core_receipt.read_text(encoding="utf-8"))
    if receipt.get("status") != "passed": raise ValueError("Core receipt did not pass")
    artifacts = next(step["evidence"]["modules"] for step in receipt["steps"] if step["step"] == "reactor-artifacts" and step["status"] == "passed")
    expected = {item["module"]: item["sha256"] for item in artifacts}
    if set(expected) != set(CORE_MODULES) or any(before[name] != digest for name,digest in expected.items()):
        raise ValueError("isolated Core JARs do not match the supplied receipt")
sdk = group / "tenio-client/1.0.1/tenio-client-1.0.1.jar"

def execute(command, cwd, name, timeout=600):
    path = f / name
    with path.open("wb") as log:
        result = subprocess.run(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, timeout=timeout, creationflags=no_window)
    if result.returncode:
        raise RuntimeError(f"{name}: {path.read_text(encoding='utf-8',errors='replace')[-3500:]}")

def mvn(*goals):
    return [args.maven, "-B", "-ntp", f"-Dmaven.repo.local={repo}", "-Dgpg.skip=true", *goals]

def ports():
    with socket.socket() as a,socket.socket() as b:
        a.bind(('127.0.0.1',0));b.bind(('127.0.0.1',0)); return a.getsockname()[1],b.getsockname()[1]

def reachable(port):
    with socket.socket() as s:
        s.settimeout(.3);s.bind(('127.0.0.1',0))
        if s.getsockname()[1]==port:return False
        return s.connect_ex(('127.0.0.1',port))==0

def wait_open(child,pair,log):
    deadline=time.monotonic()+35
    while time.monotonic()<deadline:
        if child.poll() is not None: raise RuntimeError(f'Server exited {child.returncode}: {log.read_text(encoding="utf-8",errors="replace")[-4000:]}')
        if all(reachable(port) for port in pair):return
        time.sleep(.15)
    raise TimeoutError(f'Listeners not ready: {log.read_text(encoding="utf-8",errors="replace")[-4000:]}')

def stop(child):
    if child is None or child.poll() is not None:return
    child.terminate()
    try:child.wait(timeout=5)
    except subprocess.TimeoutExpired:child.kill();child.wait(timeout=5)

def smoke(mode):
    p=f/('grid-studio-'+mode); server=p/'server'; config=p/'config/server.xml'; old=config.read_text(encoding='utf-8'); tcp,web=ports(); config.write_text(old.replace('port="8032"',f'port="{tcp}"').replace('port="8033"',f'port="{web}"'),encoding='utf-8');
    log=f/(mode+'-runtime.log'); dlog=f/(mode+'-desktop.log'); blog=f/(mode+'-browser.log'); ready=f/(mode+'-sdk-ready'); child=None;desktop=None;browser=None
    if mode=='quarkus': cmd=[str(java),'-Dquarkus.http.port=0','-Dquarkus.http.host=127.0.0.1','-jar',str(server/'target/quarkus-app/quarkus-run.jar')]
    else:
        cp=str(server/'target/classes')+os.pathsep+(server/'target/runtime.cp').read_text(encoding='utf-8').strip()
        args=f/(mode+'-launch.args'); args.write_text('-Dserver.port=0\n-cp\n"'+cp.replace('\\','/')+'"\ndev.tenio.studio.verify.server.ServerLauncher\n',encoding='utf-8');cmd=[str(java),'@'+str(args)]
    try:
        with log.open('wb') as l, dlog.open('wb') as d, blog.open('wb') as b:
            child=subprocess.Popen(cmd,cwd=p,stdin=subprocess.PIPE,stdout=l,stderr=subprocess.STDOUT,creationflags=no_window)
            wait_open(child,(tcp,web),log)
            desktop=subprocess.Popen([str(java),'-cp',str(sdk)+os.pathsep+str(f),'WorkbenchDesktopProbe',str(tcp),str(ready)],cwd=f,stdout=d,stderr=subprocess.STDOUT,creationflags=no_window)
            deadline=time.monotonic()+22
            while not ready.exists() and time.monotonic()<deadline and desktop.poll() is None:time.sleep(.1)
            if not ready.exists():raise RuntimeError('SDK not ready: '+dlog.read_text(encoding='utf-8',errors='replace')[-2500:])
            site=f/'grid-studio-standalone/client-web/target/webapp';
            browser=subprocess.Popen([str(node),str(PROBES/'workbench-browser-probe.cjs'),str(site),str(web)],cwd=f,stdout=b,stderr=subprocess.STDOUT,creationflags=no_window)
            br=browser.wait(timeout=25);dr=desktop.wait(timeout=25)
            d.flush();b.flush();dt=dlog.read_text(encoding='utf-8',errors='replace');bt=blog.read_text(encoding='utf-8',errors='replace')
            if br or dr or 'DESKTOP_ZERO_PASS revision=2' not in dt or 'WEB_MESSAGEPACK_PASS revision=2' not in bt:raise RuntimeError(f'Probe failed desktop={dr}, browser={br}:\n{dt}\n{bt}')
            print(f'PASS {mode}: {tcp}/{web} Stream Zero + Message MessagePack, same committed cells/revision=2',flush=True)
    finally:
        stop(browser);stop(desktop);stop(child);config.write_text(old,encoding='utf-8')



summary = {"kind": "workbench-generated-starter-verification", "status": "failed", "coreReceiptMatched": bool(args.core_receipt), "artifactSha256": before, "modes": []}
print(f"Results: {f}", flush=True)
try:
    execute([node, str(ROOT / "scripts/verify-starters.mjs"), str(f)], ROOT, "generator.log")
    for archive in f.glob("*.zip"):
        with zipfile.ZipFile(archive) as zip_file:
            if zip_file.testzip() is not None or any(Path(name).is_absolute() or ".." in Path(name).parts for name in zip_file.namelist()):
                raise ValueError(f"Invalid generated ZIP: {archive.name}")
            if archive.name.startswith("grid-studio-"): zip_file.extractall(f)
    execute([str(javac), "-cp", str(sdk), "-d", str(f), str(PROBES / "WorkbenchDesktopProbe.java")], f, "probe-compile.log")
    for mode in MODES:
        project = f / ("grid-studio-" + mode)
        selection = [] if mode == "standalone" else ["-pl", "server", "-am"]
        execute(mvn("clean", "install", *selection), project, mode + "-build.log")
        if mode != "quarkus":
            execute(mvn("-pl", "server", "dependency:build-classpath", f"-Dmdep.outputFile={project / 'server/target/runtime.cp'}"), project, mode + "-classpath.log")
        if mode == "standalone":
            execute(mvn("-pl", "client-web", "exec:java"), project, "teavm.log")
    for mode in MODES:
        smoke(mode)
        summary["modes"].append({"mode": mode, "status": "passed", "revision": 2, "StreamZero": True, "MessagePack": True})
    if artifact_hashes() != before: raise ValueError("Framework artifacts changed during verification")
    summary["status"] = "passed"
finally:
    (f / "receipt.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
