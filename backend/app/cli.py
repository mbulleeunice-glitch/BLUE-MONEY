import click

from app.seed import seed_demo_data, seed_reference_data


def register_commands(app):
    @app.cli.command("seed-db")
    @click.option(
        "--demo",
        is_flag=True,
        help="Ajoute les comptes de demonstration et leurs soldes initiaux.",
    )
    def seed_db(demo: bool):
        """Create reference data (roles, currencies, fee rules, limits)."""
        seed_reference_data()
        if demo:
            seed_demo_data()
            click.echo("Donnees de reference et comptes de demonstration crees.")
        else:
            click.echo("Donnees de reference creees.")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Create the demo accounts (idempotent)."""
        seed_demo_data()
        click.echo("Comptes de demonstration disponibles.")
        click.echo("Client 1 : +237650000001 / Secret123!")
        click.echo("Client 2 : +237650000002 / Secret123!")
        click.echo("Agent    : +237650000099 / Agent123!")
        click.echo("Admin    : +237650000000 / Admin123!")
