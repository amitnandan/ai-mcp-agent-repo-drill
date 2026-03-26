import os
import shutil
import subprocess
import tempfile
from cache.redis_client import redis_client


def clone_repo(repo_url: str):

    temp_dir = tempfile.mkdtemp()

    try:
        subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, temp_dir],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
    except Exception as e:
        shutil.rmtree(temp_dir, ignore_errors=True)
        return None, f"Failed to clone repo: {str(e)}"

    return temp_dir, None


def analyze_repo(path: str):

    total_files = 0
    extensions = {}

    for root, dirs, files in os.walk(path):
        for file in files:
            total_files += 1

            ext = os.path.splitext(file)[1] or "no_extension"
            extensions[ext] = extensions.get(ext, 0) + 1

    summary = f"Total files: {total_files}\nFile types:\n"

    for ext, count in extensions.items():
        summary += f"{ext}: {count}\n"

    return summary


def analyze_public_repo(repo_url: str):

    # ⭐ Check cache first
    cached = redis_client.get(repo_url)

    if cached:
        return f"(From cache)\n{cached}"

    # --- Otherwise run full analysis ---

    repo_path, error = clone_repo(repo_url)

    if error:
        return error

    context = extract_repo_context(repo_path)

    summary = summarize_repo(context)

    shutil.rmtree(repo_path, ignore_errors=True)

    # ⭐ Save to cache with TTL = 24 hours
    redis_client.setex(repo_url, 86400, summary)

    return summary

def extract_repo_context(path: str):

    readme_text = ""

    # ⭐ Find README file
    for file in os.listdir(path):
        if file.lower().startswith("readme"):
            try:
                with open(os.path.join(path, file), "r", encoding="utf-8") as f:
                    readme_text = f.read()
            except:
                pass
            break

    # ⭐ Detect key files
    key_files = [
        f for f in os.listdir(path)
        if f in ["requirements.txt", "package.json", "pyproject.toml"]
    ]

    return {
        "readme": readme_text[:5000],  # limit size
        "key_files": key_files
    }


from registry.tool_registry import registry

registry.register(
    name="public_repo_tool",
    description="Analyze and summarize a public GitHub repository",
    parameters=["repo_url"],
    function=analyze_public_repo
)


from openai import OpenAI
import os
from dotenv import load_dotenv
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def summarize_repo(context):

    prompt = f"""
Summarize this software project for a developer.

README:
{context['readme']}

Key files:
{context['key_files']}

Explain:
- Purpose of the project
- Main technology stack
- What the project does
- Who might use it
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content