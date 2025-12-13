# I'm using ollama local hosting here, if you want switch to lan hosting just enable the place had "#OpenAIQuery", comment out "#LocalOllama"
import os
import shutil
import logging
import json
import ollama #LocalOllama
# from openai import OpenAI  #OpenAIQuery
from pathlib import Path
from datetime import datetime

# --- Configuration ---
SOURCE_DIR = Path("/home/frontdesk/下载") # the folder which stored the messy files, change into ur actual path
TARGET_BASE = Path("/home/frontdesk/桌面") # the folder which you want to have storted folders, change into ur actual path
AGENT_PATH = Path("/home/frontdesk/fileagent/logs") # log path
MODEL_NAME = "gpt-oss" # choose the ollama model u want to use here #LocalOllama
# REMOTE_API_URL = "http://192.168.1.50:1234/v1" #OpenAIQuery

# Processing 1 file at a time is much more reliable for model when calling tools
BATCH_SIZE = 1 

# Log file path
LOG_FILE = AGENT_PATH  /  f"organizer_log_{datetime.now().strftime('%Y%m%d')}.txt"

# --- Logging Setup ---
class ColoredFormatter(logging.Formatter):
    grey = "\x1b[38;20m"
    green = "\x1b[32;20m"
    yellow = "\x1b[33;20m"
    red = "\x1b[31;20m"
    bold_red = "\x1b[31;1m"
    reset = "\x1b[0m"
    format_str = "%(asctime)s - %(levelname)s - %(message)s"

    FORMATS = {
        logging.DEBUG: grey + format_str + reset,
        logging.INFO: green + format_str + reset,
        logging.WARNING: yellow + format_str + reset,
        logging.ERROR: red + format_str + reset,
        logging.CRITICAL: bold_red + format_str + reset
    }

    def format(self, record):
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = logging.Formatter(log_fmt, datefmt='%H:%M:%S')
        return formatter.format(record)

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

if not AGENT_PATH.exists():
    os.makedirs(AGENT_PATH)
    
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.DEBUG) 
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(ColoredFormatter())

logger.addHandler(file_handler)
logger.addHandler(console_handler)

# --- Tools Definition ---
def list_files():
    try:
        if not SOURCE_DIR.exists():
            logging.error(f"Source directory does not exist: {SOURCE_DIR}")
            return []
        files = [f for f in os.listdir(SOURCE_DIR) if os.path.isfile(SOURCE_DIR / f) and not f.startswith('.')]
        logging.info(f"Scanning source directory: {SOURCE_DIR} | Found {len(files)} files.")
        return files
    except Exception as e:
        logging.error(f"Error scanning directory: {e}")
        return []

# We won't show this tool to the LLM
# to prevent the LLM from calling "create" and forgetting to call "move".
def create_directory(newfolder_str):
    path = TARGET_BASE / newfolder_str
    try:
        if not path.exists():
            os.makedirs(path)
            return True
    except Exception:
        return False

def move_and_rename_file(filename, newfolder_str, new_name):
    """Moves a file from source to target subfolder with a new name."""
    src = SOURCE_DIR / filename
    dst_folder = TARGET_BASE / newfolder_str
    
    # Ensure extension is preserved
    ext = src.suffix
    if not new_name.endswith(ext):
        new_name += ext
        
    dst = dst_folder / new_name
    
    try:
        # AUTOMATICALLY CREATE FOLDER HERE
        if not dst_folder.exists():
            os.makedirs(dst_folder)
            logging.info(f"Automatically created directory: {dst_folder}")

        shutil.move(src, dst)
        msg = f"Successfully moved: [{filename}] -> [{newfolder_str}/{new_name}]"
        logging.info(msg)
        return msg
    except Exception as e:
        error_msg = f"Error moving file [{filename}]: {str(e)}"
        logging.error(error_msg)
        return error_msg

# --- Simplified Tool Schema (Not used by native Ollama lib) --- #OpenAIQuery
# tools_schema = [...] 

# --- Main Agent Logic ---
def run_agent():
    logging.info("=== Task Started ===")
    
    # --- COMMENTED OUT: Remote Client Init --- #OpenAIQuery
    # try:
    #     client = OpenAI(
    #         base_url=REMOTE_API_URL, 
    #         api_key="lm-studio"
    #     )
    #     logging.info(f"Initialized Remote Client at {REMOTE_API_URL}")
    # except Exception as e:
    #     logging.critical(f"Failed to initialize OpenAI client: {e}")
    #     return
    # -----------------------------------------
    
    all_files = list_files()
    
    if not all_files:
        logging.warning("No files in directory, task finished.")
        return
    
    total_files = len(all_files)
    logging.info(f"Total {total_files} files to process, processing {BATCH_SIZE} per batch.")

    system_prompt = f"""
    You are a file organization assistant.
    Your Goal is to organize files into folders based on their content.

    LOGIC FOR EDUCATION FILES (e.g., "河南省第三次高中数学联考.zip"):
    1. Extract Grade (e.g. "八年级") and Subject (e.g. "数学").
    2. Target Folder: {{Grade}}/{{Subject}}
    3. New Name: "Chapter-Topic-Type" (e.g. "第三章-函数-测试卷.zip"). Guess if unknown.

    LOGIC FOR OTHER FILES (e.g. "installer.exe"):
    1. Extract Extension (e.g. "exe").
    2. Target Folder: {{Extension}}
    3. New Name: Keep original name.

    CRITICAL INSTRUCTIONS:
    - You ONLY have one tool: "move_and_rename_file".
    - You MUST use this tool for the file provided.
    - Do NOT worry about creating folders, the tool does it automatically.
    - Output the tool call immediately.
    - File name may contain different characters and symbols (like +-_="'~&%#$@!?<>:;「」【】,.。（）？！-——，；：“”‘’、｜～· these mixture of full half width characters), 'filename' attribute MUST KEEP SAME with original name when calling tool.
    """

    for i in range(0, total_files, BATCH_SIZE):
        batch_files = all_files[i : i + BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        
        logging.info(f"--- Processing Batch {batch_num} ---")
        logging.info(f"File to process: {batch_files}")

        # Modified user message to be singular since we are likely doing BATCH_SIZE=1
        user_msg = f"Please process this file: {batch_files[0]}"

        try:
            # logging.info(f"Sending request to {REMOTE_API_URL}...") #OpenAIQuery
            logging.info(f"Sending request to Local Ollama ({MODEL_NAME})...")
            
            # --- Remote Server Call --- #OpenAIQuery
            # response = client.chat.completions.create(
            #     model=MODEL_NAME, 
            #     messages=[
            #         {'role': 'system', 'content': system_prompt},
            #         {'role': 'user', 'content': user_msg}
            #     ],
            #     tools=tools_schema, 
            # )
            # message = response.choices[0].message 
            # -----------------------------------------

            # --- Local Ollama Call --- #LocalOllama
            # Note: We pass the function object directly, not the schema
            response = ollama.chat(
                model=MODEL_NAME,
                messages=[
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': user_msg}
                ],
                tools=[move_and_rename_file], 
            )
            message = response.message
            # ------------------------------
            
            # --- Log RAW response ---
            logging.debug("\n" + "="*20 + " RAW MODEL RESPONSE " + "="*20)
            logging.debug(str(response))
            logging.debug("="*60 + "\n")
            
            if message.tool_calls:
                logging.info(f"Model returned {len(message.tool_calls)} tool calls.")
                for tool in message.tool_calls:
                    fn_name = tool.function.name
                    
                    # Ollama library returns 'arguments' as a dict usually, 
                    # but we keep this check just in case.
                    if isinstance(tool.function.arguments, str):
                        try:
                            args = json.loads(tool.function.arguments)
                        except json.JSONDecodeError:
                            logging.error(f"Failed to decode JSON arguments: {tool.function.arguments}")
                            continue
                    else:
                        args = tool.function.arguments
                    
                    logging.info(f"Executing tool: {fn_name} | Args: {args}")
                    
                    if fn_name == 'move_and_rename_file':
                        move_and_rename_file(**args)
            else:
                logging.warning(f"Batch {batch_num} - Model analyzed the file but triggered NO tool calls. (Check Prompt/Model capabilities)")

        except Exception as e:
            logging.error(f"Critical error processing batch {batch_num}: {e}", exc_info=True)
    
    logging.info("=== All batches processed ===")

if __name__ == "__main__":
    run_agent()
