from tavily import TavilyClient
import os
from dotenv import load_dotenv

load_dotenv()

client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

def tavily_search(query, location=None, radius=None):
    """
    Search for travel-related information using the Tavily API.

    Parameters:
    - query (str): The search query.
    - location (str, optional): The location to search in.
    - radius (int, optional): The search radius in kilometers.

    Returns:
    - dict: The search results from the Tavily API.
    """
    try:
        response = client.search(query=query, location=location, radius=radius,max_results=5)
        result=[]
        for i,r in enumerate(response['results']):
            title = r.get('title', 'No title')
            description = r.get('description', 'No description')
            url = r.get('url', 'No URL')
            snippet = r.get('content','').strip()
            if len(snippet) > 300:
                snippet = snippet[:300].rsplit(' ', 1)[0] + '...'
            result.append(f"Result {i+1}:\nTitle: {title}\nDescription: {description}\nURL: {url}\nSnippet: {snippet}\n" )
        return result
    except Exception as e:
        print(f"An error occurred while searching: {e}")
        return None