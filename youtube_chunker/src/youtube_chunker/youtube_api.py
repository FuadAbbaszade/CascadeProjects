"""Utilities for retrieving channel metadata via the YouTube Data API v3."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests
from .models import VideoEntry

API_BASE = "https://www.googleapis.com/youtube/v3"
DEFAULT_TIMEOUT = 15


class YouTubeApiError(RuntimeError):
    """Raised when an API request to YouTube fails."""


def _api_get(
    endpoint: str,
    params: Dict[str, str],
    api_key: Optional[str] = None,
) -> Dict:
    query_params = dict(params)
    if api_key:
        query_params["key"] = api_key
    else:
        raise YouTubeApiError("No API key available for YouTube API call.")

    response = requests.get(
        f"{API_BASE}/{endpoint}",
        params=query_params,
        timeout=DEFAULT_TIMEOUT,
    )
    if response.status_code != 200:
        raise YouTubeApiError(
            f"YouTube API error {response.status_code}: {response.text.strip()}"
        )
    return response.json()


def _parse_channel_input(channel_input: str) -> Dict[str, str]:
    channel_input = channel_input.strip()
    if channel_input.startswith("http://") or channel_input.startswith("https://"):
        parsed = urlparse(channel_input)
        path = parsed.path.strip("/")
        if path.startswith("channel/"):
            return {"channel_id": path.split("/", maxsplit=1)[1]}
        if path.startswith("user/"):
            return {"username": path.split("/", maxsplit=1)[1]}
        if path.startswith("c/"):
            return {"custom": path.split("/", maxsplit=1)[1]}
        if path.startswith("@"):
            return {"handle": path}
        return {"query": path or channel_input}
    if channel_input.startswith("@"):
        return {"handle": channel_input}
    return {"query": channel_input}


def _resolve_channel_id(
    channel_input: str,
    api_key: Optional[str],
) -> str:
    parsed = _parse_channel_input(channel_input)

    if "channel_id" in parsed and parsed["channel_id"].startswith("UC"):
        return parsed["channel_id"]

    if "username" in parsed:
        data = _api_get(
            "channels",
            {"part": "id", "forUsername": parsed["username"]},
            api_key=api_key,
        )
        items = data.get("items") or []
        if items:
            return items[0]["id"]

    if "handle" in parsed:
        handle_value = parsed["handle"].lstrip("@").lower()
        try:
            handle_data = _api_get(
                "channels",
                {"part": "snippet", "forHandle": parsed["handle"]},
                api_key=api_key,
            )
            handle_items = handle_data.get("items") or []
            if handle_items:
                return handle_items[0]["id"]
        except YouTubeApiError:
            # Silent fallthrough to search fallback below
            pass

        data = _api_get(
            "search",
            {
                "part": "snippet",
                "q": parsed["handle"],
                "type": "channel",
                "maxResults": "5",
            },
            api_key=api_key,
        )
        items = data.get("items") or []
        for item in items:
            snippet = item.get("snippet") or {}
            channel_id = snippet.get("channelId")
            if not channel_id:
                continue
            channel_lookup = _api_get(
                "channels",
                {"part": "snippet", "id": channel_id},
                api_key=api_key,
            )
            channel_items = channel_lookup.get("items") or []
            if not channel_items:
                continue
            custom_url = (
                (channel_items[0].get("snippet") or {}).get("customUrl") or ""
            ).lstrip("@").lower()
            if custom_url == handle_value:
                return channel_id
        if items:
            return items[0]["snippet"]["channelId"]

    if "custom" in parsed:
        # Custom URLs can also be resolved via search.
        data = _api_get(
            "search",
            {
                "part": "snippet",
                "q": parsed["custom"],
                "type": "channel",
                "maxResults": "1",
            },
            api_key=api_key,
        )
        items = data.get("items") or []
        if items:
            return items[0]["snippet"]["channelId"]

    # Fallback to keyword search.
    data = _api_get(
        "search",
        {
            "part": "snippet",
            "q": parsed.get("query", channel_input),
            "type": "channel",
            "maxResults": "1",
        },
        api_key=api_key,
    )
    items = data.get("items") or []
    if not items:
        raise YouTubeApiError("Unable to resolve channel identifier from input.")
    return items[0]["snippet"]["channelId"]


def fetch_channel_videos_with_api(
    channel_input: str,
    api_key: Optional[str],
) -> Tuple[str, List[VideoEntry]]:
    """Return channel title and video list using the YouTube Data API."""

    channel_id = _resolve_channel_id(channel_input, api_key)

    channel_data = _api_get(
        "channels",
        {"part": "snippet,contentDetails", "id": channel_id},
        api_key=api_key,
    )
    items = channel_data.get("items") or []
    if not items:
        raise YouTubeApiError("Channel lookup returned no results.")

    channel_info = items[0]
    channel_title = channel_info.get("snippet", {}).get("title", "youtube_channel")
    uploads_playlist = (
        channel_info.get("contentDetails", {})
        .get("relatedPlaylists", {})
        .get("uploads")
    )
    if not uploads_playlist:
        raise YouTubeApiError("Uploads playlist could not be determined.")

    videos: List[VideoEntry] = []
    page_token: str | None = None

    while True:
        data = _api_get(
            "playlistItems",
            {
                "part": "snippet",
                "playlistId": uploads_playlist,
                "maxResults": "50",
                **({"pageToken": page_token} if page_token else {}),
            },
            api_key=api_key,
        )
        for item in data.get("items", []):
            snippet = item.get("snippet") or {}
            resource = snippet.get("resourceId") or {}
            video_id = resource.get("videoId")
            if not video_id:
                continue
            videos.append(
                VideoEntry(
                    video_id=video_id,
                    url=f"https://www.youtube.com/watch?v={video_id}",
                    title=snippet.get("title"),
                )
            )

        page_token = data.get("nextPageToken")
        if not page_token:
            break

    return channel_title, videos
