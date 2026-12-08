"""AIM Run 2 command line. Subcommands are added in later milestones."""

import argparse


def build_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(prog="main.py", description="AIM Run 2 design tools")


def main() -> None:
    build_parser().parse_args()


if __name__ == "__main__":
    main()
