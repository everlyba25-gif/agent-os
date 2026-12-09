"""Agent OS command-line interface.

A Hermes-style CLI providing service lifecycle management (start/stop/restart/
status) for the backend API and the Next.js web UI, plus configuration
overrides and management subcommands (profiles, cron, skills, memory, setup).

Usage examples:
    ./agent-os start --port 8050 --provider openrouter --model openrouter/owl-alpha
    ./agent-os stop
    ./agent-os status
    ./agent-os profiles list
    ./agent-os cron create "0 9 * * *" "Daily brief"
    ./agent-os logs --tail 50
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.cli.config import RuntimeConfig
from src.cli import commands


def _build_config(args: argparse.Namespace) -> RuntimeConfig:
    # Only pass network values that were explicitly provided on the CLI;
    # otherwise the dataclass defaults (sourced from .env) apply.
    net = {}
    if args.host is not None:
        net["host"] = args.host
    if args.port is not None:
        net["port"] = args.port
    if args.web_port is not None:
        net["web_port"] = args.web_port
    return RuntimeConfig(
        db_path=args.db_path,
        provider=args.provider,
        model=args.model,
        api_key=args.api_key,
        base_url=args.base_url,
        language=args.language,
        log_level=args.log_level,
        no_web=args.no_web,
        web_only=args.web_only,
        api_only=args.api_only,
        foreground=args.foreground,
        raw=vars(args),
        **net,
    )


def _cmd_service(args: argparse.Namespace) -> None:
    cfg = _build_config(args)
    from src.cli import service

    if args.foreground and args.action in ("start", "restart"):
        # Run backend in foreground (no detach)
        from src.api.main import app
        import uvicorn

        print(f"Running backend in foreground on {cfg.host}:{cfg.port} (Ctrl-C to stop)")
        uvicorn.run(app, host=cfg.host, port=cfg.port, log_level=cfg.log_level)
        return

    mgr = service.ServiceManager(cfg)
    if args.action == "start":
        mgr.start()
    elif args.action == "stop":
        mgr.stop()
    elif args.action == "restart":
        mgr.restart()
    elif args.action == "status":
        mgr.status()
    elif args.action == "config":
        cfg.print_summary()


def _add_service_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--host", default=None, help="API host (default: from .env API_HOST or 127.0.0.1)")
    p.add_argument("--port", "-p", type=int, default=None, help="API port (default: from .env API_PORT)")
    p.add_argument("--web-port", type=int, default=None, help="Web UI port (default: from .env WEB_PORT)")
    p.add_argument("--db-path", default=None, help="SQLite database path override")
    p.add_argument("--provider", default=None, help="LLM provider override")
    p.add_argument("--model", default=None, help="LLM model override")
    p.add_argument("--api-key", default=None, help="LLM API key override")
    p.add_argument("--base-url", default=None, help="LLM base URL override")
    p.add_argument("--language", "-l", choices=["vi", "en"], default=None, help="Display language")
    p.add_argument("--log-level", default="info", choices=["debug", "info", "warning", "error"], help="Log level")
    p.add_argument("--no-web", action="store_true", help="Do not start the web UI")
    p.add_argument("--web-only", action="store_true", help="Start only the web UI")
    p.add_argument("--api-only", action="store_true", help="Start only the API backend")
    p.add_argument("--foreground", "-f", action="store_true", help="Run in foreground (no detach)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-os",
        description="Agent OS CLI — service management & configuration",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # Service lifecycle
    for action in ("start", "stop", "restart", "status", "config"):
        p = sub.add_parser(action, help=f"{action} the Agent OS services")
        p.add_argument("action", nargs="?", default=action, choices=["start", "stop", "restart", "status", "config"])
        _add_service_args(p)
        p.set_defaults(func=_cmd_service)

    # Profiles
    p_profiles = sub.add_parser("profiles", help="Manage agent profiles")
    ppr = p_profiles.add_subparsers(dest="action", required=True)
    ppr.add_parser("list").set_defaults(func=lambda a: commands.profiles_list())
    pc = ppr.add_parser("create", help="Create a profile")
    pc.add_argument("name")
    pc.add_argument("--provider", required=True)
    pc.add_argument("--model", required=True)
    pc.add_argument("--soul", default="")
    pc.add_argument("--color", default="#388bfd")
    pc.set_defaults(func=lambda a: commands.profiles_create(a.name, a.provider, a.model, a.soul, a.color))
    pa = ppr.add_parser("activate")
    pa.add_argument("name")
    pa.set_defaults(func=lambda a: commands.profiles_activate(a.name))
    pd = ppr.add_parser("delete")
    pd.add_argument("name")
    pd.set_defaults(func=lambda a: commands.profiles_delete(a.name))

    # Cron
    p_cron = sub.add_parser("cron", help="Manage cron tasks")
    pcr = p_cron.add_subparsers(dest="action", required=True)
    pcr.add_parser("list").set_defaults(func=lambda a: commands.cron_list())
    pcc = pcr.add_parser("create")
    pcc.add_argument("expression")
    pcc.add_argument("title")
    pcc.add_argument("--description", default="")
    pcc.add_argument("--deliver-to", default="Local")
    pcc.set_defaults(func=lambda a: commands.cron_create(a.expression, a.title, a.description, a.deliver_to))
    pcd = pcr.add_parser("delete")
    pcd.add_argument("id", type=int)
    pcd.set_defaults(func=lambda a: commands.cron_delete(a.id))
    pcr.add_parser("runs").set_defaults(func=lambda a: commands.cron_runs())

    # Skills
    p_skills = sub.add_parser("skills", help="Manage skills")
    psk = p_skills.add_subparsers(dest="action", required=True)
    psk.add_parser("list").set_defaults(func=lambda a: commands.skills_list())
    psk.add_parser("drafts").set_defaults(func=lambda a: commands.skills_drafts())
    psc = psk.add_parser("create")
    psc.add_argument("name")
    psc.add_argument("--content", default="")
    psc.set_defaults(func=lambda a: commands.skills_create(a.name, a.content))
    psd = psk.add_parser("delete")
    psd.add_argument("name")
    psd.set_defaults(func=lambda a: commands.skills_delete(a.name))

    # Memory
    p_mem = sub.add_parser("memory", help="Manage persistent memory")
    pme = p_mem.add_subparsers(dest="action", required=True)
    pm_list = pme.add_parser("list")
    pm_list.add_argument("target", choices=["memory", "user"])
    pm_list.set_defaults(func=lambda a: commands.memory_list(a.target))
    pm_add = pme.add_parser("add")
    pm_add.add_argument("target", choices=["memory", "user"])
    pm_add.add_argument("key")
    pm_add.add_argument("value")
    pm_add.set_defaults(func=lambda a: commands.memory_add(a.target, a.key, a.value))

    # Setup
    sub.add_parser("setup", help="Run interactive setup").set_defaults(func=lambda a: commands.setup())

    # Check skills readiness
    sub.add_parser("checkskills", help="Check all skills for prerequisites and API keys").set_defaults(
        func=lambda a: __import__("src.cli.checkskills", fromlist=["check_all_skills"]).check_all_skills()
    )



    # Logs
    p_logs = sub.add_parser("logs", help="View or follow service logs")
    p_logs.add_argument("--tail", "-n", type=int, default=100, help="Number of lines to show (default: 100)")
    p_logs.add_argument(
        "--component", "-c", choices=["backend", "web", "searxng"], default="backend", help="Service component log to view"
    )
    p_logs.add_argument("--follow", "-f", action="store_true", help="Follow log output in real time (stream logs)")
    p_logs.set_defaults(func=lambda a: commands.logs(a.tail, a.component, a.follow))

    return parser



def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
