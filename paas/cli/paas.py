
import argparse
import sys

from . import commands


def build_parser():
    parser = argparse.ArgumentParser(
        prog="paas",
        description="CLI untuk mengelola aplikasi PaaS.",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    deploy = subparsers.add_parser("deploy")
    deploy.add_argument("app")
    deploy.add_argument("image")

    scale = subparsers.add_parser("scale")
    scale.add_argument("app")
    scale.add_argument("count", type=int)

    logs = subparsers.add_parser("logs")
    logs.add_argument("app")
    logs.add_argument("--tail", type=int, default=100)

    env = subparsers.add_parser("env")
    env.add_argument("app")
    env.add_argument("assignments", nargs="+")

    delete = subparsers.add_parser("delete")
    delete.add_argument("app")

    subparsers.add_parser("list")

    url = subparsers.add_parser("url")
    url.add_argument("app")

    image = subparsers.add_parser("image")
    image.add_argument("app")

    heal = subparsers.add_parser("heal")
    heal.add_argument("app")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.command == "deploy":
            commands.command_deploy(args.app, args.image)

        elif args.command == "scale":
            commands.command_scale(args.app, args.count)

        elif args.command == "logs":
            commands.command_logs(args.app, args.tail)

        elif args.command == "env":
            commands.command_env(args.app, args.assignments)

        elif args.command == "delete":
            commands.command_delete(args.app)

        elif args.command == "list":
            commands.command_list()

        elif args.command == "url":
            commands.command_url(args.app)

        elif args.command == "image":
            commands.command_image(args.app)

        elif args.command == "heal":
            commands.command_heal(args.app)

    except (RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
