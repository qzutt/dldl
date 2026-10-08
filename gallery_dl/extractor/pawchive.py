# -*- coding: utf-8 -*-

# Copyright 2026 Mike Fährmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://pawchive.pw/"""

from .common import Extractor, Message
from .kemono import KemonoExtractor, KemonoAPI
from .. import text, util

BASE_PATTERN = r"(?:https?://)?(?:www\.)?pawchive\.(?:pw|st)"
USER_PATTERN = BASE_PATTERN + r"/([^/?#]+)/user/([^/?#]+)"


class PawchiveExtractor(KemonoExtractor):
    """Base class for pawchive extractors"""
    category = "pawchive"
    root = "https://pawchive.pw"
    root_dl = "https://file.pawchive.pw"
    cookies_domain = ".pawchive.pw"
    useragent = util.USERAGENT_GALLERYDL
    request_interval = 1.0
    _default_file_order = ("file", "attachments", "inline")
    _thumbnail_extension = "webp"
    _original_default = True
    _tags_default_empty = True
    _find_inline_hosts = r"pawchive\.(?:pw|st)"

    def __init__(self, match):
        Extractor.__init__(self, match)

    def _init(self):
        super()._init()
        self.api = PawchiveAPI(self)

    def _revisions_get(self, post):
        return self.api.creator_post_revisions(
            post["service"], post["user"], post["id"])

    def _revisions_post(self, post):
        revs = self._revisions_get(post)

        post["revision_id"] = 0
        if not revs:
            post["revision_hash"] = self._revision_hash(post)
            post["revision_index"] = 1
            post["revision_count"] = 1
            return (post,)

        revs.insert(0, post)
        for rev in revs:
            rev["revision_hash"] = self._revision_hash(rev)

        if self.revisions_unique:
            uniq = []
            last = None
            for rev in revs:
                if last != rev["revision_hash"]:
                    last = rev["revision_hash"]
                    uniq.append(rev)
            revs = uniq

        cnt = idx = len(revs)
        for rev in revs:
            rev["revision_index"] = idx
            rev["revision_count"] = cnt
            idx -= 1

        if self.revisions_reverse:
            revs.reverse()

        return revs

    def _revisions_all(self, post):
        post["revision_id"] = 0
        revs = self._revisions_get(post)
        revs.insert(0, post)

        cnt = idx = len(revs)
        for rev in revs:
            rev["revision_hash"] = self._revision_hash(rev)
            rev["revision_index"] = idx
            rev["revision_count"] = cnt
            idx -= 1

        if self.revisions_reverse:
            revs.reverse()

        return revs

    def _revision_hash(self, revision):
        rev = {
            key: revision.get(key)
            for key in (
                "id", "user", "service", "title",
                "content", "embed", "published",
                "edited", "captions", "tags"
            )
        }
        rev["file"] = revision["file"].copy()
        rev["file"].pop("name", None)
        rev["attachments"] = [att.copy() for att in revision["attachments"]]
        for att in rev["attachments"]:
            att.pop("name", None)
        return util.sha1(util.json_dumps(rev))


class PawchiveUserExtractor(PawchiveExtractor):
    """Extractor for all posts from a pawchive user listing"""
    subcategory = "user"
    pattern = USER_PATTERN + r"/?(?:\?([^#]+))?(?:$|\?|#)"
    example = "https://pawchive.pw/SERVICE/user/12345"

    def __init__(self, match):
        self.subcategory = match[1]
        PawchiveExtractor.__init__(self, match)

    def posts(self):
        service, creator_id, query = self.groups
        params = text.parse_query(query)

        return self._expand(self.api.creator_posts(
            service, creator_id,
            params.get("o"), params.get("q"), params.get("tag")))


class PawchivePostExtractor(PawchiveExtractor):
    """Extractor for a single pawchive post"""
    subcategory = "post"
    pattern = USER_PATTERN + r"/post/([^/?#]+)(/revisions?(?:/(\d*))?)?"
    example = "https://pawchive.pw/SERVICE/user/12345/post/12345"

    def __init__(self, match):
        self.subcategory = match[1]
        PawchiveExtractor.__init__(self, match)

    def posts(self):
        service, creator_id, post_id, revision, revision_id = self.groups
        post = self.api.creator_post(service, creator_id, post_id)
        if not revision:
            return (post,)

        self.revisions = False
        revs = self._revisions_all(post)
        if not revision_id:
            return revs

        for rev in revs:
            if str(rev["revision_id"]) == revision_id:
                return (rev,)
        raise self.exc.NotFoundError("revision")


class PawchivePostsExtractor(PawchiveExtractor):
    """Extractor for pawchive post listings"""
    subcategory = "posts"
    pattern = BASE_PATTERN + r"/posts(?:/?\?([^#]+))?"
    example = "https://pawchive.pw/posts"

    def posts(self):
        params = text.parse_query(self.groups[0])
        return self._expand(self.api.posts(
            params.get("o"), params.get("q"), params.get("tag")))


class PawchiveFavoriteExtractor(PawchiveExtractor):
    """Extractor for pawchive favorites"""
    subcategory = "favorite"
    pattern = BASE_PATTERN + r"/(?:account/)?favorites(?:/?\?([^#]+))?"
    example = "https://pawchive.pw/favorites"

    def items(self):
        self.login()

        params = text.parse_query(self.groups[0])
        type = params.get("type") or self.config("favorites") or "artist"

        sort = params.get("sort")
        order = params.get("order") or "desc"

        if type == "artist":
            users = self.api.account_favorites("artist")

            if not sort:
                sort = "updated"
            users.sort(
                key=lambda x: x[sort] or util.NONE,
                reverse=(order == "desc")
            )

            for user in users:
                user["_extractor"] = PawchiveUserExtractor
                url = f"{self.root}/{user['service']}/user/{user['id']}"
                yield Message.Queue, url, user

        elif type == "post":
            posts = self.api.account_favorites("post")

            if not sort:
                sort = "faved_seq"
            posts.sort(
                key=lambda x: x[sort] or util.NONE,
                reverse=(order == "desc")
            )

            for post in posts:
                post["_extractor"] = PawchivePostExtractor
                url = (f"{self.root}/{post['service']}/user/"
                       f"{post['user']}/post/{post['id']}")
                yield Message.Queue, url, post

    def login(self):
        username, password = self._get_auth_info()
        if username:
            self.cookies_update(self.cache(
                self._login_impl, username, password,
                _exp=3650*86400, _mem=False))

    def _login_impl(self, username, password):
        self.log.info("Logging in as %s", username)

        url = self.root + "/account/login"
        data = {"username": username, "password": password}

        response = self.request(url, method="POST", data=data, fatal=False)
        if response.status_code >= 400 or not response.history:
            msg = '"Username or password is incorrect"'
            raise self.exc.AuthenticationError(msg)

        return {c.name: c.value for c in response.history[0].cookies}


class PawchiveArtistsExtractor(PawchiveExtractor):
    """Extractor for pawchive artists"""
    subcategory = "artists"
    pattern = BASE_PATTERN + r"/artists(?:\?([^#]+))?"
    example = "https://pawchive.pw/artists"

    def items(self):
        users = self.api.creators()
        params = text.parse_query(self.groups[0])

        if params.get("service"):
            service = params["service"].lower()
            users = [
                user for user in users
                if user["service"] == service
            ]

        if params.get("q"):
            q = params["q"].lower()
            users = [
                user for user in users
                if q in user["name"].lower()
            ]

        sort = params.get("sort_by") or "favorited"
        order = params.get("order") or "desc"
        users.sort(
            key=lambda user: user[sort] or util.NONE,
            reverse=(order != "asc"),
        )

        for user in users:
            user["_extractor"] = PawchiveUserExtractor
            url = f"{self.root}/{user['service']}/user/{user['id']}"
            yield Message.Queue, url, user


class PawchiveAPI(KemonoAPI):
    """Interface for the Pawchive API

    https://pawchive.pw/api/swagger_schema
    """

    _endpoint_file = "/v1/search_hash/"
    _endpoint_creator_posts = "/v1/{service}/user/{creator_id}"
    _endpoint_posts_key = None

    def __init__(self, extractor):
        self.extractor = extractor
        self.root = extractor.root + "/api"
        self.headers = {}
