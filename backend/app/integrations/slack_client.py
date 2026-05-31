from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError


def fetch_slack_data(token: str, channel_id: str) -> list[dict]:
    """Fetch Slack messages and threads from a channel."""
    items = []
    if not token or not channel_id:
        return items
    try:
        client = WebClient(token=token)
        response = client.conversations_history(channel=channel_id, limit=200)
        messages = response.get("messages", [])
        channel_name = channel_id

        # Try to get channel name
        try:
            info = client.conversations_info(channel=channel_id)
            channel_name = info["channel"].get("name", channel_id)
        except Exception:
            pass

        for msg in messages:
            text = msg.get("text", "").strip()
            if not text:
                continue
            ts = msg.get("ts", "")
            items.append({
                "source": f"Slack #{channel_name}",
                "source_type": "slack",
                "source_url": f"https://slack.com/archives/{channel_id}/p{ts.replace('.', '')}",
                "content": text,
            })
            # Thread replies
            if msg.get("reply_count", 0) > 0:
                try:
                    replies = client.conversations_replies(channel=channel_id, ts=ts)
                    for reply in replies.get("messages", [])[1:]:  # skip parent
                        reply_text = reply.get("text", "").strip()
                        if reply_text:
                            items.append({
                                "source": f"Slack #{channel_name} thread",
                                "source_type": "slack",
                                "source_url": f"https://slack.com/archives/{channel_id}/p{ts.replace('.', '')}",
                                "content": reply_text,
                            })
                except SlackApiError:
                    pass

    except Exception as e:
        print(f"Slack fetch error: {e}")

    return items
