import os
import base64
import hashlib
import secrets
import webbrowser
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
import requests
from rich.console import Console
from dotenv import load_dotenv
from .config import save_credentials

load_dotenv()
console = Console()

CLIENT_ID = os.environ.get('GITHUB_CLI_CLIENT_ID')
BACKEND_URL = os.environ.get('BACKEND_URL', 'http://127.0.0.1:8000')

class OAuthCallbackHandler(BaseHTTPRequestHandler):
    """Temporary local server to catch the redirect from GitHub"""
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        
        self.server.auth_code = qs.get('code', [None])[0]
        self.server.returned_state = qs.get('state', [None])[0]
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(b"<html><body><h1>Authentication successful!</h1><p>You can close this tab and return to your terminal.</p></body></html>")
        
    def log_message(self, format, *args):
        pass

def handle_login():
    if not CLIENT_ID:
        console.print("[bold red]Error:[/bold red] GITHUB_CLI_CLIENT_ID not found in .env")
        return

    state = secrets.token_urlsafe(16)
    verifier = base64.urlsafe_b64encode(os.urandom(32)).decode('utf-8').rstrip('=')
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode('utf-8')).digest()).decode('utf-8').rstrip('=')

    github_url = (
        f"https://github.com/login/oauth/authorize"
        f"?client_id={CLIENT_ID}"
        f"&redirect_uri=http://localhost:8888/callback"
        f"&scope=user:email"
        f"&state={state}"
        f"&code_challenge={challenge}"
        f"&code_challenge_method=S256"
    )
    
    console.print("[bold cyan]Opening browser for GitHub Authentication...[/bold cyan]")
    webbrowser.open(github_url)

    server = HTTPServer(('localhost', 8888), OAuthCallbackHandler)
    server.auth_code = None
    server.returned_state = None
    server.handle_request() 

    if server.returned_state != state:
        console.print("[bold red]Security Error:[/bold red] State validation failed!")
        return
        
    if not server.auth_code:
        console.print("[bold red]Error:[/bold red] No authorization code received.")
        return

    with console.status("[bold yellow]Exchanging code for secure tokens...[/bold yellow]"):
        try:
            response = requests.get(f"{BACKEND_URL}/auth/github/callback", params={
                'code': server.auth_code,
                'state': server.returned_state,
                'code_verifier': verifier,
                'client_type': 'cli'
                })
            response.raise_for_status()
            data = response.json()
            
            save_credentials({
                'access_token': data['access_token'],
                'refresh_token': data['refresh_token']
            })
            console.print(f"[bold green]\u2714 Logged in successfully as @{data['user']['username']}[/bold green]")
            
        except requests.exceptions.RequestException:
            console.print("[bold red]Failed to communicate with backend. Is Django running?[/bold red]")