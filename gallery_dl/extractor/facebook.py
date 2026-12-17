# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://www.facebook.com/"""

from .common import Extractor, Message, Dispatch
from .. import text, util

BASE_PATTERN = r"(?:https?://)?(?:[\w-]+\.)?facebook\.com"
USER_PATTERN = (BASE_PATTERN +
                r"/(?!media/|photo/|photo.php|watch/|permalink.php)"
                r"(?:profile\.php\?id=|people/[^/?#]+/)?([^/?&#]+)")

QUERIES = (
    "ProfileCometTilesFeedPaginationQuery",
    "ProfileCometFeaturedHighlightsViewPaginationQuery",
)

QUERY_MODULES = {
    "ProfileCometFeaturedHighlightsViewPaginationQuery":
        "ProfileCometTileFeaturedHighlightsView.react",
}


class FacebookExtractor(Extractor):
    """Base class for Facebook extractors"""
    category = "facebook"
    root = "https://www.facebook.com"
    directory_fmt = ("{category}", "{username}",
                     "{title[:220]}{set_id:? (/)/}")
    filename_fmt = "{id}.{extension}"
    archive_fmt = "{id}.{extension}"

    def _init(self):
        headers = self.session.headers
        headers["Accept"] = (
            "text/html,application/xhtml+xml,application/xml;q=0.9,"
            "image/avif,image/webp,image/png,image/svg+xml,*/*;q=0.8"
        )
        headers["Sec-Fetch-Dest"] = "empty"
        headers["Sec-Fetch-Mode"] = "navigate"
        headers["Sec-Fetch-Site"] = "same-origin"

        self.fallback_retries = self.config("fallback-retries", 2)
        if self.fallback_retries < 0:
            self.fallback_retries = float("inf")
        self.videos = self.config("videos", True)
        self.author_followups = self.config("author-followups", False)
        self._detect_jump = True

    def decode_all(self, txt):
        return text.unescape(
            txt.encode().decode("unicode_escape")
            .encode("utf_16", "surrogatepass").decode("utf_16")
        ).replace("\\/", "/")

    def parse_set_page(self, set_page):
        directory = {
            "set_id": text.extr(
                set_page, '"mediaSetToken":"', '"'
            ) or text.extr(
                set_page, '"mediasetToken":"', '"'
            ),
            "username": self.decode_all(
                text.extr(
                    set_page, '"user":{"__isProfile":"User","name":"', '","'
                ) or text.extr(
                    set_page, '"actors":[{"__typename":"User","name":"', '","'
                )
            ),
            "user_id": text.extr(
                set_page, '"owner":{"__typename":"User","id":"', '"'
            ),
            "user_pfbid": "",
            "title": text.extr(set_page, '"title":{"', '}'),
            "first_photo_id": text.extr(
                set_page,
                '{"__typename":"Photo","__isMedia":"Photo","',
                '","creation_story"'
            ).rsplit('"id":"', 1)[-1] or
            text.extr(
                set_page, '{"__typename":"Photo","id":"', '"'
            )
        }

        if t := directory["title"]:
            try:
                directory["title"] = util.json_loads(f'{{"{t}}}').get("text")
            except Exception as exc:
                self.log.debug("Failed to extract 'title' metadata")
                self.log.traceback(exc)
        if directory["user_id"].startswith("pfbid"):
            directory["user_pfbid"] = directory["user_id"]
            directory["user_id"] = (
                text.extr(
                    set_page, '"actors":[{"__typename":"User","id":"', '"') or
                text.extr(
                    set_page, '"userID":"', '"') or
                directory["set_id"].split(".")[1])

        return directory

    def parse_photo_page(self, photo_page):
        photo = {
            "id": text.extr(
                photo_page, '"__isNode":"Photo","id":"', '"'
            ),
            "set_id": text.extr(
                photo_page,
                '"url":"https:\\/\\/www.facebook.com\\/photo\\/?fbid=',
                '"'
            ).rsplit("&set=", 1)[-1],
            "username": self.decode_all(text.extr(
                photo_page, '"owner":{"__typename":"User","name":"', '"'
            )),
            "user_id": text.extr(
                photo_page, '"owner":{"__typename":"User","id":"', '"'
            ),
            "user_pfbid": "",
            "caption": self.decode_all(text.extr(
                photo_page,
                '"message":{"delight_ranges"',
                '"},"message_preferred_body"'
            ).rsplit('],"text":"', 1)[-1]),
            "date": self.parse_timestamp(
                text.extr(photo_page, '\\"publish_time\\":', ',') or
                text.extr(photo_page, '"created_time":', ',')
            ),
            "url": self.decode_all(text.extr(
                photo_page, ',"image":{"uri":"', '","'
            )),
            "next_photo_id": text.extr(
                photo_page,
                '"nextMediaAfterNodeId":{"__typename":"Photo","id":"',
                '"'
            ) or text.extr(
                photo_page,
                '"nextMedia":{"edges":[{"node":{"__typename":"Photo","id":"',
                '"'
            ),
        }

        if photo["user_id"].startswith("pfbid"):
            photo["user_pfbid"] = photo["user_id"]
            photo["user_id"] = text.extr(
                photo_page, r'\"content_owner_id_new\":\"', r'\"')

        if not photo["next_photo_id"]:
            photo["_next_video"] = True
            photo["next_photo_id"] = text.extr(
                photo_page,
                '"nextMedia":{"edges":[{"node":{"__typename":"Video","id":"',
                '"')

        text.nameext_from_url(photo["url"], photo)

        photo["followups_ids"] = []
        for comment_raw in text.extract_iter(
            photo_page, '{"node":{"id"', '"cursor":null}'
        ):
            if ('"is_author_original_poster":true' in comment_raw and
                    '{"__typename":"Photo","id":"' in comment_raw):
                photo["followups_ids"].append(text.extr(
                    comment_raw,
                    '{"__typename":"Photo","id":"',
                    '"'
                ))

        return photo

    def parse_post_page(self, post_page):
        first_photo_url = text.extr(
            text.extr(
                post_page, '"__isMedia":"Photo"', '"target_group"'
            ), '"url":"', ','
        ).replace("\\/", "/").rstrip('"}')

        if post_page.count('"__isMedia":"Photo"') > 2:
            post = {
                "set_id": text.extr(post_page, '{"mediaset_token":"', '"') or
                text.extr(first_photo_url, 'set=', '"').rsplit("&", 1)[0]
            }
        else:
            post = {"set_id": None}

        txt = text.extr(post_page, ',"text":"', '"},')
        post["post_text"] = util.json_loads(f'"{txt}"')
        post["post_photo"] = first_photo_url
        return post

    def parse_video_page(self, video_page):
        user = text.extr(
            video_page,
            '"video_owner":{"__typename":"User",',
            '],',
        ) or text.extr(
            video_page,
            '"media":{"__typename":"Video","owner":{"__typename":"User",',
            '},',
        )

        video = {
            "id": text.extr(
                video_page, '\\"video_id\\":\\"', '\\"'
            ),
            "date": self.parse_timestamp(text.extr(
                video_page, '\\"publish_time\\":', ','
            )),
            "username": self.decode_all(text.extr(user, '"name":"', '","')),
            "user_id": text.extr(user, '"id":"', '"'),
            "type": "video",
        }

        first_video_raw = text.extr(
            video_page, '"permalink_url"', '\\/Period>\\u003C\\/MPD>'
        )

        audio = {
            **video,
            "url": self.decode_all(text.extr(
                text.extr(
                    first_video_raw,
                    "AudioChannelConfiguration",
                    "BaseURL>\\u003C"
                ),
                "BaseURL>", "\\u003C\\/"
            )),
            "type": "audio"
        }

        video["urls"] = {}

        for raw_url in text.extract_iter(
            first_video_raw, 'FBQualityLabel=\\"', '\\u003C\\/BaseURL>'
        ):
            resolution = raw_url.split('\\"', 1)[0]
            video["urls"][resolution] = self.decode_all(
                raw_url.split('BaseURL>', 1)[1]
            )

        if video["urls"]:
            video["url"] = max(
                video["urls"].items(),
                key=lambda x: text.parse_int(x[0][:-1])
            )[1]

            text.nameext_from_url(video["url"], video)
            audio["filename"] = video["filename"]
            audio["extension"] = "m4a"
        elif url := text.extr(video_page, '"browser_native_hd_url":"', '"'):
            video["url"] = util.json_loads(f'"{url}"')
            text.nameext_from_url(video["url"], video)

        return video, audio

    def _iter_json_dicts(self, obj):
        if isinstance(obj, dict):
            yield obj
            for value in obj.values():
                yield from self._iter_json_dicts(value)
        elif isinstance(obj, list):
            for value in obj:
                yield from self._iter_json_dicts(value)

    def _iter_story_highlights(self, data):
        for obj in self._iter_json_dicts(data):
            if (obj.get("__typename") == "StoryHighlightContainer" and
                    obj.get("id")):
                yield obj

    def _iter_json_scripts(self, page, needle):
        for script in text.extract_iter(
                page, '<script type="application/json"', "</script>"):
            if needle not in script:
                continue
            try:
                yield util.json_loads(script.partition(">")[2])
            except Exception:
                pass

    def _find_json_dict(self, page, needle, *keys):
        for data in self._iter_json_scripts(page, needle):
            for obj in self._iter_json_dicts(data):
                if all(key in obj for key in keys):
                    return obj

    def parse_story_page(self, page):
        bucket = self._find_json_dict(
            page, "unified_stories_with_notes",
            "unified_stories_with_notes", "story_bucket_owner")
        if not bucket:
            return ()

        owner = bucket["story_bucket_owner"] or {}
        edges = (bucket["unified_stories_with_notes"] or {}).get("edges")

        stories = []
        for edge in edges or ():
            node = edge.get("node") or {}
            message = node.get("message")
            if isinstance(message, dict):
                message = message.get("text")

            data = {
                "set_id"    : bucket.get("id", ""),
                "title"     : bucket.get("name", ""),
                "username"  : owner.get("name", ""),
                "user_id"   : owner.get("id", ""),
                "user_pfbid": "",
                "story_id"  : node.get("id", ""),
                "post_id"   : node.get("post_id", ""),
                "date"      : self.parse_timestamp(node.get("creation_time")),
                "caption"   : message or "",
            }

            for attachment in node.get("attachments") or ():
                media = attachment.get("media") or {}
                typename = media.get("__typename")
                if typename == "Photo":
                    url = (media.get("image") or {}).get("uri")
                elif typename == "Video" and self.videos:
                    url = self._story_video_url(media)
                else:
                    continue
                if not url:
                    continue

                story = {
                    **data,
                    "id"  : media.get("id") or data["post_id"],
                    "type": typename.lower(),
                }
                text.nameext_from_url(url, story)

                if story["extension"] == "avif":
                    # actual format is in 'stp', e.g. 'stp=dst-jpg_...'
                    query = text.parse_query(url.partition("?")[2])
                    stp = query.get("stp", "")
                    ext = stp.partition("dst-")[2].partition("_")[0]
                    if ext:
                        story["extension"] = ext

                if typename == "Video" and self.videos == "ytdl":
                    url = "ytdl:" + (media.get("permalink_url") or
                                     f"{self.root}/watch/?v={story['id']}")

                story["url"] = url
                stories.append(story)

        for num, story in enumerate(stories, 1):
            story["num"] = num
            story["count"] = len(stories)
        return stories

    def _story_video_url(self, media):
        result = ((media.get("videoDeliveryResponseFragment") or {})
                  .get("videoDeliveryResponseResult") or {})
        urls = {}
        for entry in result.get("progressive_urls") or ():
            quality = (entry.get("metadata") or {}).get("quality")
            if quality not in urls and entry.get("progressive_url"):
                urls[quality] = entry["progressive_url"]
        return urls.get("HD") or urls.get("SD") or media.get("playable_url")

    def photo_page_request_wrapper(self, url, **kwargs):
        LEFT_OFF_TXT = "" if url.endswith("&set=") else (
            "\nYou can use this URL to continue from "
            "where you left off (added \"&setextract\"): "
            "\n" + url + "&setextract"
        )

        res = self.request(url, **kwargs)

        if res.url.startswith(self.root + "/login"):
            raise self.exc.AuthRequired(
                message=("You must be logged in to continue viewing images." +
                         LEFT_OFF_TXT))

        if b'{"__dr":"CometErrorRoot.react"}' in res.content:
            raise self.exc.AbortExtraction(
                "You've been temporarily blocked from viewing images.\n"
                "Please try using a different account, "
                "using a VPN or waiting before you retry." + LEFT_OFF_TXT)

        return res

    def extract_set(self, set_data):
        set_id = set_data["set_id"]
        all_photo_ids = [set_data["first_photo_id"]]
        videos = set()

        retries = 0
        i = 0

        while i < len(all_photo_ids):
            photo_id = all_photo_ids[i]
            if photo_id in videos:
                photo_url = (f"{self.root}/{set_data['user_id']}/videos/"
                             f"{set_id}/{photo_id}")
            else:
                photo_url = f"{self.root}/photo/?fbid={photo_id}&set={set_id}"
            photo_page = self.photo_page_request_wrapper(photo_url).text

            photo = self.parse_photo_page(photo_page)
            photo["num"] = i + 1

            if self.author_followups:
                for followup_id in photo["followups_ids"]:
                    if followup_id not in all_photo_ids:
                        self.log.debug(
                            "Found a followup in comments: %s", followup_id
                        )
                        all_photo_ids.append(followup_id)

            if photo["url"]:
                retries = 0
                photo.update(set_data)
                yield Message.Directory, "", photo
                yield Message.Url, photo["url"], photo
            elif photo_id not in videos:
                if retries < self.fallback_retries and self._interval_429:
                    seconds = self._interval_429(retries + 1)
                    self.log.warning(
                        "Failed to find photo download URL for %s. "
                        "Retrying in %s seconds.", photo_url, seconds,
                    )
                    self.wait(seconds=seconds, reason="429 Too Many Requests")
                    retries += 1
                    continue
                else:
                    self.log.error(
                        "Failed to find photo download URL for " + photo_url +
                        ". Skipping."
                    )
                    retries = 0

            if not photo["next_photo_id"]:
                self.log.debug(
                    "Can't find next image in the set. "
                    "Extraction is over."
                )
            elif photo["next_photo_id"] in all_photo_ids:
                if photo["next_photo_id"] != photo["id"]:
                    self.log.debug(
                        "Detected a loop in the set, it's likely finished. "
                        "Extraction is over."
                    )
            elif self._detect_jump and not set_id.startswith('pcb.') and \
                    photo_id not in videos and photo["id"] and \
                    (int(photo["next_photo_id"]) >> 1) > int(photo["id"]) :
                self.log.info(
                    "Detected possible jump to the beginning of the set. "
                    "(%s -> %s)", photo["id"], photo["next_photo_id"])
                if self.config("loop", True):
                    all_photo_ids.append(photo["next_photo_id"])
            else:
                all_photo_ids.append(photo["next_photo_id"])
                if photo.get("_next_video"):
                    videos.add(photo["next_photo_id"])

            i += 1

    def _extract_profile_page(self, url):
        for _ in range(self.fallback_retries + 1):
            page = self.request(url).text

            if page.find('>Page Not Found</title>', 0, 3000) > 0:
                break
            if ('"props":{"title":"This content isn\'t available right now"' in
                    page):
                raise self.exc.AuthRequired(
                    "authenticated cookies", "profile",
                    "This content isn't available right now")

            set_id = self._extract_profile_set_id(page)
            user = self._extract_profile_user(page)
            if set_id or user:
                user["set_id"] = set_id
                return user

            self.log.debug("Got empty profile photos page, retrying...")
        return {}

    def _extract_profile_set_id(self, profile_photos_page):
        set_ids_raw = text.extr(
            profile_photos_page, '"pageItems"', '"page_info"'
        )

        set_id = text.extr(
            set_ids_raw, 'set=', '"'
        ).rsplit("&", 1)[0] or text.extr(
            set_ids_raw, '\\/photos\\/', '\\/'
        )

        return set_id

    def _extract_profile_user(self, page):
        data = text.extr(page, '","user":{"', '},"viewer":{')

        user = None
        try:
            user = util.json_loads(f'{{"{data}}}')
            if user["id"].startswith("pfbid"):
                user["user_pfbid"] = user["id"]
                user["id"] = text.extr(page, '"userID":"', '"')
            user["username"] = (text.extr(page, '"userVanity":"', '"') or
                                text.extr(page, '"vanity":"', '"'))
            user["profile_tabs"] = [
                edge["node"]
                for edge in (user["profile_tabs"]["profile_user"]
                             ["timeline_nav_app_sections"]["edges"])
            ]

            if bio := text.extr(page, '"best_description":{"text":"', '"'):
                user["biography"] = self.decode_all(bio)
            elif (pos := page.find(
                    '"__module_operation_ProfileCometTileView_profileT')) >= 0:
                user["biography"] = self.decode_all(text.rextr(
                    page, '"text":"', '"', pos))
            else:
                user["biography"] = text.unescape(text.remove_html(text.extr(
                    page, "</span></span></h2>", "<ul>")))
        except Exception:
            if user is None:
                self.log.debug("Failed to extract user data: %s", data)
                user = {}
        return user


class FacebookPhotoExtractor(FacebookExtractor):
    """Base class for Facebook Photo extractors"""
    subcategory = "photo"
    pattern = (BASE_PATTERN +
               r"/(?:[^/?#]+/photos/[^/?#]+/|photo(?:.php)?/?\?"
               r"(?:[^&#]+&)*fbid=)([^/?&#]+)[^/?#]*(?<!&setextract)$")
    example = "https://www.facebook.com/photo/?fbid=PHOTO_ID"

    def items(self):
        photo_id = self.groups[0]
        photo_url = f"{self.root}/photo/?fbid={photo_id}&set="
        photo_page = self.photo_page_request_wrapper(photo_url).text

        i = 1
        photo = self.parse_photo_page(photo_page)
        photo["num"] = i

        set_url = f"{self.root}/media/set/?set={photo['set_id']}"
        set_page = self.request(set_url).text

        directory = self.parse_set_page(set_page)

        for key in ("set_id", "title", "user_id", "user_pfbid", "username"):
            if not directory.get(key):
                directory[key] = photo.get(key)
            elif not photo.get(key):
                photo[key] = directory.get(key)

        yield Message.Directory, "", directory
        yield Message.Url, photo["url"], photo

        if self.author_followups:
            for comment_photo_id in photo["followups_ids"]:
                comment_photo = self.parse_photo_page(
                    self.photo_page_request_wrapper(
                        f"{self.root}/photo/?fbid={comment_photo_id}&set="
                    ).text
                )
                i += 1
                comment_photo["num"] = i
                yield Message.Url, comment_photo["url"], comment_photo


class FacebookSetExtractor(FacebookExtractor):
    """Base class for Facebook Set extractors"""
    subcategory = "set"
    pattern = (
        BASE_PATTERN +
        r"/(?:(?:media/set|photo)/?\?(?:[^&#]+&)*set=([^&#]+)"
        r"[^/?#]*(?<!&setextract)$"  # set_id
        r"|([^/?#]+/posts/[^?#]+)"   # path aka '/USER/posts/SLUG/ID'
        r"|photo/?\?(?:[^&#]+&)*fbid=([^/?&#]+)&set=([^/?&#]+)&setextract"
        r"|(?:groups/)?(?:[^/?#]+/)?(?:permalink|posts)(?:\.php)?"
        r"(?:/(\d+)|\?\w+=([^/?#]+))"
        r"|events/[^/?#]+/\??post_id=(\d+))"
    )
    example = "https://www.facebook.com/media/set/?set=SET_ID"

    def items(self):
        set_id, path, first_pid, set_id2, pcb1, pcb2, pcb3 = self.groups
        if not set_id:
            set_id = set_id2

        post = None
        if path:
            post_url = f"{self.root}/{path}"
            post_page = self.request(post_url).text
            post = self.parse_post_page(post_page)

            set_id = post["set_id"]
            if not set_id:
                self.kwdict.update(post)
                params = text.parse_query(post["post_photo"].partition("?")[2])
                self.groups = (params["fbid"],)
                return FacebookPhotoExtractor.items(self)
            self._detect_jump = False
        elif not set_id:
            set_id = "pcb." + (pcb1 or pcb2 or pcb3)

        set_url = f"{self.root}/media/set/?set={set_id}"
        set_page = self.request(set_url).text
        set_data = self.parse_set_page(set_page)
        if first_pid:
            set_data["first_photo_id"] = first_pid
        if post:
            set_data.update(post)

        return self.extract_set(set_data)


class FacebookVideoExtractor(FacebookExtractor):
    """Base class for Facebook Video extractors"""
    subcategory = "video"
    directory_fmt = ("{category}", "{username}", "{subcategory}")
    pattern = BASE_PATTERN + r"/(reel/|[^/?#]+/videos/|watch/?\?v=)([^/?&#]+)"
    example = "https://www.facebook.com/watch/?v=VIDEO_ID"

    def items(self):
        path, video_id = self.groups
        video_url = f"{self.root}/reel/{video_id}"
        video_page = self.request(video_url).text

        video, audio = self.parse_video_page(video_page)

        if "url" not in video:
            return

        yield Message.Directory, "", video

        if self.videos == "ytdl":
            yield Message.Url, "ytdl:" + video_url, video
        elif self.videos:
            yield Message.Url, video["url"], video
            if audio["url"]:
                yield Message.Url, audio["url"], audio


class FacebookInfoExtractor(FacebookExtractor):
    """Extractor for Facebook Profile data"""
    subcategory = "info"
    directory_fmt = ("{category}", "{username}")
    pattern = USER_PATTERN + r"/info"
    example = "https://www.facebook.com/USERNAME/info"

    def items(self):
        url = f"{self.root}/{self.groups[0]}"
        user = self.cache(self._extract_profile_page, url)
        return iter(((Message.Directory, "", user.copy()),))


class FacebookAlbumsExtractor(FacebookExtractor):
    """Extractor for Facebook Profile albums"""
    subcategory = "albums"
    pattern = USER_PATTERN + r"/photos_albums(?:/([^/?#]+))?"
    example = "https://www.facebook.com/USERNAME/photos_albums"

    def items(self):
        profile, name = self.groups
        url = f"{self.root}/{profile}/photos_albums"
        page = self.request(url).text

        pos = page.find(
            '"TimelineAppCollectionAlbumsRenderer","collection":{"id":"')
        if pos < 0:
            return
        if name is not None:
            name = name.lower()

        items = text.extract(page, '},"pageItems":', '}}},', pos)[0]
        edges = util.json_loads(items + "}}")["edges"]

        # TODO: use /graphql API endpoint
        for edge in edges:
            node = edge["node"]
            album = node["node"]
            album["title"] = title = node["title"]["text"]
            if name is not None and name != title.lower():
                continue
            album["_extractor"] = FacebookSetExtractor
            album["thumbnail"] = (img := node["image"]) and img["uri"]
            yield Message.Queue, album["url"], album


class FacebookPhotosExtractor(FacebookExtractor):
    """Extractor for Facebook Profile Photos"""
    subcategory = "photos"
    pattern = USER_PATTERN + r"/photos(?:_by)?"
    example = "https://www.facebook.com/USERNAME/photos"

    def items(self):
        url = f"{self.root}/{self.groups[0]}/photos_by"
        set_id = self.cache(self._extract_profile_page, url).get("set_id")

        if not set_id:
            self.log.warning("Failed to extract profile 'set_id'")
            return iter(())

        set_url = f"{self.root}/media/set/?set={set_id}"
        set_page = self.request(set_url).text
        set_data = self.parse_set_page(set_page)
        return self.extract_set(set_data)


class FacebookHighlightsExtractor(FacebookExtractor):
    """Extractor for Facebook Profile Highlights"""
    subcategory = "highlights"
    pattern = (
        USER_PATTERN + r"/highlights"
        r"|" + BASE_PATTERN + r"/stories/(\d+)(?:/[^/?#]*)?/?(?:\?[^#]*)?$"
    )
    example = "https://www.facebook.com/USERNAME/highlights"

    def items(self):
        profile, story_id = self.groups
        if story_id:
            yield from self._extract_highlight(story_id)
            return

        page = self.request(f"{self.root}/{profile}").text
        for highlight in self._extract_profile_highlights(page):
            yield from self._extract_highlight(highlight["id"])

    def _extract_highlight(self, highlight_id):
        url = f"{self.root}/stories/{highlight_id}/?source=profile_highlight"
        page = self.request(url).text
        for story in self.parse_story_page(page):
            yield Message.Directory, "", story
            yield Message.Url, story["url"], story

    def _graphql_context(self, page):
        user_id = (text.extr(page, '"userID":"', '"') or
                   self._extract_profile_user(page).get("id", ""))
        viewer_id = (text.extr(page, '"viewerID":"', '"') or
                     text.extr(page, '"actorID":"', '"') or
                     self.session.cookies.get("c_user") or user_id)
        return {
            "user_id"   : user_id,
            "viewer_id" : viewer_id,
            "dtsg"      : (
                text.extr(page, '"DTSGInitialData",[],{"token":"', '"') or
                text.extr(page, '"DTSGInitData",[],{"token":"', '"')
            ),
            "lsd"       : text.extr(page, '"LSD",[],{"token":"', '"'),
            "rev"       : text.extr(page, '"server_revision":', ","),
            "hs"        : text.extr(page, '"haste_session":"', '"'),
            "comet_env" : text.extr(page, '"comet_env":', ","),
        }

    def _extract_opname_info(self, opname, page):
        self.log.debug("Collecting GraphQL parameters")

        opname_map = {}
        params_map = {}
        scanned = set()
        base = "https://static.xx.fbcdn.net/rsrc.php/"
        opnames = "|".join(QUERIES)
        docids_pattern = text.re(
            rf'__d\("({opnames})_facebookRelayOperation",\[\],'
            rf'\(function\([^)]+\).+?\bexports="([^"]+)')
        params_pattern = text.re(
            rf'__d\("({opnames})(?:\.graphql|\$Parameters)",\[([^\]]+)\]')

        def parse_script(script):
            for name, docid in docids_pattern.findall(script):
                opname_map[name] = docid
            for name, params in params_pattern.findall(script):
                if not params_map.get(name):
                    params_map[name] = [
                        param[1:-15] for param in params.split(",")
                        if param.endswith('.relayprovider"')
                    ]

        def iter_srcs(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if key == "src" and isinstance(value, str):
                        yield value
                    else:
                        yield from iter_srcs(value)
            elif isinstance(obj, list):
                for value in obj:
                    yield from iter_srcs(value)

        def scan_url(url):
            path = url.partition("?")[0]
            if not path.endswith(".js") or path in scanned:
                return
            scanned.add(path)
            parse_script(self.request(url, interval=False).text)

        for chunk in util.unique(text.extract_iter(page, base, '"')):
            scan_url(base + text.unescape(chunk))

        module = QUERY_MODULES.get(opname)
        if module and not (opname in opname_map and
                           params_map.get(opname) is not None):
            ctx = self._graphql_context(page)
            params = {
                "modules": module,
                "__aaid": "0",
                "__user": ctx["viewer_id"],
                "__a": "1",
                "__req": "1",
                "dpr": "1",
                "__ccg": "GOOD",
            }
            if ctx["rev"]:
                params["__rev"] = ctx["rev"]
            if ctx["hs"]:
                params["__hs"] = ctx["hs"]
            if ctx["comet_env"]:
                params["__comet_req"] = ctx["comet_env"]

            response = self.request(
                self.root + "/ajax/bootloader-endpoint/",
                params=params, interval=False)
            content = response.text
            if (pos := content.find("{")) > 0:
                content = content[pos:]
            try:
                data = util.json_loads(content)
            except Exception:
                data = None
            if data:
                for url in util.unique(iter_srcs(data)):
                    scan_url(text.unescape(url))
                    if (opname in opname_map and
                            params_map.get(opname) is not None):
                        break

        for name, docid in opname_map.items():
            opname_map[name] = info = (docid, params_map.get(name))
            self.cache_update(self._extract_opname_info, name, info,
                              _exp=86400, _mem=False)

        return opname_map.get(opname, (None, None))

    def _call_graphql(self, page, opname, variables):
        ctx = self._graphql_context(page)
        if not (ctx["user_id"] and ctx["dtsg"] and ctx["lsd"]):
            return None

        doc_id, params = self.cache(
            self._extract_opname_info, opname, page, _exp=86400, _mem=False)
        if not doc_id:
            self.log.warning("Failed to find GraphQL parameters for %s",
                             opname)
            return None

        if params:
            for param in params:
                name = f"__relay_internal__pv__{param}relayprovider"
                variables.setdefault(name, True)

        data = {
            "av": ctx["viewer_id"],
            "__user": ctx["viewer_id"],
            "__a": "1",
            "doc_id": doc_id,
            "fb_api_caller_class": "RelayModern",
            "fb_api_req_friendly_name": opname,
            "fb_dtsg": ctx["dtsg"],
            "lsd": ctx["lsd"],
            "server_timestamps": "true",
            "variables": util.json_dumps(variables),
        }
        if ctx["rev"]:
            data["__rev"] = ctx["rev"]
        if ctx["hs"]:
            data["__hs"] = ctx["hs"]
        if ctx["comet_env"]:
            data["__comet_req"] = ctx["comet_env"]

        self.log.debug("%s (%s)", opname, doc_id)
        content = self.request(
            self.root + "/api/graphql/", method="POST", data=data).text
        if (pos := content.find("{")) > 0:
            content = content[pos:]
        try:
            return util.json_loads(content)
        except Exception:
            return None

    def _extract_profile_highlights(self, page):
        highlights = {}

        for data in self._iter_json_scripts(page, "StoryHighlightContainer"):
            for highlight in self._iter_story_highlights(data):
                highlights[highlight["id"]] = highlight

        if highlights:
            return highlights.values()

        ctx = self._graphql_context(page)
        if not (ctx["user_id"] and ctx["dtsg"] and ctx["lsd"]):
            return ()

        # The initial page response only contains the first profile tile
        # sections and a cursor for the rest, which include the highlights.
        tile = self._find_json_dict(
            page, "profile_tile_sections", "profile_tile_sections")
        cursor = None
        if tile:
            page_info = (tile["profile_tile_sections"] or {}).get(
                "page_info") or {}
            cursor = page_info.get("end_cursor")

        tile_opname, highlights_opname = QUERIES
        while True:
            result = self._call_graphql(page, tile_opname, {
                "count": 2,
                "cursor": cursor,
                "previousProfileId": None,
                "renderLocation": None,
                "scale": 1,
                "id": ctx["user_id"],
            })
            if not result:
                break

            sections = (((result.get("data") or {}).get("node") or {})
                        .get("profile_tile_sections") or {})
            for edge in sections.get("edges") or ():
                section = edge.get("node") or {}
                if (section.get("profile_tile_section_type") !=
                        "FEATURED_HIGHLIGHTS"):
                    continue

                for highlight in self._iter_story_highlights(section):
                    highlights[highlight["id"]] = highlight

                views = (section.get("profile_tile_views") or {}).get(
                    "nodes") or ()
                for view in views:
                    renderer = view.get("view_style_renderer") or {}
                    items = (renderer.get("view") or {}).get(
                        "profile_tile_items") or {}
                    items_info = items.get("page_info") or {}
                    if not items_info.get("has_next_page"):
                        continue

                    view_id = view.get("id")
                    next_cursor = items_info.get("end_cursor")
                    while view_id and next_cursor:
                        result = self._call_graphql(page, highlights_opname, {
                            "count": 3,
                            "cursor": next_cursor,
                            "id": view_id,
                            "scale": 1,
                        })
                        if not result:
                            break

                        items = (((result.get("data") or {}).get("node")
                                  or {}).get("profile_tile_items") or {})
                        for highlight in self._iter_story_highlights(items):
                            highlights[highlight["id"]] = highlight

                        items_info = items.get("page_info") or {}
                        if not items_info.get("has_next_page"):
                            break
                        next_cursor2 = items_info.get("end_cursor")
                        if not next_cursor2 or next_cursor2 == next_cursor:
                            break
                        next_cursor = next_cursor2

            page_info = sections.get("page_info") or {}
            if not page_info.get("has_next_page"):
                break
            next_cursor = page_info.get("end_cursor")
            if not next_cursor or next_cursor == cursor:
                break
            cursor = next_cursor

        return highlights.values()

class FacebookAvatarExtractor(FacebookExtractor):
    """Extractor for Facebook Profile Avatars"""
    subcategory = "avatar"
    pattern = USER_PATTERN + r"/avatar"
    example = "https://www.facebook.com/USERNAME/avatar"

    def items(self):
        url = f"{self.root}/{self.groups[0]}/photos_by"
        user = self.cache(self._extract_profile_page, url)

        if avatar_page := user.get("profilePhoto"):
            avatar_page_url = avatar_page["url"]
            avatar_page = self.photo_page_request_wrapper(avatar_page_url).text

            avatar = self.parse_photo_page(avatar_page)
            avatar["count"] = avatar["num"] = 1
            avatar["type"] = "avatar"

            set_url = f"{self.root}/media/set/?set={avatar['set_id']}"
            set_page = self.request(set_url).text
            directory = self.parse_set_page(set_page)
        else:
            for key in ("profilePicLarge",
                        "profilePicMedium",
                        "profilePicSmall"):
                if url := user.get(key):
                    url = url["uri"]
                    break
            else:
                return

            directory = {
                "set_id"    : "",
                "username"  : user.get("username"),
                "user_id"   : user.get("id"),
                "user_pfbid": user.get("user_pfbid"),
                "title"     : "Profile pictures",
            }
            avatar = text.nameext_from_url(url, {
                **directory,
                "id"   : (a := user.get("user_avatar")) and a.get("id"),
                "url"  : url,
                "count": 1,
                "type" : "avatar",
            })

        yield Message.Directory, "", directory
        yield Message.Url, avatar["url"], avatar


class FacebookUserExtractor(Dispatch, FacebookExtractor):
    """Extractor for Facebook Profiles"""
    pattern = USER_PATTERN + r"/?(?:$|\?|#)"
    example = "https://www.facebook.com/USERNAME"

    def items(self):
        base = f"{self.root}/{self.groups[0]}/"
        return self._dispatch_extractors((
            (FacebookInfoExtractor  , base + "info"),
            (FacebookAvatarExtractor, base + "avatar"),
            (FacebookPhotosExtractor, base + "photos"),
            (FacebookAlbumsExtractor, base + "photos_albums"),
            (FacebookHighlightsExtractor, base + "highlights"),
        ), ("photos",))
