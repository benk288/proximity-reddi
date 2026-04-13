"""
Trap Post Generator for Product Validation

Reads the scraped Reddit housing data, identifies the highest-engagement
pain points, and generates 5 trap posts optimized for engagement +
lead generation.

Usage:
    python3 generate_traps.py washu_housing.csv
    python3 generate_traps.py washu_housing.csv --no-ai   # skip Claude, just show analysis
"""

import argparse
import csv
import os
import sys
from collections import Counter

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


# Pain point categories and their keyword signals
PAIN_CATEGORIES = {
    "price_outrage": [
        "expensive", "overpriced", "cost", "price", "afford", "money",
        "budget", "cheap", "paying", "fees", "scam", "rip off", "worth",
        "$", "thousand", "semester", "year",
    ],
    "landlord_issues": [
        "landlord", "property manager", "maintenance", "repair", "fix",
        "broken", "mold", "pest", "roach", "mice", "rat", "respond",
        "unresponsive", "deposit", "security deposit", "slumlord",
    ],
    "search_frustration": [
        "where to find", "how to find", "looking for", "apartment hunt",
        "searching", "hard to find", "no idea", "lost", "help me find",
        "recommendations", "suggestions", "where do",
    ],
    "roommate_drama": [
        "roommate", "room mate", "living with", "messy", "loud", "noise",
        "conflict", "clean", "share", "splitting",
    ],
    "scam_fear": [
        "scam", "fake", "fraud", "sketchy", "suspicious", "legit",
        "legitimate", "trust", "wire", "catfish", "too good to be true",
    ],
    "on_campus_complaints": [
        "dorm", "south 40", "reslife", "residential life", "required",
        "forced", "meal plan", "ra ", "dining", "village",
    ],
    "sublet_chaos": [
        "sublet", "sublease", "summer", "abroad", "break lease",
        "take over", "transfer lease",
    ],
    "location_safety": [
        "safe", "safety", "crime", "dangerous", "sketchy area",
        "neighborhood", "walk", "night", "parking",
    ],
}


def load_posts(csv_path):
    """Load posts from CSV file."""
    posts = []
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row["score"] = int(row["score"])
            row["comments"] = int(row["comments"])
            row["engagement"] = row["score"] + row["comments"]
            posts.append(row)
    return posts


def categorize_post(post):
    """Determine which pain categories a post belongs to."""
    text = (
        post["title"].lower()
        + " "
        + post.get("body", "").lower()
        + " "
        + post.get("top_comment_1", "").lower()
    )
    categories = []
    for category, keywords in PAIN_CATEGORIES.items():
        if any(kw in text for kw in keywords):
            categories.append(category)
    return categories


def analyze_posts(posts):
    """Analyze posts and return engagement data by pain category."""
    category_stats = {}

    for post in posts:
        categories = categorize_post(post)
        for cat in categories:
            if cat not in category_stats:
                category_stats[cat] = {
                    "total_posts": 0,
                    "total_engagement": 0,
                    "avg_engagement": 0,
                    "top_posts": [],
                }
            stats = category_stats[cat]
            stats["total_posts"] += 1
            stats["total_engagement"] += post["engagement"]
            stats["top_posts"].append(post)

    # Calculate averages and sort top posts
    for cat, stats in category_stats.items():
        if stats["total_posts"] > 0:
            stats["avg_engagement"] = (
                stats["total_engagement"] / stats["total_posts"]
            )
        stats["top_posts"].sort(key=lambda p: p["engagement"], reverse=True)
        stats["top_posts"] = stats["top_posts"][:5]  # Keep top 5

    return category_stats


def print_analysis(category_stats):
    """Print the analysis report."""
    print("\n" + "=" * 70)
    print("  PAIN POINT ANALYSIS")
    print("=" * 70)

    # Sort categories by average engagement
    sorted_cats = sorted(
        category_stats.items(),
        key=lambda x: x[1]["avg_engagement"],
        reverse=True,
    )

    for rank, (cat, stats) in enumerate(sorted_cats, 1):
        label = cat.replace("_", " ").title()
        print(
            f"\n  #{rank} {label}"
            f"  |  {stats['total_posts']} posts"
            f"  |  avg engagement: {stats['avg_engagement']:.0f}"
            f"  |  total: {stats['total_engagement']}"
        )
        print(f"  {'─' * 60}")
        for p in stats["top_posts"][:3]:
            print(
                f"    [{p['score']:4} pts | {p['comments']:3}c] "
                f"{p['title'][:50]}"
            )

    return sorted_cats


def generate_traps_with_claude(sorted_cats, posts):
    """Use Claude API to generate 5 trap posts based on the analysis."""
    try:
        import anthropic
    except ImportError:
        print("\nanthropic package not installed. Run: pip3 install anthropic")
        return None

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("\nANTHROPIC_API_KEY not set in .env — skipping AI generation.")
        print("Add it to your .env file to auto-generate trap posts.")
        return None

    # Build context from top posts
    context_lines = []
    for cat, stats in sorted_cats[:5]:
        label = cat.replace("_", " ").title()
        context_lines.append(f"\n## {label} (avg engagement: {stats['avg_engagement']:.0f})")
        for p in stats["top_posts"][:3]:
            context_lines.append(
                f"- [{p['score']}pts, {p['comments']}comments] \"{p['title']}\""
            )
            if p.get("body"):
                context_lines.append(f"  Body: {p['body'][:300]}")
            if p.get("top_comment_1"):
                context_lines.append(f"  Top comment: {p['top_comment_1'][:200]}")

    analysis_context = "\n".join(context_lines)

    # Also include some raw high-engagement posts
    top_overall = sorted(posts, key=lambda p: p["engagement"], reverse=True)[:10]
    raw_posts = []
    for p in top_overall:
        raw_posts.append(
            f"- [{p['score']}pts, {p['comments']}c] \"{p['title']}\"\n"
            f"  {p.get('body', '')[:200]}"
        )
    raw_context = "\n".join(raw_posts)

    prompt = f"""You are an expert at product validation through Reddit engagement.
I'm validating a housing/apartment product for university students. I scraped a university
subreddit and analyzed which housing pain points generate the most engagement.

Here is my analysis of the top pain point categories by engagement:

{analysis_context}

Here are the top 10 highest-engagement posts overall:

{raw_context}

Based on this REAL DATA, generate exactly 5 Reddit trap posts. Each post should:

1. Target a DIFFERENT pain point category (use the top 5 by engagement)
2. Be written as a genuine student experiencing the pain point (first person, casual tone)
3. Have a title that's slightly controversial or emotionally charged (drives clicks)
4. Have a body that's 3-5 sentences, authentic-sounding, ends with a question to drive comments
5. NOT mention any product or solution — purely describing the problem
6. Include specific details from the real posts to sound authentic (building names, landlord
   patterns, price ranges, etc.)

For each post, also provide:
- TARGET CATEGORY: which pain point it targets
- ENGAGEMENT PREDICTION: estimated upvotes based on similar posts in the data
- LEAD STRATEGY: how to convert commenters into DM conversations for validation
- FOLLOW-UP TIMING: when to respond to comments (based on the hit-and-run OP lesson)
- GREEN FLAGS: what commenter signals indicate a high-intent lead
- RED FLAGS: what signals indicate sarcasm, trolling, or low intent

Format each post clearly with headers. Make them ready to copy-paste into Reddit."""

    client = anthropic.Anthropic(api_key=api_key)
    print("\n  Generating trap posts with Claude...\n")

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}],
    )

    return message.content[0].text


def generate_traps_locally(sorted_cats):
    """Generate basic trap post templates without AI."""
    templates = {
        "price_outrage": {
            "title": "Am I getting scammed or is housing here actually this expensive?",
            "body": (
                "Just did the math on what I'm paying for on-campus housing "
                "vs what people are paying off-campus and I'm genuinely confused. "
                "I'm paying like ${on_campus}/semester and my friend is splitting "
                "a 2BR for way less. Is everyone else just accepting this or am I "
                "missing something? How did you figure out off-campus?"
            ),
            "strategy": "DM anyone who shares specific price comparisons — they've already done research and are high-intent.",
        },
        "landlord_issues": {
            "title": "Which landlords/property managers should I absolutely avoid?",
            "body": (
                "Starting to look at off-campus places for next year and I've heard "
                "some horror stories. What's everyone's experience been? How do you "
                "even vet a landlord before signing a lease? Half these property companies "
                "don't even have real websites."
            ),
            "strategy": "DM people who name specific landlords — they have direct experience and are likely still dealing with the pain.",
        },
        "search_frustration": {
            "title": "How tf did you find your off-campus apartment?",
            "body": (
                "Sophomore trying to figure out housing for next year and I'm genuinely "
                "lost. The listings I've found feel outdated, and every time I ask someone "
                "they just say 'oh my friend knew someone.' Is there seriously no better "
                "way to find housing near campus? What did you use?"
            ),
            "strategy": "DM anyone who describes a painful search process — they'd pay for a better solution.",
        },
        "scam_fear": {
            "title": "Almost got scammed looking for an apartment — how do you know what's legit?",
            "body": (
                "Was looking at listings and found what seemed like an amazing deal. "
                "Turns out the 'landlord' wanted me to wire money before seeing the place. "
                "How are you supposed to tell what's real? Especially for people who can't "
                "visit in person. Has anyone else run into this?"
            ),
            "strategy": "DM international students or anyone who can't visit — they're the most vulnerable and highest-intent.",
        },
        "sublet_chaos": {
            "title": "Anyone else trying to find a sublet for summer and losing their mind?",
            "body": (
                "Going abroad in the fall and need someone to take over my lease for the "
                "summer. Posted in a few places and got zero responses. Meanwhile I see "
                "people desperately looking for summer housing. Why is there no easy way "
                "to connect? What's everyone using?"
            ),
            "strategy": "DM both subletters AND people looking — you're matching supply and demand, both sides are leads.",
        },
        "on_campus_complaints": {
            "title": "Is it worth moving off campus or am I overthinking it?",
            "body": (
                "Junior year is coming up and I'm debating whether to stay on campus or "
                "move off. The price difference is insane but I'm worried about being "
                "disconnected from everything. For those who moved off — do you regret it? "
                "What do you wish someone told you before making the switch?"
            ),
            "strategy": "DM people on the fence — they're at the decision point and need the most help.",
        },
        "roommate_drama": {
            "title": "Roommate situation is making me want to break my lease — anyone dealt with this?",
            "body": (
                "Signed a lease with someone I thought I knew and it's been a nightmare. "
                "Not going to go into details but wondering if anyone has successfully "
                "gotten out of a shared lease situation. What are my options? Has anyone "
                "found a replacement roommate mid-year?"
            ),
            "strategy": "DM people sharing frustrations — they're actively looking for alternatives and may need a new place.",
        },
        "location_safety": {
            "title": "Which neighborhoods near campus are actually safe to live in?",
            "body": (
                "Looking at apartments in the area and I keep getting mixed signals about "
                "which streets and neighborhoods are safe. Some people say U-City is fine, "
                "others say stay away from certain blocks. Can someone give me a real "
                "breakdown? Especially for walking home at night."
            ),
            "strategy": "DM anyone giving detailed neighborhood advice — they know the area and may be looking or have recently searched.",
        },
    }

    print("\n" + "=" * 70)
    print("  GENERATED TRAP POSTS (based on pain point analysis)")
    print("=" * 70)

    # Pick top 5 categories
    used = 0
    for cat, stats in sorted_cats:
        if used >= 5:
            break
        if cat not in templates:
            continue

        t = templates[cat]
        label = cat.replace("_", " ").title()
        print(f"\n{'─' * 70}")
        print(f"  TRAP #{used + 1} — targets: {label}")
        print(f"  (based on {stats['total_posts']} posts, avg engagement: {stats['avg_engagement']:.0f})")
        print(f"{'─' * 70}")
        print(f"\n  TITLE: {t['title']}\n")
        print(f"  BODY:")
        # Word wrap the body
        words = t["body"].split()
        line = "    "
        for word in words:
            if len(line) + len(word) + 1 > 75:
                print(line)
                line = "    " + word
            else:
                line += " " + word if line.strip() else word
        if line.strip():
            print(line)
        print(f"\n  LEAD STRATEGY: {t['strategy']}")
        used += 1

    return used


def main():
    parser = argparse.ArgumentParser(
        description="Generate trap posts from scraped Reddit data"
    )
    parser.add_argument(
        "csv_file",
        help="Path to the CSV file from scraper.py",
    )
    parser.add_argument(
        "--no-ai",
        action="store_true",
        help="Skip Claude API — just show analysis and use templates",
    )
    parser.add_argument(
        "--output",
        default="trap_posts.txt",
        help="Output file for generated posts (default: trap_posts.txt)",
    )
    args = parser.parse_args()

    if not os.path.exists(args.csv_file):
        print(f"\nFile not found: {args.csv_file}")
        print("Run scraper.py first to generate the CSV.\n")
        sys.exit(1)

    posts = load_posts(args.csv_file)
    print(f"\n  Loaded {len(posts)} posts from {args.csv_file}")

    category_stats = analyze_posts(posts)
    sorted_cats = print_analysis(category_stats)

    if args.no_ai:
        generate_traps_locally(sorted_cats)
    else:
        result = generate_traps_with_claude(sorted_cats, posts)
        if result:
            print(result)

            # Save to file
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(result)
            print(f"\n  Saved to {args.output}")
        else:
            print("\n  Falling back to template-based generation...\n")
            generate_traps_locally(sorted_cats)

    print(f"\n{'=' * 70}")
    print("  ENGAGEMENT TIPS (from the Mom Test / Reddit playbook)")
    print("=" * 70)
    print("""
  1. RESPOND FAST: Reply to comments within 30-60 min of posting.
     Mods flag "hit-and-run OPs" who post and ghost.

  2. USE TWO ACCOUNTS: One to post, one to seed initial engagement
     (first comment, upvote). Don't let either account look promotional.

  3. POST TIMING: Best times for university subs: Sunday evening,
     Monday morning, Wednesday evening.

  4. DM STRATEGY: Wait until someone comments 2-3 times showing
     real frustration. Then DM: "Hey saw your comment about [X],
     dealing with the same thing. Mind if I ask a few questions?"

  5. GREEN FLAGS (high-intent leads):
     - Shares specific dollar amounts or landlord names
     - Asks follow-up questions
     - Says "I wish there was..." or "someone should make..."
     - Currently apartment hunting (mentions timeline)

  6. RED FLAGS (skip these):
     - One-word sarcastic responses
     - "Just use [existing tool]" dismissals
     - Account < 30 days old (might be a bot)
     - Only posts memes / jokes
""")


if __name__ == "__main__":
    main()
