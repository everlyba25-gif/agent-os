import os
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.panel import Panel

console = Console()

def run_setup():
    console.print(Panel.fit("[bold cyan]Agent-First AI OS Setup[/bold cyan]\nLet's configure your environment."))
    
    env_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
    
    # Read existing or set defaults
    defaults = {
        "LLM_PROVIDER_NAME": "OpenAI",
        "LLM_BASE_URL": "https://api.openai.com/v1",
        "LLM_MODEL": "gpt-4-turbo",
        "LLM_API_KEY": "",
        "LANGUAGE": "vi",
        "DB_PATH": "./memory.db",
        "API_HOST": "127.0.0.1",
        "API_PORT": "8000",
        "WEB_PORT": "3000",
        "TELEGRAM_BOT_TOKEN": "",
        "TELEGRAM_BOT_ID": "",
        "GATEWAY_SECRET": "mysecret123"
    }
    
    if os.path.exists(env_file):
        with open(env_file, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    if "=" in line:
                        key, val = line.split("=", 1)
                        defaults[key] = val
                    
    # Prompt user
    provider = Prompt.ask("LLM Provider Name", default=defaults.get("LLM_PROVIDER_NAME"))
    base_url = Prompt.ask("LLM Base URL", default=defaults.get("LLM_BASE_URL"))
    model = Prompt.ask("LLM Model", default=defaults.get("LLM_MODEL"))
    api_key = Prompt.ask("LLM API Key", default=defaults.get("LLM_API_KEY"), password=True)
    language = Prompt.ask("Default Language (vi/en)", default=defaults.get("LANGUAGE"), choices=["vi", "en"])
    
    console.print("\n[bold yellow]--- Network Settings ---[/bold yellow]")
    api_host = Prompt.ask("API Backend Host", default=defaults.get("API_HOST"))
    api_port = Prompt.ask("API Backend Port", default=defaults.get("API_PORT"))
    web_port = Prompt.ask("Web Workspace Port", default=defaults.get("WEB_PORT"))
    
    console.print("\n[bold yellow]--- Gateway & Integration Settings ---[/bold yellow]")
    telegram_token = Prompt.ask("Telegram Bot Token (Optional)", default=defaults.get("TELEGRAM_BOT_TOKEN"), password=True)
    telegram_id = Prompt.ask("Telegram Bot ID (Optional)", default=defaults.get("TELEGRAM_BOT_ID"))
    gateway_secret = Prompt.ask("Gateway Webhook Secret", default=defaults.get("GATEWAY_SECRET"), password=True)
    
    # Sanitize inputs to prevent copy-paste typos like leading `./=`
    telegram_token = telegram_token.strip().lstrip("./=").strip()
    telegram_id = telegram_id.strip().lstrip("./=").strip()
    gateway_secret = gateway_secret.strip()
    
    # Save to Backend .env
    with open(env_file, "w") as f:
        f.write("# LLM Provider Configuration\n")
        f.write(f"LLM_PROVIDER_NAME={provider}\n")
        f.write(f"LLM_BASE_URL={base_url}\n")
        f.write(f"LLM_MODEL={model}\n")
        f.write(f"LLM_API_KEY={api_key}\n\n")
        
        f.write("# Application Configuration\n")
        f.write(f"LANGUAGE={language}\n")
        f.write(f"DB_PATH={defaults.get('DB_PATH')}\n")
        f.write(f"API_HOST={api_host}\n")
        f.write(f"API_PORT={api_port}\n")
        f.write(f"WEB_PORT={web_port}\n")
        f.write(f"TELEGRAM_BOT_TOKEN={telegram_token}\n")
        f.write(f"TELEGRAM_BOT_ID={telegram_id}\n")
        f.write(f"GATEWAY_SECRET={gateway_secret}\n")
        
    # Save to Web Workspace .env.local
    web_env_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "web", ".env.local")
    if os.path.exists(os.path.dirname(web_env_file)):
        with open(web_env_file, "w") as f:
            f.write(f"PORT={web_port}\n")
            f.write(f"NEXT_PUBLIC_API_HOST={api_host}\n")
            f.write(f"NEXT_PUBLIC_API_PORT={api_port}\n")
        
    console.print("\n[bold green]Configuration saved successfully to .env and web/.env.local![/bold green]")

if __name__ == "__main__":
    run_setup()
