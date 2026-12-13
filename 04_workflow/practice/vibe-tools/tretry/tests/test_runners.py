import sys

from tretry.runners import command


def test_command_ok_and_failure():
    ok = command([sys.executable, "-c", "print('hello')"])
    assert ok.ok and ok.output == "hello\n"
    failed = command([sys.executable, "-c", "raise SystemExit(7)"])
    assert not failed.ok and failed.retryable and failed.error == "exit 7"


def test_command_timeout_and_missing():
    timeout = command([sys.executable, "-c", "import time; time.sleep(5)"], 0.3)
    assert not timeout.ok and timeout.retryable and "timeout 0.3s" in timeout.error
    missing = command(["no-such-cmd-xyz"])
    assert not missing.ok and not missing.retryable
