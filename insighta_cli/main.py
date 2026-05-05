import click
import os
from rich.console import Console
from rich.table import Table
from rich.progress import track
from .auth import handle_login
from .config import clear_credentials
from .api import make_request

console = Console()

@click.group()
def cli():
    """Insighta Labs+ Command Line Interface"""
    pass

# ─── AUTH COMMANDS ───────────────────────────────────────────────

@cli.command()
def login():
    """Authenticate with GitHub using PKCE OAuth."""
    handle_login()

@cli.command()
def logout():
    """Clear local credentials."""
    clear_credentials()
    console.print("[bold green]Logged out successfully.[/bold green]")

@cli.command()
def whoami():
    """Show current user information."""
    with console.status("[cyan]Fetching user profile...[/cyan]"):
        response = make_request('GET', '/auth/me')
        data = response.json().get('data', {})
        
        console.print(f"\n👤 [bold]User:[/bold] @{data.get('username')}")
        console.print(f"📧 [bold]Email:[/bold] {data.get('email')}")
        console.print(f"🛡️  [bold]Role:[/bold] [bold {'green' if data.get('role') == 'admin' else 'yellow'}]{data.get('role').upper()}[/]")
        console.print(f"🕒 [bold]Joined:[/bold] {data.get('created_at')}\n")


# ─── PROFILES COMMAND GROUP ──────────────────────────────────────

@cli.group()
def profiles():
    """Manage and query Insighta Profiles."""
    pass

def draw_profiles_table(profiles_data, meta=None):
    """Helper to draw a Rich table for profile data"""
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("ID", style="dim", width=10)
    table.add_column("Name")
    table.add_column("Gender")
    table.add_column("Age")
    table.add_column("Country")

    for p in profiles_data:
        # Truncate ID for clean display
        short_id = str(p['id'])[:8] + "..."
        table.add_row(short_id, p['name'], p['gender'], str(p['age']), p['country_name'])

    console.print(table)
    if meta:
        console.print(f"[dim]Page {meta.get('page')} of {meta.get('total_pages')} | Total Records: {meta.get('total')}[/dim]")

@profiles.command()
@click.option('--gender', help='Filter by gender (male/female)')
@click.option('--country', help='Filter by 2-letter country code (e.g. NG)')
@click.option('--age-group', help='Filter by age group (child/teenager/adult/senior)')
@click.option('--min-age', type=int, help='Minimum age')
@click.option('--max-age', type=int, help='Maximum age')
@click.option('--sort-by', help='Field to sort by (age/created_at)')
@click.option('--order', default='asc', help='Sort order (asc/desc)')
@click.option('--page', default=1, type=int, help='Page number')
@click.option('--limit', default=10, type=int, help='Results per page')
def list(gender, country, age_group, min_age, max_age, sort_by, order, page, limit):
    """List profiles with advanced filtering."""
    params = {
        'page': page, 'limit': limit, 'order': order
    }
    if gender: params['gender'] = gender
    if country: params['country_id'] = country
    if age_group: params['age_group'] = age_group
    if min_age: params['min_age'] = min_age
    if max_age: params['max_age'] = max_age
    if sort_by: params['sort_by'] = sort_by

    with console.status("[cyan]Fetching profiles...[/cyan]"):
        response = make_request('GET', '/api/profiles', params=params)
        json_data = response.json()
        draw_profiles_table(json_data['data'], json_data)

@profiles.command()
@click.argument('query')
def search(query):
    """Search using natural language (e.g. "young males from nigeria")"""
    with console.status(f"[cyan]Parsing query: '{query}'...[/cyan]"):
        response = make_request('GET', '/api/profiles/search', params={'q': query})
        json_data = response.json()
        
        console.print(f"\n[bold green]NLP Match Success![/bold green] Found {json_data.get('total')} results.")
        draw_profiles_table(json_data['data'], json_data)

@profiles.command()
@click.option('--name', required=True, help='Full name of the person')
def create(name):
    """Create a new profile (ADMIN ONLY)."""
    with console.status(f"[cyan]Analyzing demographics for '{name}' via external APIs...[/cyan]"):
        response = make_request('POST', '/api/profiles', data={'name': name})
        data = response.json().get('data', {})
        
        console.print("\n[bold green]✔ Profile Created Successfully![/bold green]")
        console.print(f"Name: {data.get('name')}")
        console.print(f"Gender: {data.get('gender')} ({data.get('gender_probability')} confidence)")
        console.print(f"Age: {data.get('age')} ({data.get('age_group')})")
        console.print(f"Country: {data.get('country_name')}\n")

@profiles.command()
@click.option('--gender', help='Filter by gender')
@click.option('--country', help='Filter by country code')
def export(gender, country):
    """Export filtered profiles to a CSV file."""
    params = {'format': 'csv'}
    if gender: params['gender'] = gender
    if country: params['country_id'] = country

    with console.status("[cyan]Generating CSV export...[/cyan]"):
        response = make_request('GET', '/api/profiles/export', params=params, stream=True)
        
        # Get filename from headers or default to export.csv
        content_disposition = response.headers.get('Content-Disposition', '')
        filename = "export.csv"
        if 'filename=' in content_disposition:
            filename = content_disposition.split('filename=')[1].strip('"')
            
        file_path = os.path.join(os.getcwd(), filename)
        
        with open(file_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                
        console.print(f"[bold green]✔ Data successfully exported to {file_path}[/bold green]")


if __name__ == '__main__':
    cli()