import os
import re
import cohere
import asyncio
from typing import List, Dict, Any
from collections import Counter
import asyncpraw
from north_mcp_python_sdk import NorthMCPServer
from north_mcp_python_sdk.auth import get_authenticated_user
from mcp.server.fastmcp import Context

# Set up Cohere and Reddit credentials
co = cohere.ClientV2(api_key=os.environ.get("COHERE_API_KEY"), base_url="https://stg.api.cohere.ai")
REDDIT_CLIENT_ID = os.environ.get("REDDIT_CLIENT_ID")
REDDIT_CLIENT_SECRET = os.environ.get("REDDIT_CLIENT_SECRET")
REDDIT_USER_AGENT = os.environ.get("REDDIT_USER_AGENT")

mcp = NorthMCPServer(
    name="RedditSentimentMCPServer",
    host="0.0.0.0",
    port=3001,
    debug=False,
    server_secret="your_secret"
)

@mcp.tool(name="analyze_topic_sentiment_on_reddit", description="Analyze sentiment of Reddit posts and comments on a topic using Cohere LLM, filter by recency/flair, and return most upvoted examples.")
async def analyze_topic_sentiment_on_reddit(topic: str, subreddits: List[str] = ["wallstreetbets"], post_limit: int = 10, flair_filter: str = None, recent_only: bool = True) -> Dict[str, Any]:
    """
    Analyze Reddit sentiment for a given topic across multiple subreddits using the Cohere Command model.

    Args:
        topic (str): The keyword or topic to search in Reddit posts.
        subreddits (List[str], optional): A list of subreddit names to query. Defaults to ["wallstreetbets"].
        post_limit (int): Maximum number of posts to analyze per subreddit.
        flair_filter (str, optional): Restrict posts to those with a specific flair. Defaults to None.
        recent_only (bool, optional): If True, restrict to posts from the last week. Defaults to True.

    Returns:
        Dict[str, Any]: A dictionary containing total analyzed posts, sentiment counts,
                        example sentiment explanations from analyzed posts, and the top upvoted examples.
    """
    sentiment_counts = Counter({"Positive": 0, "Neutral": 0, "Negative": 0})
    summary_sentences = []
    upvoted_posts = []

    async with asyncpraw.Reddit(
        client_id=REDDIT_CLIENT_ID,
        client_secret=REDDIT_CLIENT_SECRET,
        user_agent=REDDIT_USER_AGENT
    ) as reddit:

        for subreddit_name in subreddits:
            subreddit = await reddit.subreddit(subreddit_name)
            query = topic
            if flair_filter:
                query += f" flair:'{flair_filter}'"

            async for post in subreddit.search(query, sort="new" if recent_only else "relevance", time_filter="week" if recent_only else "all", limit=post_limit):
                if flair_filter and post.link_flair_text != flair_filter:
                    continue

                post_text = f"{post.title}\n\n{post.selftext}"

                prompt = f"""
                You are an expert sentiment analyst. Analyze the following Reddit post and classify its sentiment as strictly one of: Positive, Negative, or Neutral.

                Reddit Post:
                \"\"\"
                {post_text}
                \"\"\"

                ## Output:
                Sentiment: <Positive|Negative|Neutral>
                Explanation: <brief reason why you chose that sentiment>
                """

                try:
                    response = co.chat(
                        messages=[{"role": "user", "content": prompt}],
                        model="command-r7b-12-2024",
                        temperature=0.1,
                        max_tokens=200
                    )

                    raw_text = "\n".join(
                        part.text for part in response.message.content if hasattr(part, "text")
                    )

                    sentiment = "Unknown"
                    explanation = ""

                    for line in raw_text.strip().splitlines():
                        if "Sentiment:" in line:
                            raw = line.split(":", 1)[1].strip()
                            clean = re.sub(r"[*_`]+", "", raw).capitalize()
                            if clean in {"Positive", "Negative", "Neutral"}:
                                sentiment = clean
                        elif "Explanation:" in line:
                            explanation = line.split(":", 1)[1].strip()

                    sentiment_counts[sentiment if sentiment in sentiment_counts else "Neutral"] += 1
                    summary_sentences.append(f"{sentiment}: {explanation}")

                    upvoted_posts.append({
                        "title": post.title,
                        "url": post.url,
                        "upvotes": post.score,
                        "sentiment": sentiment,
                        "explanation": explanation
                    })

                except Exception as e:
                    print(f"Error analyzing post: {e}")

    upvoted_posts.sort(key=lambda x: x["upvotes"], reverse=True)

    return {
        "total_posts_analyzed": sum(sentiment_counts.values()),
        "sentiment_counts": dict(sentiment_counts),
        "sample_explanations": summary_sentences[:10],
        "top_upvoted_examples": upvoted_posts[:5]
    }

if __name__ == "__main__":
    print("Starting Reddit Sentiment MCP Server...")
    mcp.run(transport="streamable-http")
