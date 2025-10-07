"""
Automated Weekly Briefing Script

This script demonstrates how you could automatically collect political news 
for Montenegro, summarise the key developments, format them into a report,
and email the report each Monday. It uses RSS feeds as the data source,
but you can replace `fetch_news()` with a call to a news API or custom 
scraper if preferred. It also uses the built‑in `smtplib` to send 
emails; you'll need to configure your SMTP credentials.

To schedule this script to run every Monday at 09:00, you can either
use a system cron job or Python's `schedule` library. See the
`if __name__ == '__main__'` block for an example using the `schedule` library.
"""

import feedparser
from datetime import datetime, timedelta
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List, Tuple
import logging

# Optional: summarisation using gensim
try:
    from gensim.summarization import summarize
except ImportError:
    summarize = None  # summarisation will fall back to a simple slice

# Set up basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration parameters (edit these to suit your environment)
# ---------------------------------------------------------------------------

# RSS feed URLs to pull news from.  These should point to reliable sources
# covering Montenegrin politics.  The list below has been populated with
# publicly available feeds from major Montenegrin news outlets.  If you
# discover additional feeds in the future, simply append them here.
RSS_FEEDS = [
    # Independent daily newspaper – covers national and regional politics
    "https://www.vijesti.me/rss",
    # Pobjeda, another major daily paper
    "https://rss.pobjeda.me/",
    # Cafe del Montenegro (CdM) news portal
    "https://www.cdm.me/feed/",
    # Portal Analitika – political and economic news
    "https://rss.portalanalitika.me/",
    # Public broadcaster Radio–Television of Montenegro
    "https://rtcg.me/vijesti/rss.html",
    # Balkan Insight – Montenegro section (regional analysis and investigative pieces)
    "https://balkaninsight.com/category/bi/montenegro/feed",
    # You can add more RSS URLs here as needed
]

# Email server configuration. Fill in with your SMTP details.
SMTP_SERVER = "smtp.example.com"
SMTP_PORT = 587  # Typically 587 for TLS
SMTP_USERNAME = "your_username"
SMTP_PASSWORD = "your_password"
FROM_EMAIL = "your_email@example.com"
TO_EMAILS = ["recipient@example.com"]

# Number of sentences to include in the summary per article if summarisation
# library is unavailable. Adjust as needed.
SUMMARY_SENTENCES = 3

# Date range for news collection: last 7 days (adjust as needed)
NEWS_LOOKBACK_DAYS = 7

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def fetch_news(feeds: List[str], days: int = 7) -> List[Tuple[str, str, str]]:
    """
    Fetch news articles from the given RSS feeds published within the
    specified number of days.

    Returns a list of tuples (title, summary, link).
    """
    articles = []
    cutoff_date = datetime.now() - timedelta(days=days)
    for feed_url in feeds:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries:
                # Parse publication date; fall back gracefully
                published = None
                for key in ('published_parsed', 'updated_parsed'):
                    if key in entry:
                        published = datetime(*entry[key][:6])
                        break
                if published and published < cutoff_date:
                    continue
                title = entry.get('title', 'No title')
                summary = entry.get('summary', '')
                link = entry.get('link', '')
                articles.append((title, summary, link))
        except Exception as e:
            logger.warning("Failed to parse feed %s: %s", feed_url, e)
            continue
    return articles


def summarise_text(text: str, max_sentences: int = SUMMARY_SENTENCES) -> str:
    """
    Summarise the provided text. If gensim's summarise function is
    available, use it; otherwise, return the first few sentences.
    """
    if summarize:
        try:
            return summarize(text, word_count=150)
        except ValueError:
            # Text too short for summarisation
            pass
    # Fallback: split into sentences and take the first N
    sentences = text.replace('\n', ' ').split('. ')
    return '. '.join(sentences[:max_sentences]) + ('...' if len(sentences) > max_sentences else '')


def compose_report(articles: List[Tuple[str, str, str]]) -> str:
    """
    Create an HTML report from a list of articles.
    Each article becomes a bullet point with a title, summary, and link.
    """
    html_parts = ["<h2>Weekly Montenegro Political Briefing</h2>",
                  f"<p>Generated on {datetime.now().strftime('%Y-%m-%d')}</p>",
                  "<ul>"]
    for title, summary, link in articles:
        condensed = summarise_text(summary)
        html_parts.append(f"<li><strong>{title}</strong><br>{condensed} <a href='{link}'>Read more</a></li>")
    html_parts.append("</ul>")
    return '\n'.join(html_parts)


def send_email(subject: str, html_body: str, to_emails: List[str]):
    """
    Send an email via SMTP with the given HTML body to the list of recipients.
    """
    message = MIMEMultipart('alternative')
    message['Subject'] = subject
    message['From'] = FROM_EMAIL
    message['To'] = ', '.join(to_emails)

    # Attach HTML part
    message.attach(MIMEText(html_body, 'html'))

    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.sendmail(FROM_EMAIL, to_emails, message.as_string())
            logger.info("Email sent successfully to %s", to_emails)
    except Exception as e:
        logger.error("Failed to send email: %s", e)


def run_weekly_briefing():
    """
    Main workflow: fetch news, build report, and send email.
    """
    logger.info("Fetching news for the last %d days", NEWS_LOOKBACK_DAYS)
    articles = fetch_news(RSS_FEEDS, NEWS_LOOKBACK_DAYS)
    if not articles:
        logger.warning("No recent articles found")
        return
    report_html = compose_report(articles)
    subject = "Montenegro Weekly Political Briefing"
    send_email(subject, report_html, TO_EMAILS)


# ---------------------------------------------------------------------------
# Scheduling: Uncomment one of the following options depending on your
# environment. If using system cron, schedule this script externally and
# call run_weekly_briefing(). If using Python, you can use the schedule
# library as shown below. The provided example runs every Monday at 9 AM.
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    # Option A: direct execution (useful for testing)
    run_weekly_briefing()

    # Option B: use schedule library (uncomment to enable)
    # import schedule
    # schedule.every().monday.at("09:00").do(run_weekly_briefing)
    # while True:
    #     schedule.run_pending()
    #     time.sleep(60)
