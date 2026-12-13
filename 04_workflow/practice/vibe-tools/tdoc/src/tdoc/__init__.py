"""tdoc — persistent local Markdown retrieval."""
__version__ = "0.1.0"


def main(argv=None):
    from .cli import main as cli_main
    return cli_main(argv)
