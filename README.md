# llm-File-sorter
using only ollama &amp; python to achieve "pick, sort, move" action towards any file with in given path

My instance here is linux & local ollama. So if you are the same, u can just copy & paste the fileagent.service & fileagent.timer into /etc/systemd/system/, the organzier.py into /home/YOUR_USER_NAME/fileagent/ folder. 
But remember to change the user in service file into ur actual username, the path in both script & service file, and the prompt.

If you want to switch to lan hosting, you can comment out the ollama part & enable openai part in script, that will lead to a calling over local network
