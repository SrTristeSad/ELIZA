"""Startup entry point, kept outside package to log even import failures."""
import sys
import os
import traceback
import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "studio-startup.log"

class Tee:
    def __init__(self, stream, log):
        self.stream = stream
        self.log = log
    def write(self, text):
        self.log.write(text)
        self.log.flush()
        try:
            self.stream.write(text)
            self.stream.flush()
        except (OSError, UnicodeError):
            pass
        return len(text)
    def flush(self):
        self.log.flush()
        try:
            self.stream.flush()
        except OSError:
            pass
    def isatty(self):
        return False

def main():
    os.chdir(ROOT)
    with LOG.open("a", encoding="utf-8") as log:
        original = (sys.stdout, sys.stderr)
        sys.stdout, sys.stderr = Tee(original[0], log), Tee(original[1], log)
        try:
            print("\n=== ELIZA Studio startup", datetime.datetime.now().isoformat(timespec="seconds"), "===")
            print("Python:", sys.version.split()[0], "|", sys.executable)
            print("Pasta:", ROOT)
            if sys.version_info < (3, 10):
                raise RuntimeError("Python 3.10 ou superior e necessario.")
            from studio.visual.server import main as start
            return start() or 0
        except KeyboardInterrupt:
            print("Encerrado pelo usuario.")
            return 0
        except SystemExit as exc:
            print("Saida do inicializador:", exc.code)
            return exc.code if isinstance(exc.code, int) else 1
        except Exception:
            traceback.print_exc()
            return 1
        finally:
            sys.stdout, sys.stderr = original

if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError:
        traceback.print_exc()
        sys.exit(1)
