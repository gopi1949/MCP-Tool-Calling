import os
import json
import asyncio
import nest_asyncio
from dotenv import load_dotenv
from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Setup environment and OpenAI client
nest_asyncio.apply()
load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL = "gpt-5"

# Main chatbot class
class MCPChatBot:
    def __init__(self):
        self.session = None
        self.tools = []

    # Convert tools for OpenAI
    def convert_tools(self, mcp_tools):
        return [{
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description or "",
                "parameters": t.inputSchema or {"type": "object", "properties": {}}
            }
        } for t in mcp_tools]

    # Get text from tool results
    def extract_content(self, result):
        content_str = ""
        if hasattr(result, 'content') and result.content:
            for item in result.content:
                if hasattr(item, 'text'):
                    content_str += item.text
                elif isinstance(item, dict) and 'text' in item:
                    content_str += item['text']
                else:
                    content_str += str(item)
        else:
            content_str = str(result)
        return content_str

    # Handle user questions
    async def process_query(self, query):
        messages = [
            {"role": "system", "content": "When you need to use tools, briefly explain your reasoning before using them."},
            {"role": "user", "content": query}
        ]

        while True:
            # Ask GPT-4o
            response = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=self.tools,
                tool_choice="auto"
                
            )
            
            # Show AI's planning/reasoning
            print(f"\n🤔 AI Decision: Tool calls needed: {bool(response.choices[0].message.tool_calls)}")
            if response.choices[0].message.tool_calls:
                print(f"🎯 Planning to use {len(response.choices[0].message.tool_calls)} tool(s):")
                for i, tc in enumerate(response.choices[0].message.tool_calls, 1):
                    try:
                        args = json.loads(tc.function.arguments)
                        print(f"   {i}. {tc.function.name} with args: {args}")
                    except:
                        print(f"   {i}. {tc.function.name} with raw args: {tc.function.arguments}")

            message = response.choices[0].message

            # Show AI response
            if message.content:
                print(f"\n🧠 Assistant: {message.content}")

            # Done if no tools needed
            if not message.tool_calls:
                break

            # Add assistant message
            messages.append({
                "role": "assistant",
                "content": message.content,
                "tool_calls": [{
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                } for tc in message.tool_calls]
            })

            # Run the tools
            for tc in message.tool_calls:
                try:
                    args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    args = {}

                print(f"\n⚙️  Calling tool: {tc.function.name}({args})")

                result = await self.session.call_tool(tc.function.name, arguments=args)
                content = self.extract_content(result)

                # print(f"🔍 Tool result: {content}\n")  # Hidden

                # Send result back to AI
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": content
                })

    # Connect to server and start chat
    async def run(self):
        server_params = StdioServerParameters(
            command="python",
            args=["mcp_server.py"],
            env=None
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                self.session = session
                await session.initialize()

                tool_list = await session.list_tools()
                print(f"\n✅ Connected to MCP server.")
                print(f"🧩 Available Tools: {[t.name for t in tool_list.tools]}\n")

                self.tools = self.convert_tools(tool_list.tools)

                # Start chatting
                while True:
                    query = input("💬 You: ").strip()
                    if query.lower() in ["quit", "exit"]:
                        print("👋 Goodbye!")
                        break
                    if query:
                        await self.process_query(query)
                        print("\n" + "-" * 60 + "\n")

# Start the bot
if __name__ == "__main__":
    asyncio.run(MCPChatBot().run())