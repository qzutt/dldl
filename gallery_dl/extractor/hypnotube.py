# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://hypnotube.com/"""

from .common import Extractor, Message
from .. import text, util

BASE_PATTERN = r"(?:https?://)?(?:www\.)?hypnotube\.com"


class HypnotubeExtractor(Extractor):
    """Base class for hypnotube extractors"""
    category = "hypnotube"
    root = "https://hypnotube.com"


class HypnotubeVideoExtractor(HypnotubeExtractor):
    """Extractor for hypnotube videos"""
    subcategory = "video"
    directory_fmt = ("{category}", "{uploader}")
    filename_fmt = "{id} {title}.{extension}"
    archive_fmt = "{id}"
    pattern = BASE_PATTERN + r"/video/([\w-]+)-(\d+)\.html"
    example = "https://hypnotube.com/video/TITLE-12345.html"

    def items(self):
        slug, video_id = self.groups
        url = f"{self.root}/video/{slug}-{video_id}.html"
        page = self.request(url).text
        info = self._extract_jsonld(page)

        extr = text.extract_from(
            page, page.find('class="submitter-container"'))
        user_url = extr('href="', '"')
        uploader = extr('title="', '"')
        tags = extr('class="sub-label">Tags:</span>', "</div>")
        categories = extr('class="sub-label">Categories:</span>', "</div>")

        video_url, height = self._best_source(page)
        if not video_url:
            video_url = info.get("contentUrl") or text.unescape(
                text.extr(page, '<source src="', '"'))
        stats = info.get("interactionStatistic") or {}

        data = {
            "id"         : text.parse_int(video_id),
            "slug"       : slug,
            "title"      : text.unescape(info.get("name") or ""),
            "description": text.unescape(info.get("description") or ""),
            "date"       : self.parse_datetime_iso(info.get("uploadDate")),
            "duration"   : self._parse_duration(info.get("duration")),
            "views"      : text.parse_int(stats.get("userInteractionCount")),
            "thumbnail"  : info.get("thumbnailUrl"),
            "uploader"   : text.unescape(uploader),
            "uploader_id": text.parse_int(
                user_url.rstrip("/").rpartition("-")[2]),
            "tags"       : self._links(tags),
            "categories" : self._links(categories),
            "height"     : height,
        }

        yield Message.Directory, "", data
        yield Message.Url, video_url, text.nameext_from_url(video_url, data)

    def _best_source(self, page):
        """Return URL and size of the largest video in the player's list

        Logged out, the list has only the 480p version; a logged-in
        account also gets 720p.
        """
        sources = text.extr(page, "sources: [", "]")
        if not sources:
            return None, 0
        try:
            sources = util.json_loads(f"[{sources}]")
        except ValueError:
            return None, 0
        best = max(
            (s for s in sources if isinstance(s, dict) and s.get("src")),
            key=lambda s: text.parse_int(s.get("size")), default=None)
        if best is None:
            return None, 0
        return best["src"], text.parse_int(best.get("size"))

    def _links(self, html):
        return [text.unescape(name).strip()
                for name in text.extract_iter(html, ">", "</a>")
                if name.strip()]

    def _parse_duration(self, value):
        """Parse an ISO 8601 duration like 'PT7M49S' into seconds"""
        if not value:
            return 0
        match = text.re(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?").match(value)
        if not match:
            return 0
        hours, minutes, seconds = (text.parse_int(g) for g in match.groups())
        return hours * 3600 + minutes * 60 + seconds


class HypnotubeListExtractor(HypnotubeExtractor):
    """Base class for hypnotube video lists"""

    def _videos(self, url, data):
        """Queue every video of a list, following its pagination"""
        data["_extractor"] = HypnotubeVideoExtractor

        while True:
            page = self.request(url).text
            for item in text.extract_iter(
                    page, 'class="item-inner-col inner-col">', "</a>"):
                video_url = text.extr(item, 'href="', '"')
                if "/video/" in video_url:
                    data["title"] = text.unescape(
                        text.extr(item, 'title="', '"'))
                    yield Message.Queue, video_url.partition("?")[0], data

            pagination = text.extr(page, 'class="pagination', "</nav>")
            next_url = text.extr(pagination, "rel='next'", ">")
            next_url = text.extr(next_url, "href='", "'")
            if not next_url:
                return
            url = text.urljoin(url, next_url)


class HypnotubePlaylistExtractor(HypnotubeListExtractor):
    """Extractor for hypnotube playlists"""
    subcategory = "playlist"
    pattern = BASE_PATTERN + r"/playlist/(\d+)(?:/([\w-]+))?"
    example = "https://hypnotube.com/playlist/12345/TITLE/"

    def items(self):
        playlist_id, slug = self.groups
        url = f"{self.root}/playlist/{playlist_id}/{slug or ''}"
        if not url.endswith("/"):
            url += "/"
        page = self.request(url).text

        data = {
            "playlist_id": text.parse_int(playlist_id),
            "playlist"   : text.unescape(text.extr(
                page, "<h1>", "</h1>").strip()),
        }
        return self._videos(url, data)


class HypnotubeUserExtractor(HypnotubeListExtractor):
    """Extractor for a hypnotube user's video uploads"""
    subcategory = "user"
    pattern = (BASE_PATTERN +
               r"/(?:user/[\w-]+-|uploads-by-user/)(\d+)/?(?:$|[?#])")
    example = "https://hypnotube.com/user/NAME-12345/"

    def items(self):
        user_id = self.groups[0]
        url = f"{self.root}/uploads-by-user/{user_id}/"
        page = self.request(url).text

        name = text.extr(page, "<h1>", "</h1>").strip()
        data = {
            "uploader_id": text.parse_int(user_id),
            "uploader"   : text.unescape(text.remove_html(
                name.partition("Uploads by ")[2] or name)),
        }
        return self._videos(url, data)
