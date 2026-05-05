import os
import requests
from rich.console import Console
from dotenv import load_dotenv
from .config import load_credentials, clear_credentials

load_dotenv()
console = Console()
BACKEND_URL = os.environ.get('BACKEND_URL', 'http://127.0.0.1:8000')

def get_auth_headers():
    """Reads the token from ~/.insighta/credentials.json and formats headers."""
    creds = load_credentials()
    if not creds:
        console.print("[bold red]Error: You are not logged in. Run 'insighta login' first.[/bold red]")
        exit(1)
    
    return {
        'Authorization': f"Bearer {creds['access_token']}",
        'X-API-Version': '1'
    }

def make_request(method, endpoint, params=None, data=None, stream=False):
    """Centralized function to make API requests with automatic headers."""
    url = f"{BACKEND_URL}{endpoint}"
    headers = get_auth_headers()
    
    try:
        response = requests.request(method, url, headers=headers, params=params, json=data, stream=stream)
        
        # Handle Expired Token
        if response.status_code == 401:
            console.print("[bold red]Session expired. Please run 'insighta login' again.[/bold red]")
            clear_credentials()
            exit(1)
            
        # Handle Version/Input Errors
        if response.status_code in [400, 422]:
            error_data = response.json()
            console.print(f"[bold red]Error:[/bold red] {error_data.get('message', 'Invalid request')}")
            exit(1)
            
        # Handle Permissions Errors
        if response.status_code == 403:
            console.print("[bold red]Error: You do not have permission to perform this action (Admin role required).[/bold red]")
            exit(1)
            
        response.raise_for_status()
        return response
        
    except requests.exceptions.ConnectionError:
        console.print("[bold red]Failed to connect to the backend. Is your Django server running?[/bold red]")
        exit(1)