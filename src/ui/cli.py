import asyncio
import httpx
import os
import requests
from prompt_toolkit import PromptSession
from prompt_toolkit.styles import Style
from prompt_toolkit.formatted_text import HTML
from prompt_toolkit.key_binding import KeyBindings
from rich.console import Console
from rich.markdown import Markdown
from src.i18n import _
from src.skills.manager import skill_manager
from src.safety.checkpoint import rollback_checkpoint
from src.memory.db import memory_db
from src.agents.scheduler import get_scheduler, load_cron_tasks
import uuid

console = Console()

# Define some basic styles for the prompt
style = Style.from_dict({
    'prompt': 'ansicyan bold',
})

API_BASE_URL = f"http://{os.getenv('API_HOST', '127.0.0.1')}:{os.getenv('API_PORT', '8000')}"

async def run_cli():
    bindings = KeyBindings()

    @bindings.add('enter')
    def handle_enter(event):
        event.current_buffer.validate_and_handle()

    @bindings.add('escape', 'enter')
    def handle_escape_enter(event):
        event.current_buffer.insert_text('\n')

    session = PromptSession()
    session_id = str(uuid.uuid4())
    
    console.print(Markdown(f"# {_('Welcome to Agent-First AI OS')}"), style="bold green")
    console.print(_("Type /help to see all available commands.") + "\n", style="dim")
    
    api_host = os.getenv("API_HOST", "127.0.0.1")
    api_port = os.getenv("API_PORT", "8000")
    cli_timeout = httpx.Timeout(connect=5.0, read=120.0, write=10.0, pool=5.0)
    cli_limits = httpx.Limits(max_connections=10, max_keepalive_connections=5)
    async with httpx.AsyncClient(timeout=cli_timeout, limits=cli_limits) as client:
        while True:
            try:
                try:
                    width = os.get_terminal_size().columns
                except OSError:
                    width = 80
                console.print("─" * width, style="dim")

                # Multiline prompt can be enabled here by passing multiline=True
                user_input = await session.prompt_async(
                    HTML("<prompt>❯ </prompt>"), 
                    placeholder=HTML('<style color="gray">Nhập yêu cầu của bạn</style>'),
                    style=style,
                    multiline=True,
                    key_bindings=bindings
                )
                
                # We add a newline for spacing after they submit, 
                # because the bottom toolbar will vanish and we want to keep the visual block.
                console.print("─" * width, style="dim")
                
                user_input = user_input.strip()
                if not user_input:
                    continue
                    
                if user_input.lower() == '/quit':
                    break
                    
                if user_input.lower() == '/help':
                    help_text = """
**Available Slash Commands:**
- `/help`: Show this help message.
- `/quit`: Exit the application.
- `/clear`: Clear the terminal screen.
- `/skills`: List all installed and drafted skills.
- `/background <prompt>`: Send a prompt to execute asynchronously in the background.
- `/import_skill <path>`: Import a skill from a folder or .zip file.
- `/deploy_draft <skill_name>`: Approve and deploy a drafted skill.
- `/rollback`: Roll back to the previous Shadow Git checkpoint.
- `/schedule "<cron>" "<task_description>"`: Add a cron job.
"""
                    console.print(Markdown(help_text))
                    console.print()
                    continue
                    
                if user_input.lower() == '/clear':
                    os.system('cls' if os.name == 'nt' else 'clear')
                    continue
                    
                if user_input.lower() == '/skills':
                    level_0 = skill_manager.get_level_0_summary()
                    console.print("[bold cyan]Installed Skills:[/bold cyan]")
                    console.print(Markdown(level_0) if level_0 else "No skills installed.")
                    
                    drafts_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "skills_drafts")
                    if os.path.exists(drafts_dir):
                        drafts = os.listdir(drafts_dir)
                        if drafts:
                            console.print("\n[bold yellow]Drafted Skills (Pending Approval):[/bold yellow]")
                            for d in drafts:
                                console.print(f"- {d}")
                    console.print()
                    continue
                    
                if user_input.startswith('/background'):
                    parts = user_input.split(maxsplit=1)
                    if len(parts) < 2:
                        console.print("[red]Usage: /background <your prompt>[/red]")
                        continue
                        
                    prompt = parts[1].strip()
                    try:
                        response = await client.post(
                            f"http://{api_host}:{api_port}/background_chat",
                            json={"session_id": session_id, "message": prompt},
                            timeout=5.0
                        )
                        if response.status_code == 200:
                            console.print("[yellow]Task submitted to run in the background. You can continue chatting![/yellow]\n")
                        else:
                            console.print(f"[red]Error: {response.text}[/red]")
                    except Exception as e:
                        console.print(f"[red]Failed to connect to backend: {e}[/red]")
                    continue
                    
                if user_input.strip() == '/rollback':
                    console.print("[yellow]Rolling back to previous Shadow Git checkpoint...[/yellow]")
                    result = rollback_checkpoint()
                    console.print(f"[bold green]{result}[/bold green]\n")
                    continue
                    
                if user_input.startswith('/schedule'):
                    # Basic parsing: /schedule "0 8 * * *" "Check emails"
                    try:
                        import shlex
                        parts = shlex.split(user_input)
                        if len(parts) >= 3:
                            cron_expr = parts[1]
                            task_desc = parts[2]
                            memory_db.add_cron_task(cron_expr, f"CLI Cron Task", task_desc)
                            # Need to reload via API in real prod, but since CLI might run separately:
                            # If we hit an endpoint to reload, or just rely on backend to poll.
                            # For now, let's call the backend /background to schedule it.
                            payload = {"session_id": session_id, "message": f"Create a cron task with schedule '{cron_expr}' to '{task_desc}'"}
                            requests.post(f"{API_BASE_URL}/chat", json=payload)
                            console.print(f"[bold green]Cron scheduled successfully: {cron_expr}[/bold green]\n")
                        else:
                            console.print("[red]Usage: /schedule \"* * * * *\" \"Description\"[/red]")
                    except Exception as e:
                        console.print(f"[red]Error parsing schedule: {e}[/red]")
                    continue

                if user_input.startswith('/import_skill'):
                    parts = user_input.split(maxsplit=1)
                    if len(parts) < 2:
                        console.print("[red]Usage: /import_skill <path_to_zip_or_folder>[/red]")
                        continue
                        
                    path = parts[1].strip()
                    if path.endswith('.zip'):
                        success, msg = skill_manager.import_skill_zip(path)
                    else:
                        success, msg = skill_manager.import_skill_folder(path)
                        
                    color = "green" if success else "red"
                    console.print(f"[{color}]{msg}[/{color}]\n")
                    continue
                    
                if user_input.startswith('/deploy_draft'):
                    parts = user_input.split(maxsplit=1)
                    if len(parts) < 2:
                        console.print("[red]Usage: /deploy_draft <skill_name>[/red]")
                        continue
                        
                    skill_name = parts[1].strip()
                    if skill_manager.deploy_draft(skill_name):
                        console.print(f"[green]Skill '{skill_name}' deployed successfully![/green]\n")
                    else:
                        console.print(f"[red]Draft for '{skill_name}' not found.[/red]\n")
                    continue
                    
                # Send request to backend
                try:
                    response = await client.post(
                        f"{API_BASE_URL}/chat",
                        json={"session_id": session_id, "message": user_input},
                        timeout=300.0
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        console.print(Markdown(data["response"]))
                        console.print("\n\n")
                    else:
                        console.print(f"[red]Error: {response.text}[/red]\n\n")
                        
                except Exception as e:
                    console.print(f"[red]Failed to connect to backend: {e}[/red]\n")
                    
            except KeyboardInterrupt:
                continue
            except EOFError:
                break
