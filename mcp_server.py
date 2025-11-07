import os
import json
import requests
from dotenv import load_dotenv
from typing import Dict, Any
from fastmcp import FastMCP


# Load environment variables 
load_dotenv()

# Initialize MCP server
mcp = FastMCP()

# Weather tool

@mcp.tool()
def get_weather(city: str) -> str:
    """
    Get the current weather information for any city.
    Uses OpenWeather API.
    
    Args:
        city: City name
        
    Returns:
        A descriptive string of weather info
    """
    api_key = os.getenv("OPENWEATHER_API_KEY")
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
    
    data = requests.get(url).json()
    weather = data["weather"][0]["description"]
    temp = data["main"]["temp"]
    feels = data["main"]["feels_like"]
    humidity = data["main"]["humidity"]

    return f"Weather in {city}: {weather}, {temp}°C (feels like {feels}°C), humidity {humidity}%."


# Tavily search tool

@mcp.tool()
def tavily_search(query: str, max_results: int = 5) -> Dict[str, Any]:
    """
    Perform a semantic web search using the Tavily API.
    
    Args:
        query: Search query string
        max_results: Number of results (default=5)
    
    Returns:
        A dictionary with Tavily search results
    """
    api_key = os.getenv("TAVILY_API_KEY")
    url = "https://api.tavily.com/search"
    headers = {"Content-Type": "application/json"}
    payload = {
        "api_key": api_key,
        "query": query,
        "num_results": max_results
    }

    response = requests.post(url, headers=headers, json=payload)
    data = response.json()
    return data


# Run the server

if __name__ == "__main__":
    print("Starting MCP server with Tavily and Weather tools...")
    mcp.run(transport="stdio")