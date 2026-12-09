import os
import sys
import re
import json
import base64
import urllib.request
import urllib.parse
import argparse
import unicodedata
import requests
from dotenv import load_dotenv
from openai import OpenAI

def make_slug(text):
    text = text.lower()
    # Normalize Vietnamese characters and strip accents
    s1 = ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn')
    s1 = s1.replace('đ', 'd').replace('Đ', 'd')
    # Replace non-alphanumeric with spaces, then strip and replace spaces with hyphens
    s1 = re.sub(r'[^a-z0-9\s-]', '', s1)
    s1 = re.sub(r'[\s-]+', '-', s1).strip('-')
    return s1 if s1 else "infographic"

def query_llm(prompt, client, model):
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a helpful assistant specialized in design and structural content parsing."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"Error calling LLM: {str(e)}")
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="Baoyu Infographic Generator")
    parser.add_argument("--topic", type=str, required=True, help="Topic or content for the infographic")
    parser.add_argument("--layout", type=str, default="bento-grid", help="Layout gallery option")
    parser.add_argument("--style", type=str, default="craft-handmade", help="Style gallery option")
    parser.add_argument("--aspect", type=str, default="landscape", choices=["landscape", "portrait", "square"], help="Aspect ratio preset")
    parser.add_argument("--lang", type=str, default="vi", help="Output language")
    parser.add_argument("--source-file", type=str, default=None, help="Optional path to source text file")
    
    args = parser.parse_args()
    
    # 1. Setup paths and load environment
    SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    PROJECT_ROOT = os.path.dirname(os.path.dirname(SKILL_DIR))
    
    # Load dotenv from project root
    load_dotenv(os.path.join(PROJECT_ROOT, ".env"), override=True)
    
    api_key = os.getenv("LLM_API_KEY")
    base_url = os.getenv("LLM_BASE_URL")
    model = os.getenv("LLM_MODEL")
    
    if not api_key:
        print("Error: LLM_API_KEY environment variable not found in .env.")
        sys.exit(1)
        
    client = OpenAI(api_key=api_key, base_url=base_url)
    
    slug = make_slug(args.topic)
    output_dir = os.path.join(PROJECT_ROOT, "temp", "infographic", slug)
    os.makedirs(os.path.join(output_dir, "prompts"), exist_ok=True)
    
    print(f"Starting infographic generation for topic: '{args.topic}' (Slug: {slug})")
    print(f"Output directory: {output_dir}")
    
    # 2. Get/Generate Source Content
    source_content = ""
    if args.source_file and os.path.exists(args.source_file):
        print(f"Reading source content from file: {args.source_file}")
        with open(args.source_file, "r", encoding="utf-8") as f:
            source_content = f.read()
    else:
        print("Generating detailed source content from topic using LLM...")
        prompt = (
            f"Hãy viết một bài viết chi tiết, có cấu trúc rõ ràng bằng tiếng Việt về chủ đề: '{args.topic}'. "
            "Cung cấp thông tin thực tế, các bước, và số liệu cụ thể nếu có để làm dữ liệu thiết kế Infographic."
        )
        source_content = query_llm(prompt, client, model)
        
    source_path = os.path.join(output_dir, f"source-{slug}.md")
    with open(source_path, "w", encoding="utf-8") as f:
        f.write(source_content)
    print(f"Saved source content to {source_path}")
    
    # 3. Step 1: Content Analysis
    print("Running Step 1: Content Analysis...")
    analysis_framework_path = os.path.join(SKILL_DIR, "references", "analysis-framework.md")
    framework = ""
    if os.path.exists(analysis_framework_path):
        with open(analysis_framework_path, "r", encoding="utf-8") as f:
            framework = f.read()
            
    analysis_prompt = (
        f"Hãy phân tích nội dung sau theo khung phân tích dưới đây để chuẩn bị thiết kế infographic.\n\n"
        f"--- KHUNG PHÂN TÍCH ---\n{framework}\n\n"
        f"--- NỘI DUNG NGUỒN ---\n{source_content}\n\n"
        f"Trả về kết quả phân tích bằng Markdown theo cấu trúc của khung phân tích."
    )
    analysis_content = query_llm(analysis_prompt, client, model)
    analysis_path = os.path.join(output_dir, "analysis.md")
    with open(analysis_path, "w", encoding="utf-8") as f:
        f.write(analysis_content)
    print(f"Saved analysis to {analysis_path}")
    
    # 4. Step 2: Generate Structured Content
    print("Running Step 2: Generating Structured Content...")
    template_path = os.path.join(SKILL_DIR, "references", "structured-content-template.md")
    template = ""
    if os.path.exists(template_path):
        with open(template_path, "r", encoding="utf-8") as f:
            template = f.read()
            
    struct_prompt = (
        f"Hãy cấu trúc hóa nội dung bài viết dưới đây để thiết kế Infographic. Dữ liệu đầu ra phải cực kỳ chi tiết, "
        f"giữ nguyên các số liệu thực tế, chia thành các đề mục/bước rõ ràng. Sử dụng mẫu cấu trúc dưới đây.\n\n"
        f"--- MẪU CẤU TRÚC ---\n{template}\n\n"
        f"--- NỘI DUNG NGUỒN ---\n{source_content}\n\n"
        f"Trả về dữ liệu đã cấu trúc hóa dạng Markdown."
    )
    structured_content = query_llm(struct_prompt, client, model)
    structured_path = os.path.join(output_dir, "structured-content.md")
    with open(structured_path, "w", encoding="utf-8") as f:
        f.write(structured_content)
    print(f"Saved structured content to {structured_path}")
    
    # 5. Step 5: Assemble Prompt
    print(f"Running Step 5: Assembling Image Prompt (Layout: {args.layout}, Style: {args.style})...")
    
    # Load references
    base_prompt = ""
    base_prompt_path = os.path.join(SKILL_DIR, "references", "base-prompt.md")
    if os.path.exists(base_prompt_path):
        with open(base_prompt_path, "r", encoding="utf-8") as f:
            base_prompt = f.read()
            
    layout_def = ""
    layout_path = os.path.join(SKILL_DIR, "references", "layouts", f"{args.layout}.md")
    if os.path.exists(layout_path):
        with open(layout_path, "r", encoding="utf-8") as f:
            layout_def = f.read()
            
    style_def = ""
    style_path = os.path.join(SKILL_DIR, "references", "styles", f"{args.style}.md")
    if os.path.exists(style_path):
        with open(style_path, "r", encoding="utf-8") as f:
            style_def = f.read()
            
    # Simple substitution
    assembled_prompt = base_prompt
    assembled_prompt = assembled_prompt.replace("{{LAYOUT}}", layout_def)
    assembled_prompt = assembled_prompt.replace("{{STYLE}}", style_def)
    assembled_prompt = assembled_prompt.replace("{{STRUCTURED_CONTENT}}", structured_content)
    assembled_prompt = assembled_prompt.replace("{{ASPECT_RATIO}}", args.aspect)
    assembled_prompt = assembled_prompt.replace("{{LANGUAGE}}", args.lang)
    
    prompt_path = os.path.join(output_dir, "prompts", "infographic.md")
    with open(prompt_path, "w", encoding="utf-8") as f:
        f.write(assembled_prompt)
    print(f"Saved assembled image prompt to {prompt_path}")
    
    # 6. Step 6: Generate Image using Pollinations AI
    print("Running Step 6: Generating Infographic Image...")
    width, height = 1024, 1024
    if args.aspect == "landscape":
        width, height = 1280, 720
    elif args.aspect == "portrait":
        width, height = 720, 1280
        
    visual_prompt = (
        f"Infographic design for topic: '{args.topic}'. Style is {args.style}. Layout is {args.layout}. "
        "Crisp lines, extremely clear and readable text labels, flat vector design, highly detailed, "
        "sharp focus, professional graphic design masterpiece."
    )
    
    encoded_prompt = urllib.parse.quote(visual_prompt)
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width={width}&height={height}&nologo=true&private=true&enhance=true"
    
    image_path = os.path.join(output_dir, "infographic.png")
    try:
        image_bytes = b""
        try:
            req = urllib.request.Request(
                image_url,
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            )
            print("Downloading image from Pollinations AI...")
            with urllib.request.urlopen(req, timeout=30) as response:
                image_bytes = response.read()
            if not image_bytes:
                raise RuntimeError("Pollinations AI returned an empty response.")
        except Exception as primary_err:
            print(f"Pollinations AI failed ({primary_err}); falling back to Cloudflare AI...")
            account_id = os.getenv("IMG_ACCOUNT_ID", "").strip()
            api_token = os.getenv("IMG_API_TOKEN", "").strip()
            if not account_id or not api_token:
                raise RuntimeError(
                    "Cloudflare fallback is not configured (missing IMG_ACCOUNT_ID or IMG_API_TOKEN)."
                ) from primary_err
            cf_model = "@cf/black-forest-labs/flux-1-schnell"
            cf_url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{cf_model}"
            cf_resp = requests.post(
                cf_url,
                headers={"Authorization": f"Bearer {api_token}"},
                json={"prompt": visual_prompt, "steps": 4},
                timeout=60,
            )
            cf_resp.raise_for_status()
            cf_data = cf_resp.json()
            if cf_data.get("success") is False:
                raise RuntimeError(f"Cloudflare AI error: {cf_data.get('errors') or cf_data}")
            b64_image = (cf_data.get("result") or {}).get("image")
            if not b64_image:
                raise RuntimeError("Cloudflare AI response did not contain result.image.")
            image_bytes = base64.b64decode(b64_image)

        with open(image_path, 'wb') as f:
            f.write(image_bytes)
        print(f"Successfully generated and saved infographic image to {image_path}")
    except Exception as e:
        print(f"Error downloading image: {str(e)}")
        sys.exit(1)
        
    # 7. Print summary for the Agent OS
    api_port = os.getenv("API_PORT", "8050")
    web_image_path = f"temp/infographic/{slug}/infographic.png"
    accessible_url = f"http://127.0.0.1:{api_port}/infographic/{slug}/infographic.png"
    
    print("\n--- INFOGRAPHIC GENERATION SUMMARY ---")
    print(f"Topic: {args.topic}")
    print(f"Layout: {args.layout}")
    print(f"Style: {args.style}")
    print(f"Aspect Ratio: {args.aspect}")
    print(f"Language: {args.lang}")
    print(f"Output files saved under: temp/infographic/{slug}/")
    print(f"Final Image Path: {image_path}")
    print(f"Accessible local URL: {accessible_url}")
    print("--------------------------------------")
    
if __name__ == "__main__":
    main()
