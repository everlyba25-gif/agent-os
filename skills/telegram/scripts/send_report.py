import os
import sys
import argparse
import urllib.request
import urllib.parse
import json
import re
from dotenv import load_dotenv

def markdown_to_html(text: str) -> str:
    # 1. Unescape double-escaped newlines and carriage returns
    text = text.replace("\\r\\n", "\n").replace("\\n", "\n")
    
    # 2. Escape standard HTML characters to make the text Telegram-HTML safe
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    
    # 3. Clean up list item bullets: replace lines starting with * or - with bullet points •
    text = re.sub(r'(?m)^(\s*)[\*\-]\s+', r'\1• ', text)
    
    # 4. Multiline code blocks
    text = re.sub(r'```(?:\w+)?\s*\n(.*?)\n```', r'<pre>\1</pre>', text, flags=re.DOTALL)
    
    # 5. Inline code
    text = re.sub(r'`([^`\n]+?)`', r'<code>\1</code>', text)
    
    # 6. Bold
    text = re.sub(r'\*{2}(?!\s)([^\*\n]+?)(?<!\s)\*{2}', r'<b>\1</b>', text)
    text = re.sub(r'__(?!\s)([^_\n]+?)(?<!\s)__', r'<b>\1</b>', text)
    
    # 7. Italic
    text = re.sub(r'\*(?!\s)([^\*\n]+?)(?<!\s)\*', r'<i>\1</i>', text)
    text = re.sub(r'_(?!\s)([^_\n]+?)(?<!\s)_', r'<i>\1</i>', text)
    
    # 8. Strikethrough
    text = re.sub(r'~~(?!\s)([^~\n]+?)(?<!\s)~~', r'<s>\1</s>', text)
    
    # 9. Links [text](url)
    text = re.sub(r'\[([^\]\n]+?)\]\((https?://[^\)\s]+?)\)', r'<a href="\2">\1</a>', text)
    
    # Clean up double-asterisk escape syntax that python's regex may have got from copy-pasting
    # Let's fix that \frac syntax error in step 6 if it got messed up: it should be \*\*
    return text


def main():
    parser = argparse.ArgumentParser(description="Send report to Telegram using bot credentials in .env")
    parser.add_argument("--message", help="Message content to send")
    parser.add_argument("--file", help="Path to file containing the message content to send")
    parser.add_argument("message_parts", nargs="*", help="Message parts if specified as positional arguments")
    args = parser.parse_args()
    
    # Resolve project root dynamically
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(script_dir, "..", "..", ".."))
    env_path = os.path.join(project_root, ".env")
    
    if os.path.exists(env_path):
        load_dotenv(dotenv_path=env_path)
    else:
        load_dotenv()
        
    message_text = ""
    if args.file:
        if os.path.exists(args.file):
            with open(args.file, "r", encoding="utf-8") as f:
                message_text = f.read()
        else:
            # Check relative to project root
            proj_file = os.path.join(project_root, args.file)
            if os.path.exists(proj_file):
                with open(proj_file, "r", encoding="utf-8") as f:
                    message_text = f.read()
            else:
                print(f"Error: File not found: {args.file}", file=sys.stderr)
                sys.exit(5)
    elif args.message:
        message_text = args.message
    elif args.message_parts:
        message_text = " ".join(args.message_parts)
    else:
        print("Error: No message content provided. Use --message, --file, or positional arguments.", file=sys.stderr)
        sys.exit(1)
        
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_BOT_ID")
    
    if not bot_token:
        print("Error: TELEGRAM_BOT_TOKEN is not configured in .env", file=sys.stderr)
        sys.exit(1)
        
    if not chat_id:
        print("Error: TELEGRAM_BOT_ID is not configured in .env", file=sys.stderr)
        sys.exit(1)
        
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": markdown_to_html(message_text),
        "parse_mode": "HTML"
    }
    
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0"
        }
    )
    
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            res_data = json.loads(response.read().decode())
            if res_data.get("ok"):
                print("Success: Message sent successfully to Telegram!")
                sys.exit(0)
            else:
                print(f"Error: Telegram API returned an error: {res_data}", file=sys.stderr)
                sys.exit(2)
    except urllib.error.HTTPError as e:
        print(f"Error: HTTP Error {e.code} connecting to Telegram API: {e.reason}", file=sys.stderr)
        try:
            print(f"Details: {e.read().decode()}", file=sys.stderr)
        except Exception:
            pass
        sys.exit(3)
    except Exception as e:
        print(f"Error: Failed to connect or send: {e}", file=sys.stderr)
        sys.exit(4)

if __name__ == "__main__":
    main()
