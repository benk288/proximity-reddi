"""
Reddit Housing Post Scraper for r/washu

Scrapes all housing-related posts from r/washu, pulls top comments,
and exports to CSV sorted by engagement (upvotes + comments).

Usage:
    python3 scraper.py                    # scrape r/washu (default)
    python3 scraper.py --subreddit uiuc   # scrape a different subreddit
    python3 scraper.py --limit 500        # limit posts per keyword search
"""

import argparse
import csv
import os
import sys
import time
from datetime import datetime

try:
    import praw
except ImportError:
    print("PRAW not installed. Run: pip3 install praw")
    sys.exit(1)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # .env support is optional


# Housing-related keywords to search for
HOUSING_KEYWORDS = [
    "housing",
    "apartment",
    "rent",
    "landlord",
    "sublet",
    "sublease",
    "off-campus",
    "off campus",
    "lease",
    "roommate",
    "dorm",
    "south 40",
    "village east",
    "village west",
    "greenway",
    "eviction",
    "maintenance",
    "move in",
    "move out",
    "utilities",
    "furnished",
    "bedroom",
    "studio",
    "property management",
    "residential life",
    "reslife",
]

# Sort methods to maximize coverage
SORT_METHODS = ["relevance", "top", "new", "comments"]


def create_reddit_client():
    """Create and return authenticated Reddit client."""
    client_id = os.getenv("REDDIT_CLIENT_ID")
    client_secret = os.getenv("REDDIT_CLIENT_SECRET")

    if not client_id or not client_secret:
        print("\n========================================")
        print("  Reddit API credentials not found!")
        print("========================================\n")
        print("Quick setup (takes 2 minutes):\n")
        print("1. Go to: https://reddit.com/prefs/apps")
        print("2. Scroll down, click 'create another app'")
        print("3. Select 'script'")
        print("4. Name: proximity-research")
        print("5. Redirect URI: http://localhost")
        print("6. Click 'create'\n")
        print("7. Copy your .env.example to .env:")
        print("     cp .env.example .env\n")
        print("8. Paste your client_id and client_secret into .env\n")
        print("   client_id    = the short string under the app name")
        print("   client_secret = the longer 'secret' string\n")
        sys.exit(1)

    return praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent="proximity-product-validation/1.0",
    )


def scrape_subreddit(reddit, subreddit_name, limit_per_search):
    """Scrape all housing-related posts from a subreddit."""
    subreddit = reddit.subreddit(subreddit_name)
    seen_ids = set()
    posts = []

    total_searches = len(HOUSING_KEYWORDS) * len(SORT_METHODS)
    current = 0

    for keyword in HOUSING_KEYWORDS:
        for sort in SORT_METHODS:
            current += 1
            print(
                f"  [{current}/{total_searches}] Searching '{keyword}' "
                f"(sort={sort})...",
                end="",
                flush=True,
            )

            count = 0
            try:
                results = subreddit.search(
                    keyword,
                    sort=sort,
                    time_filter="all",
                    limit=limit_per_search,
                )
                for post in results:
                    if post.id in seen_ids:
                        continue
                    seen_ids.add(post.id)

                    # Get top comments
                    top_comments = []
                    try:
                        post.comment_sort = "top"
                        post.comments.replace_more(limit=0)
                        for comment in post.comments[:10]:
                            top_comments.append({
                                "author": str(comment.author) if comment.author else "[deleted]",
                                "score": comment.score,
                                "body": comment.body[:1000],
                            })
                    except Exception:
                        pass  # Some posts may have issues loading comments

                    created_date = datetime.utcfromtimestamp(
                        post.created_utc
                    ).strftime("%Y-%m-%d")

                    posts.append({
                        "id": post.id,
                        "title": post.title,
                        "body": post.selftext[:2000] if post.selftext else "",
                        "score": post.score,
                        "upvote_ratio": post.upvote_ratio,
                        "num_comments": post.num_comments,
                        "url": f"https://reddit.com{post.permalink}",
                        "author": str(post.author) if post.author else "[deleted]",
                        "created": created_date,
                        "flair": post.link_flair_text or "",
                        "top_comments": top_comments,
                    })
                    count += 1

            except Exception as e:
                print(f" error: {e}")
                time.sleep(2)
                continue

            print(f" found {count} new posts")

    # Sort by engagement score (upvotes + comments)
    posts.sort(key=lambda p: p["score"] + p["num_comments"], reverse=True)

    return posts


def export_csv(posts, filename):
    """Export posts to CSV file."""
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "score",
            "upvote_ratio",
            "comments",
            "title",
            "body",
            "top_comment_1",
            "top_comment_2",
            "top_comment_3",
            "author",
            "date",
            "flair",
            "url",
        ])

        for post in posts:
            # Extract top 3 comments as strings
            top_3 = []
            for c in post["top_comments"][:3]:
                top_3.append(f"[{c['score']}pts] {c['body'][:500]}")
            while len(top_3) < 3:
                top_3.append("")

            writer.writerow([
                post["score"],
                post["upvote_ratio"],
                post["num_comments"],
                post["title"],
                post["body"][:1000],
                top_3[0],
                top_3[1],
                top_3[2],
                post["author"],
                post["created"],
                post["flair"],
                post["url"],
            ])


def export_detailed_txt(posts, filename):
    """Export a human-readable detailed report."""
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"HOUSING POSTS REPORT — r/{posts[0]['url'].split('/r/')[1].split('/')[0] if posts else 'unknown'}\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write(f"Total posts found: {len(posts)}\n")
        f.write("=" * 80 + "\n\n")

        for i, post in enumerate(posts, 1):
            f.write(f"{'=' * 80}\n")
            f.write(f"#{i} | {post['score']} upvotes | {post['num_comments']} comments | {post['created']}\n")
            f.write(f"TITLE: {post['title']}\n")
            f.write(f"URL: {post['url']}\n")
            f.write(f"AUTHOR: {post['author']} | FLAIR: {post['flair']}\n")
            f.write(f"{'-' * 80}\n")

            if post["body"]:
                f.write(f"POST BODY:\n{post['body'][:1500]}\n")
            else:
                f.write("POST BODY: [link post / no text]\n")

            if post["top_comments"]:
                f.write(f"\nTOP COMMENTS:\n")
                for j, comment in enumerate(post["top_comments"][:5], 1):
                    f.write(f"  [{comment['score']}pts] u/{comment['author']}:\n")
                    f.write(f"    {comment['body'][:300]}\n\n")

            f.write("\n")


def main():
    parser = argparse.ArgumentParser(
        description="Scrape housing-related posts from a university subreddit"
    )
    parser.add_argument(
        "--subreddit",
        default="washu",
        help="Subreddit to scrape (default: washu)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=250,
        help="Max posts per keyword search (default: 250)",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output filename prefix (default: {subreddit}_housing)",
    )
    args = parser.parse_args()

    output_prefix = args.output or f"{args.subreddit}_housing"

    print(f"\n🔍 Scraping r/{args.subreddit} for housing-related posts...\n")

    reddit = create_reddit_client()
    posts = scrape_subreddit(reddit, args.subreddit, args.limit)

    if not posts:
        print("\nNo housing posts found. Try a different subreddit.")
        sys.exit(0)

    csv_file = f"{output_prefix}.csv"
    txt_file = f"{output_prefix}_detailed.txt"

    export_csv(posts, csv_file)
    export_detailed_txt(posts, txt_file)

    print(f"\n✅ Done! Found {len(posts)} housing-related posts.\n")
    print(f"  CSV export:      {csv_file}")
    print(f"  Detailed report: {txt_file}\n")
    print(f"Top 10 by engagement:")
    print(f"{'─' * 70}")
    for i, post in enumerate(posts[:10], 1):
        print(
            f"  {i:2}. [{post['score']:4} pts | {post['num_comments']:3} comments] "
            f"{post['title'][:55]}"
        )
    print()
    print(f"Next step: python3 generate_traps.py {csv_file}")
    print()


if __name__ == "__main__":
    main()
