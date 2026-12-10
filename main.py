"""AIM Run 2 command line. Subcommands are added in later milestones."""

import argparse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="main.py", description="AIM Run 2 design tools")
    sub = parser.add_subparsers(dest="command")
    v = sub.add_parser("view", help="open a GDS in KLayout with layers and full hierarchy")
    v.add_argument("gds")
    v.add_argument(
        "--drc", action="store_true", help="run the official deck first and open its markers"
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "view":
        from aim_run2_pdk.viewer import view

        try:
            view(args.gds, drc=args.drc)
        except (FileNotFoundError, RuntimeError) as e:
            raise SystemExit(f"error: {e}") from e


if __name__ == "__main__":
    main()
