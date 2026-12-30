from __future__ import annotations

import typer

from app.db.session import SessionLocal
from app.seed import seed_all

app = typer.Typer(help="FalaPraMim API CLI")


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is None:
        seed_db()


@app.command("seed-db")
def seed_db() -> None:
    """Seed the database with initial data."""
    with SessionLocal() as db:
        seed_all(db)
    typer.echo("Seed completed.")


if __name__ == "__main__":
    app()
