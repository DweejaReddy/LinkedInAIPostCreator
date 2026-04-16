import argparse

from linkagent.config import Settings
from linkagent.orchestrator import Orchestrator
from linkagent.runtime import build_runtime


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="linkagent")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("run-once")
    subparsers.add_parser("process-approvals")
    subparsers.add_parser("publish-approved")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = Settings()
    runtime = build_runtime(settings)

    with runtime.session_factory() as session:
        orchestrator = Orchestrator(runtime.services, session)
        if args.command == "run-once":
            orchestrator.run_once()
        elif args.command == "process-approvals":
            orchestrator.process_approvals()
        elif args.command == "publish-approved":
            orchestrator.publish_approved()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
