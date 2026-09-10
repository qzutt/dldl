# -*- coding: utf-8 -*-

# Copyright 2026 Mike Fährmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://coomerfans.com/"""

from .common import Extractor, Message
from .. import text

BASE_PATTERN = r"(?:https?://)?(?:www\.)?coomerfans\.com"


class CoomerfansExtractor(Extractor):
    """Base class for coomerfans extractors"""
    category = "coomerfans"
    root = "https://coomerfans.com"
    directory_fmt = ("{category}", "{service}", "{username}")
    filename_fmt = "{post_id}_{num:>02}.{extension}"
    archive_fmt = "{service}_{user_id}_{post_id}_{num}"

    _user_re = text.re(
        r'href=["\'](?:https?://(?:www\.)?coomerfans\.com)?'
        r'/u/([^/?#]+)/([0-9]+)/([^/"?#]+)').search
    _media_re = text.re(
        r'<(?:img|video|source)\b[^>]*?\b(?:src|data-src)\s*=\s*'
        r'(["\'])(.*?)\1',
    ).finditer
    _media_url_re = text.re(
        r'https?://img[0-9]+\.coomerfans\.com/storage/',
    ).match
    _title_re = text.re(r"<h1\b[^>]*>([\s\S]*?)</h1>").search

    @staticmethod
    def _post_content(page):
        """Return the part of a post page preceding its recommendations."""
        main = text.extr(page, "<main", "</main>")
        if main:
            page = main
        else:
            pos = page.find("<h1")
            if pos >= 0:
                page = page[pos:]

        pos = page.find("More Creators")
        if pos >= 0:
            page = page[:pos]
        return page

    def _media(self, page):
        urls = []
        seen = set()
        for match in self._media_re(page):
            url = text.unescape(match[2])
            if url.startswith("//"):
                url = "https:" + url
            elif url.startswith("/"):
                url = self.root + url
            if self._media_url_re(url) and url not in seen:
                seen.add(url)
                urls.append(url)
        return urls


class CoomerfansPostExtractor(CoomerfansExtractor):
    """Extractor for posts on coomerfans.com"""
    subcategory = "post"
    pattern = (BASE_PATTERN +
               r"/p/([0-9]+)(?:/([0-9]+)/([^/?#]+))?/?(?:[?#]|$)")
    example = "https://coomerfans.com/p/12345678/"

    def items(self):
        post_id, user_id, service = self.groups
        url = f"{self.root}/p/{post_id}/"
        page = self.request(url).text
        post = self._post_content(page)
        user = self._user_re(post)
        if user:
            user_service, page_user_id, username = user.groups()
            if not user_id or user_id == page_user_id:
                service, user_id = user_service, page_user_id
        else:
            username = ""

        title_match = self._title_re(post)
        title = text.unescape(text.remove_html(
            title_match[1])).strip() if title_match else ""
        date_match = text.re(
            r"Added\s+([0-9]{4}-[0-9]{2}-[0-9]{2} "
            r"[0-9]{2}:[0-9]{2}:[0-9]{2} [+-][0-9]{4} UTC)",
        ).search(post)
        date = self.parse_datetime(
            date_match[1], "%Y-%m-%d %H:%M:%S %z UTC",
        ) if date_match else None

        content = ""
        if date_match:
            content = post[date_match.end():]
            end = min((p for p in (
                content.find("<img"), content.find("<video"),
                content.find("<source"),
            ) if p >= 0), default=len(content))
            content = text.unescape(text.remove_html(content[:end]))

        urls = self._media(post)
        if not (user or title_match or date_match or urls):
            raise self.exc.NotFoundError("post")
        data = {
            "post_id"      : text.parse_int(post_id),
            "user_id"      : text.parse_int(user_id),
            "service"      : service or "",
            "username"     : text.unquote(text.unescape(username)),
            "title"        : title,
            "content"      : content,
            "date"         : date,
            "count"        : len(urls),
            "_http_headers": {"Referer": url},
        }

        yield Message.Directory, "", data
        for num, media_url in enumerate(urls, 1):
            data["num"] = num
            yield Message.Url, media_url, text.nameext_from_url(
                media_url, data.copy())


class CoomerfansUserExtractor(CoomerfansExtractor):
    """Extractor for creator posts on coomerfans.com"""
    subcategory = "user"
    pattern = (BASE_PATTERN +
               r"/u/([^/?#]+)/([0-9]+)/([^/?#]+)(?:/?\?([^#]+))?")
    example = "https://coomerfans.com/u/onlyfans/123456/USER"

    _post_re = text.re(r'href=["\'](/p/[0-9]+(?:/[0-9]+/[^/"?#]+)?/?'
                       r'(?:\?[^"#]*)?)["\']').findall

    def items(self):
        service, user_id, username, query = self.groups
        url = f"{self.root}/u/{service}/{user_id}/{username}"
        params = text.parse_query(query)
        params["page"] = text.parse_int(params.get("page"), 1)
        data = {
            "service"   : service,
            "user_id"   : text.parse_int(user_id),
            "username"  : text.unquote(username),
            "_extractor": CoomerfansPostExtractor,
        }
        seen = set()

        while True:
            page = self.request(url, params=params).text
            posts = []
            for path in self._post_re(page):
                post_url = self.root + text.unescape(path)
                if post_url not in seen:
                    seen.add(post_url)
                    posts.append(post_url)

            # Out-of-range pages can be silently clamped to the last page.
            if not posts:
                return
            for post_url in posts:
                yield Message.Queue, post_url, data
            params["page"] += 1
