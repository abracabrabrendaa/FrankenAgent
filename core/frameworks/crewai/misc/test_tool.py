import os
from serpapi_tool import SerpAPISearchTool

# Set your SerpAPI key via .env or direct assignment
# os.environ["SERPAPI_API_KEY"] = "your-api-key"

tool = SerpAPISearchTool()
query = "openai chatgpt"
result = tool._run(query)

print("Search Result:")
print(result)