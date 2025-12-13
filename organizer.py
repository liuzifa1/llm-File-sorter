import os
import shutil
import ollama
import logging
from pathlib import Path
from datetime import datetime

# --- Configuration ---
# Update these paths to ur system
SOURCE_DIR = Path("/home/frontdesk/下载") 
TARGET_BASE = Path("/home/frontdesk/桌面")
MODEL_NAME = "llama3.1"
BATCH_SIZE = 5

# Log file path
LOG_FILE = TARGET_BASE / f"organizer_log_{datetime.now().strftime('%Y%m%d')}.txt"

# --- Logging Setup with Colors ---

class ColoredFormatter(logging.Formatter):
    """Custom formatter to add colors to console output."""
    
    # ANSI Escape Codes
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

# Initialize Logger
logger = logging.getLogger()
logger.setLevel(logging.DEBUG) # Set global level to DEBUG

# 1. File Handler (Saves EVERYTHING, Plain text)
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.DEBUG) 
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

# 2. Console Handler (Shows INFO+, Colored text)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(ColoredFormatter())

logger.addHandler(file_handler)
logger.addHandler(console_handler)

# --- Tools Definition ---
def list_files():
    """Lists files in the source directory."""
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

def create_directory(newfolder_str):
    """Creates a directory if it doesn't exist."""
    path = TARGET_BASE / newfolder_str
    try:
        if not path.exists():
            os.makedirs(path)
            msg = f"Folder created successfully: {path}"
            logging.info(msg)
            return msg
        else:
            msg = f"Folder already exists, skipping creation: {path}"
            logging.info(msg)
            return msg
    except Exception as e:
        error_msg = f"Failed to create folder {path}: {str(e)}"
        logging.error(error_msg)
        return error_msg

def move_and_rename_file(filename, newfolder_str, new_name):
    """Moves a file from source to target subfolder with a new name."""
    src = SOURCE_DIR / filename
    dst_folder = TARGET_BASE / newfolder_str
    
    # Ensure extension is preserved if LLM forgot it
    ext = src.suffix
    if not new_name.endswith(ext):
        new_name += ext
        
    dst = dst_folder / new_name
    
    try:
        if not dst_folder.exists():
            os.makedirs(dst_folder)
            logging.info(f"Automatically created missing directory while moving file: {dst_folder}")

        shutil.move(src, dst)
        msg = f"Successfully moved: [{filename}] -> [{newfolder_str}/{new_name}]"
        logging.info(msg)
        return msg
    except Exception as e:
        error_msg = f"Error moving file [{filename}]: {str(e)}"
        logging.error(error_msg)
        return error_msg

# --- Main Agent Logic ---
def run_agent():
    logging.info("=== Task Started ===")
    all_files = list_files()
    
    if not all_files:
        logging.warning("No files in directory, task finished.")
        return
    
    total_files = len(all_files)
    logging.info(f"Total {total_files} files to process, processing {BATCH_SIZE} per batch.")

    # my prompt here is design to sort out the school-used file, rest just goes with extension. ur usage may vary
    system_prompt = f"""
    You are a file organization assistant. You have access to tools to create folders and move files.
    Your Goal:
    1. Analyze the input file names.
    2. Sort out education-related files.(e.g., "四年级上册期中英语听力音频.mp3", "河南省第三次高中数学联考.zip", "三年级古诗词.docx", "语法专练.pdf")
    2. Extract the 'Grade' (e.g., "四年级", "七年级", "必修二") and 'Subject' (e.g., "物理", "历史", "地理").
    3. Create a folder structure: {{Grade}}/{{Subject}}.(e.g, "三年级/英语")
    4. Rename the file to this format: "Chapter-Topic-Type" (e.g.,"专项8《除数是两位数的除法》计算专项练习学科网独家四年级数学上册.pdf" will be "第四章-两位数的除法-计算专练"),every argument is optional, if one of them is missing you can guess it base on its title.
    5. Move that file into corresponding folder.(e.g., "专项8《除数是两位数的除法》计算专项练习学科网独家四年级数学上册.pdf" will be in folder "四年级/数学/")
    Then You Need To:
    6. Take rest non-education-realated file's name.(e.g., "vscode_linux_amd64.deb", "CloudkitSyncDemo.xcodeproj", "LanDrop.zip", "华文楷体.ttf", "Ricoh MPC3503 User Manual.pdf", "2025年收支记录.docx", "7月23号宣传活动录音.mp3")
    7. Extract their 'Extension'.(e.g., "zip", "deb", "ttf").
    8. Create a folder: {{Extension}}.(e.g. "otf")
    9. Move that file into corresponding folder while keep the original file name for 'new_name' attribute.(e.g., "Ricoh MPC3503 User Manual.pdf" will be in "pdf/")
    
    Input File Example: "专项8《除数是两位数的除法》计算专项...-四年级数学上册.pdf"
    Expected Action: Move to "四年级/数学" and rename to "第四章-两位数的除法-计算专练.pdf".
    Expected Tools Attribute: create_directory(newfolder_str: "四年级/数学"), move_and_rename_file(filename: "专项8《除数是两位数的除法》计算专项...-四年级数学上册.pdf", newfolder_str: "四年级/数学", new_name: "第四章-两位数的除法-计算专练.pdf")

    Input File Example: "Module 10 易错题（专项训练）-2025-2026学年外研版（三起）（2012）英语六年级上册.zip"
    Expected Action: Move to "六年级/英语" and rename to "Module10-专项训练.zip".
     Expected Tools Attribute: create_directory(newfolder_str: "六年级/英语"), move_and_rename_file(filename: "Module 10 易错题（专项训练）-2025-2026学年外研版（三起）（2012）英语六年级上册.zip", newfolder_str: "六年级/英语", new_name: "Module10-专项训练.zip")

    Input File Example : "bilibili_amd64.exe"
    Expected Action: Move into "exe" folder, 'new_name' attribute use the original 'bilibili_amd64.exe' file name.
     Expected Tools Attribute: create_directory(newfolder_str: "exe"), move_and_rename_file(filename: "bilibili_amd64.exe", newfolder_str: "exe", new_name: "bilibili_amd64.exe")
 
    Following tools can be utilized: "create_directory", "move_and_rename_file".
    Tools' path is pre-defined, your newfolder_string's first character shouldn't be "/".(e.g., "/六年级/英语" is wrong, "六年级/英语" is right.) 
    Tools are designed for maneuvering single file, so execute the necessary tool calls for EACH files in the list.
    """

    # --- Batch Processing Loop ---
    for i in range(0, total_files, BATCH_SIZE):
        batch_files = all_files[i : i + BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        
        logging.info(f"--- Processing Batch {batch_num} (Contains {len(batch_files)} files) ---")
        logging.info(f"Files in this batch: {batch_files}")

        user_msg = f"Here are the files in the download folder: {batch_files}"

        try:
            logging.info("Sending request to Ollama...")
            response = ollama.chat(
                model=MODEL_NAME,
                messages=[
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': user_msg}
                ],
                tools=[create_directory, move_and_rename_file],
            )

            # --- Log RAW response (Debug level only, hidden from console) ---
            logging.debug("\n" + "="*20 + " RAW MODEL RESPONSE " + "="*20)
            logging.debug(str(response))
            logging.debug("="*60 + "\n")
            # ---------------------------------------------
            
            if response.message.tool_calls:
                logging.info(f"Model returned {len(response.message.tool_calls)} tool calls.")
                for tool in response.message.tool_calls:
                    fn_name = tool.function.name
                    args = tool.function.arguments
                    
                    logging.info(f"Executing tool: {fn_name} | Args: {args}")
                    
                    if fn_name == 'create_directory':
                        create_directory(**args)
                    elif fn_name == 'move_and_rename_file':
                        move_and_rename_file(**args)
            else:
                logging.warning(f"Batch {batch_num} - Model triggered no tool calls.")

        except Exception as e:
            logging.error(f"Critical error processing batch {batch_num}: {e}", exc_info=True)

    logging.info("=== All batches processed ===")

if __name__ == "__main__":
    run_agent()
