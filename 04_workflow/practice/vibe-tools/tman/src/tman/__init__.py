"""tman entry point. Importing the package never loads UI or configuration."""


def main() -> None:
    from .cli import main as cli_main

    raise SystemExit(cli_main())
