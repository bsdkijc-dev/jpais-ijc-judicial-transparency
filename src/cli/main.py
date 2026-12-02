"""Command-line interface for JPAIS-IJC Judicial Transparency."""

import json
import click

from src.catalogue.manager import list_public_catalogue
from src.core.config import PACKAGE_ROOT
from src.dashboard.data_service import get_overview_metrics
from src.database.connection import get_connection, initialise_database
from src.exports.engine import export_publication


DEFAULT_DB = PACKAGE_ROOT / "database" / "transparency.db"


@click.group()
def cli() -> None:
    """JPAIS-IJC Judicial Transparency CLI."""


@cli.command("init-db")
@click.option("--db-path", default=str(DEFAULT_DB), show_default=True)
def init_db_cmd(db_path: str) -> None:
    """Initialise the SQLite transparency database."""
    initialise_database(db_path)
    click.echo(f"Database initialised at {db_path}")


@cli.command("overview")
@click.option("--db-path", default=str(DEFAULT_DB), show_default=True)
def overview_cmd(db_path: str) -> None:
    """Print approved public overview metrics."""
    with get_connection(db_path) as conn:
        metrics = get_overview_metrics(conn)
    click.echo(json.dumps(metrics, indent=2))


@cli.command("catalogue")
@click.option("--db-path", default=str(DEFAULT_DB), show_default=True)
def catalogue_cmd(db_path: str) -> None:
    """List approved public catalogue items."""
    with get_connection(db_path) as conn:
        items = list_public_catalogue(conn)
    click.echo(json.dumps(items, indent=2))


@cli.command("export")
@click.argument("publication_id")
@click.option("--format", "fmt", default="JSON", show_default=True)
@click.option("--out-dir", default=str(PACKAGE_ROOT / "exports_out"), show_default=True)
@click.option("--licence", default="UNSPECIFIED_PENDING_VERIFICATION", show_default=True)
@click.option("--db-path", default=str(DEFAULT_DB), show_default=True)
def export_cmd(publication_id: str, fmt: str, out_dir: str, licence: str, db_path: str) -> None:
    """Export an approved public publication."""
    with get_connection(db_path) as conn:
        path = export_publication(conn, publication_id, fmt, out_dir, licence_status=licence)
    click.echo(f"Exported to {path}")


if __name__ == "__main__":
    cli()
