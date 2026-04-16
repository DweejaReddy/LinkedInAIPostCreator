from contextlib import contextmanager

from linkagent.cli import build_parser, main


def test_cli_exposes_run_once_command():
    parser = build_parser()
    args = parser.parse_args(["run-once"])
    assert args.command == "run-once"


def test_main_accepts_run_once_command():
    calls = []

    @contextmanager
    def fake_session_factory():
        yield object()

    class FakeRuntime:
        def __init__(self):
            self.session_factory = fake_session_factory
            self.services = object()

    class FakeOrchestrator:
        def __init__(self, services, session):
            self.services = services
            self.session = session

        def run_once(self):
            calls.append("run_once")
            return object()

    monkeypatch = __import__("pytest").MonkeyPatch()
    monkeypatch.setattr("linkagent.cli.Settings", lambda: object())
    monkeypatch.setattr("linkagent.cli.build_runtime", lambda settings: FakeRuntime())
    monkeypatch.setattr("linkagent.cli.Orchestrator", FakeOrchestrator)
    try:
        assert main(["run-once"]) == 0
        assert calls == ["run_once"]
    finally:
        monkeypatch.undo()


def test_main_dispatches_run_once(monkeypatch):
    calls = []

    @contextmanager
    def fake_session_factory():
        yield object()

    class FakeRuntime:
        def __init__(self):
            self.session_factory = fake_session_factory
            self.services = object()

    class FakeOrchestrator:
        def __init__(self, services, session):
            self.services = services
            self.session = session

        def run_once(self):
            calls.append("run_once")
            return object()

    monkeypatch.setattr("linkagent.cli.Settings", lambda: object())
    monkeypatch.setattr("linkagent.cli.build_runtime", lambda settings: FakeRuntime())
    monkeypatch.setattr("linkagent.cli.Orchestrator", FakeOrchestrator)

    assert main(["run-once"]) == 0
    assert calls == ["run_once"]
