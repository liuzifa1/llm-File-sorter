import os
import shutil
import ollama
from pathlib import Path

# --- Configuration ---
# Adjust these paths to match your actual user name
SOURCE_DIR = Path("/home/frontdesk/下载")
TARGET_BASE = Path("/home/frontdesk/桌面")
MODEL_NAME = "qwen3"

# --- Tools Definition ---
def list_files():
    """Lists files in the source directory."""
    return [f for f in os.listdir(SOURCE_DIR) if os.path.isfile(SOURCE_DIR / f) and not f.startswith('.')]

def create_directory(path_str):
    """Creates a directory if it doesn't exist."""
    path = TARGET_BASE / path_str
    if not path.exists():
        os.makedirs(path)
        return f"Created directory: {path}"
    return f"Directory exists: {path}"

def move_and_rename_file(filename, subfolder, new_name):
    """Moves a file from source to target subfolder with a new name."""
    src = SOURCE_DIR / filename
    dst_folder = TARGET_BASE / subfolder
    
    # Ensure extension is preserved if LLM forgot it
    ext = src.suffix
    if not new_name.endswith(ext):
        new_name += ext
        
    dst = dst_folder / new_name
    
    try:
        if not dst_folder.exists():
            os.makedirs(dst_folder) # Fail-safe
        shutil.move(src, dst)
        return f"Moved {filename} to {subfolder}/{new_name}"
    except Exception as e:
        return f"Error moving {filename}: {str(e)}"

# --- Main Agent Logic ---
def run_agent():
    files = list_files()
    if not files:
        print("No files to process.")
        return

    print(f"Found {len(files)} files. Asking Qwen3 for organization plan...")

    # The Prompt: Teaching the LLM how to parse your specific filename format
    system_prompt = f"""
    You are a file organization assistant. You have access to tools to create folders and move files.
    
    Your Goal:
    1. Analyze the input file names.
    2. Extract the 'Grade' (e.g., 四年级) and 'Subject' (e.g., 数学).
    3. Create a folder structure: {{Grade}}/{{Subject}}.
    4. Rename the file to this format: "Chapter-Topic-Type" (e.g., "第四章-两位数的除法-计算专练").
    
    Input File Example: "专项8《除数是两位数的除法》计算专项...-四年级数学上册..."
    Expected Action: Move to "四年级/数学" and rename to "第四章-两位数的除法-计算专练".
    
    Ps: If you encounter the file that has no connection with education usage just sort them based on the extension.
    Input File Example : "bilibili_amd64.exe"
    Expected Action: Move to "exes"

    Execute the necessary tool calls for ALL files in the list.
    """

    user_msg = f"Here are the files in the download folder: {files}"

    # Call Ollama with Tools
    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_msg}
        ],
        tools=[create_directory, move_and_rename_file],
    )

    # Execute the tool calls decided by Qwen3
    if 'tool_calls' in response.message:
        for tool in response.message.tool_calls:
            fn_name = tool.function.name
            args = tool.function.arguments
            
            print(f"Executing {fn_name} with {args}")
            
            if fn_name == 'create_directory':
                create_directory(**args)
            elif fn_name == 'move_and_rename_file':
                move_and_rename_file(**args)
    else:
        print("Model did not trigger any tool calls. Check prompt or model capability.")

if __name__ == "__main__":
    run_agent()
