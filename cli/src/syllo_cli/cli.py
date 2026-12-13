import typer

app = typer.Typer()

@app.callback()
def main():
    """Journal your work, then draft posts from it."""

@app.command()
def hello():
    """Temporary command to check the setup works"""
    typer.echo("syllo version 1 works")