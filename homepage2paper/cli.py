"""CLI for homepage2paper."""

import typer
from pathlib import Path

from .config import Config
from .pipeline import run_pipeline

app = typer.Typer(help="Extract and download paper PDFs from author homepages")


@app.command()
def run(
    url: str = typer.Option(..., "--url", "-u", help="Author homepage URL"),
    out: Path = typer.Option(Path("downloads"), "--out", "-o", help="Output directory"),
    no_sub_pages: bool = typer.Option(
        False, "--no-sub-pages", help="Disable crawling publication sub-pages"
    ),
    max_sub_pages: int = typer.Option(
        20, "--max-sub-pages", help="Max sub-pages to crawl (default 20)"
    ),
    max_crawl_depth: int = typer.Option(
        2, "--max-crawl-depth", help="Max crawl depth from main page (default 2)"
    ),
) -> None:
    """Fetch homepage, extract papers, download PDFs."""
    config = Config.from_env()
    config.follow_sub_pages = not no_sub_pages
    config.max_sub_pages = max_sub_pages
    config.max_crawl_depth = max_crawl_depth
    run_pipeline(url=url, out_dir=out, config=config)


@app.command()
def version() -> None:
    """Show version."""
    from . import __version__
    typer.echo(__version__)


if __name__ == "__main__":
    app()
