"""Local supervisor for the kiosk backend and an optional local Ollama process."""

import argparse
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

from apps.backend.server import Config
from scripts.check_m1_artifacts import ROOT, read_json


class Service:
    def __init__(self, name, argv, *, env=None):
        self.name = name
        self.argv = argv
        self.env = env
        self.process = None
        self.failures = 0
        self.started = 0

    def start(self):
        self.process = subprocess.Popen(self.argv, cwd=ROOT, env=self.env,
                                        stdin=subprocess.DEVNULL)
        self.started = time.monotonic()
        print(f"{self.name}: iniciado (PID {self.process.pid})", flush=True)

    def check(self):
        code = self.process.poll()
        if code is None:
            return
        if time.monotonic() - self.started >= 60:
            self.failures = 0
        self.failures += 1
        if self.failures > 3:
            raise RuntimeError(f"{self.name}: demasiadas salidas consecutivas (última: {code})")
        print(f"{self.name}: salió con {code}; reiniciando", flush=True)
        self.start()

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()


def unused(port):
    with socket.socket() as sock:
        sock.settimeout(1)
        return sock.connect_ex(("127.0.0.1", port)) != 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--start-ollama", action="store_true")
    args = parser.parse_args()
    services = []
    try:
        config_path = args.config.resolve() if args.config else None
        config = Config(**read_json(config_path)) if config_path else Config()
        if not unused(config.listen_port):
            raise ValueError("El puerto local del kiosco ya está en uso.")
        if args.start_ollama:
            if config.ollama_url != "http://127.0.0.1:11434" or not unused(11434):
                raise ValueError("Para supervisar Ollama, configura 127.0.0.1:11434 y libera ese puerto.")
            ollama = shutil.which("ollama")
            if not ollama:
                raise ValueError("Instala primero la versión documentada de Ollama.")
            environment = os.environ | {"OLLAMA_HOST": "127.0.0.1:11434", "OLLAMA_NO_CLOUD": "1"}
            services.append(Service("Ollama", [ollama, "serve"], env=environment))
        command = [sys.executable, "-m", "apps.backend.server"]
        if config_path:
            command += ["--config", str(config_path)]
        services.append(Service("Backend", command))
        for service in services:
            service.start()
        while True:
            time.sleep(2)
            for service in services:
                service.check()
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError, RuntimeError, TypeError) as exc:
        print(f"Arranque del kiosco: {exc}", file=sys.stderr)
        return 1
    finally:
        for service in reversed(services):
            service.stop()


if __name__ == "__main__":
    raise SystemExit(main())
