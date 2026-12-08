# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://hypnotube.com/"""

from .common import Extractor, Message
from .. import text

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
        }

        yield Message.Directory, "", data
        yield Message.Url, video_url, text.nameext_from_url(video_url, data)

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
