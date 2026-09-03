# -*- coding: utf-8 -*-

# Copyright 2026 Mike Fährmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.
"""Extractors for https://www.rednote.com/ (RED / 小红书 / RedNote)"""
import copy
import json
import re
from collections import deque
from datetime import datetime
from typing import Literal, Any
from urllib.parse import urlparse, urlsplit

import xhshow
from xhshow import CryptoConfig
from xhshow.core import x_rap_param
from xhshow.utils import extract_uri

from gallery_dl.exception import ExtractionError
from gallery_dl.extractor.common import Extractor, Dispatch
from gallery_dl.extractor.message import Message

BASE_PATTERN = r"(?:https?://)?(?:www\.)?rednote\.com"
USER_PATTERN = BASE_PATTERN + r"/user/profile/([^/?#]+)"

CHROME_VERSION = "145"


class RedNoteExtractor(Extractor):
    category = "rednote"
    directory_fmt = ("{category}", "{user[nickname]|basic_info[nickname]}")
    filename_fmt = "{note_id}_{num}.{extension}"
    archive_fmt = "{note_id}_{num}"
    root = "https://www.rednote.com"
    cookies_domain = ".rednote.com"
    useragent = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        f"Chrome/{CHROME_VERSION}.0.0.0 Safari/537.36"
    )
    request_interval = (1.0, 2.0)

    image_hosts = deque([
        "https://ci.xiaohongshu.com",
        "https://sns-img-al.xhscdn.com",
        "https://sns-img-bd.xhscdn.com",
        "https://sns-img-hw.xhscdn.com",
        "https://sns-i8.rednotecdn.com",
        "https://sns-i10.rednotecdn.com",
        "https://sns-i11.rednotecdn.com",
        "https://sns-i14.rednotecdn.com",
        "https://sns-i27.rednotecdn.com",
    ])

    video_hosts = deque([
        "https://sns-video-al.xhscdn.com",
        "https://sns-video-bd.xhscdn.com",
        "https://sns-video-hw.xhscdn.com",
        "https://sns-v8.rednotecdn.com",
        "https://sns-v10.rednotecdn.com",
        "https://sns-v11.rednotecdn.com",
        "https://sns-v14.rednotecdn.com",
        "https://sns-v27.rednotecdn.com",
    ])

    initial_state_pattern = re.compile(r"window\.__INITIAL_STATE__=({.+})")
    undefined_value_pattern = re.compile(r"(:\s*)undefined(?=,|\s*})")
    camel_case_pattern = re.compile(r"(?<=[a-z0-9])([A-Z])")

    def _init(self):
        self.api = RedNoteAPI(self)

    def items(self):
        for note in self.notes():
            yield Message.Directory, "", note.copy()
            urls = self._extract_urls(note)
            for note["num"], (url, fallback_urls) in enumerate(urls, 1):
                yield Message.Url, url, {
                    **note,
                    "date": datetime.fromtimestamp(note["time"] / 1000),
                    "_fallback": fallback_urls,
                    "extension": None,
                }

    def notes(self):
        return ()

    @staticmethod
    def _is_captcha(response):
        path = urlsplit(response.url).path
        return path.startswith("/website-login/captcha")

    def _handle_captcha(self, response):
        self.input(f"CAPTCHA encountered. Complete the captcha below:\n\n"
                   f"{response.url}\n\n"
                   f"and press ENTER to continue.")

    def _request_html(self, url):
        while True:
            response = self.request(url)
            if not self._is_captcha(response):
                return response
            self._handle_captcha(response)

    @classmethod
    def _camel_to_snake_case(cls, _dict):
        snake_cased_dict = copy.deepcopy(_dict)
        stack = [snake_cased_dict]
        while stack:
            p = stack.pop()
            if isinstance(p, dict):
                for k in list(p.keys()):
                    snake_cased = cls.camel_case_pattern.sub(r"_\1", k).lower()
                    if snake_cased == k:
                        continue
                    elif snake_cased not in p:
                        p[snake_cased] = p[k]
                    del p[k]
                stack.extend(p.values())
            elif isinstance(p, list):
                stack.extend(p)
        return snake_cased_dict

    def _extract_initial_state(self, response):
        match = self.initial_state_pattern.search(response.text)
        if not match:
            return {}
        text = match.group(1)
        cleaned = self.undefined_value_pattern.sub(r"\1null", text)
        return json.loads(cleaned)

    @classmethod
    def _extract_notes(cls, state):
        return (v["note"] for v in state["note"]["noteDetailMap"].values())

    @classmethod
    def _extract_streams(cls, media):
        urls = []
        streams = (s for streams in media["stream"].values() for s in streams)
        for stream in sorted(streams, key=lambda s: s.get("weight", 0)):
            urls.append(stream["master_url"])
            urls.extend(stream["backup_urls"])
        return urls

    @classmethod
    def _extract_image(cls, image):
        if streams := cls._extract_streams(image):
            url, *fallback_urls = streams
            return url, fallback_urls
        else:
            url, *fallback_urls = [f"{host}/{image["file_id"]}"
                                    for host in cls.image_hosts]
            fallback_urls.append(image["url_default"])
            return url, fallback_urls

    @classmethod
    def _extract_video(cls, video):
        origin_video_key = video["consumer"]["origin_video_key"]
        url, *fallback_urls = [f"{host}/{origin_video_key}"
                               for host in cls.video_hosts]
        fallback_urls.extend(cls._extract_streams(video["media"]))
        return url, fallback_urls

    @classmethod
    def _extract_urls(cls, note):
        match note["type"]:
            case "normal":
                for image in note["image_list"]:
                    yield cls._extract_image(image)
            case "video":
                yield cls._extract_video(note["video"])

    @classmethod
    def _make_note(cls, type="normal", avatar=""):
        return {
            "code": 0,
            "success": True,
            "msg": "成功",
            "data": {
                "cursor_score": "",
                "items": [
                    {
                        "id": "",
                        "model_type": "note",
                        "note_card": cls._make_note_card(type, avatar),
                        "ignore": False,
                    }
                ],
                "current_time": 0,
            }
        }

    @classmethod
    def _make_note_card(cls, type="normal", avatar=""):
        return {
            "video": cls._make_video(),
            "last_update_time": 0,
            "ip_location": "",
            "time": 0,
            "note_translation": {
                "desc_trans": "",
                "image_trans_list": [
                    {
                        "image_index": 0,
                        "need_translation": False
                    }
                ]
            },
            "title": "",
            "interact_info": {
                "liked": False,
                "liked_count": "0",
                "collected": False,
                "collected_count": "0",
                "share_count": "",
                "relation": "none",
                "comment_count": "0",
                "followed": False,
                "nice_count": ""
            },
            "image_list": [
                {
                    "url": "",
                    "trace_id": "",
                    "stream": {},
                    "file_id": "",
                    "height": 0,
                    "width": 0,
                    "info_list": [
                        {
                            "url": "",
                            "image_scene": "WB_PRV"
                        },
                        {
                            "image_scene": "WB_DFT",
                            "url": ""
                        }
                    ],
                    "url_pre": "",
                    "url_default": "",
                    "live_photo": False
                }
            ],
            "tag_list": [],
            "at_user_list": [],
            "share_info": {
                "un_share": False
            },
            "note_id": "",
            "type": type,  # normal or video
            "desc": "",
            "user": {
                "nickname": "",
                "avatar": avatar,
                "xsec_token": "",
                "user_id": ""
            },
        }

    @classmethod
    def _make_video(cls, stream=None):
        return {
            "media": {
                "video_id": 0,
                "video": {
                    "drm_type": 0,
                    "stream_types": [
                        0,
                        0
                    ],
                    "biz_name": 0,
                    "biz_id": "",
                    "duration": 0,
                    "hdr_type": 0
                },
                "stream": [stream] or [],
            },
            "image": {
                "thumbnail_fileid": ""
            },
            "capa": {
                "duration": 0
            },
            "consumer": {
                "origin_video_key": ""
            },
            # "media_v2": {"video_id":"","video":{"biz_name":0,"biz_id":"","duration":0,"hdr_type":0,"drm_type":0,"stream_types":[0,0],"width":0,"height":0,"bound":[{"x":0,"y":0,"w":0,"h":0}],"opaque1":{"domestic":"0","loudnorm":"{\"lra\": 0.0,\"htp\": 0.0,\"hldn\": -0.0,\"ldn\": -0.0,\"thr\": -0.0}","hasHumanVoice":"false","isSupportSubtitle":"false"}},"stream":,"user_level":0}
        }


class RedNoteUserExtractor(Dispatch, RedNoteExtractor):
    pattern = USER_PATTERN + r"(\?.+)?$"
    example = f"{RedNoteExtractor.root}/user/profile/0123456789abcdef"

    def items(self):
        user_id, query = self.groups
        if query is None:
            query = ""
        base = f"{self.root}/user/profile/{user_id}/"
        return self._dispatch_extractors((
            (RedNoteInfoExtractor, base + "info" + query),
            (RedNoteAvatarExtractor, base + "avatar" + query),
            (RedNoteNotesExtractor, base + "notes" + query),
        ), ("notes",))


class RedNoteNoteExtractor(RedNoteExtractor):
    subcategory = "note"
    pattern = BASE_PATTERN + (
        r"/(?:user/profile/\w+|explore|discovery(?:/item)?|item)/"
        r"(?!(?:info|avatar|notes))(\w+)\??"
        r"(?:.*xsec_token=([\w_\-=]+))?"
        r"(?:.*xsec_source=([\w_\-=]+))?"
    )
    # example = f"{RedNoteExtractor.root}/user/profile/0123456789abcdef/item/12345abcde"
    # example = f"{RedNoteExtractor.root}/discovery/item/12345abcde"
    # example = f"{RedNoteExtractor.root}/explore/12345abcde"
    example = f"{RedNoteExtractor.root}/explore/0123456789abcdef?xsec_token=xxx"

    def notes(self):
        note_id, xsec_token, xsec_source = self.groups
        if xsec_token is None:
            self.log.error("No xsec_token.")
            return ()
        # notes = self.notes_from_api(note_id, xsec_token, xsec_source)
        notes = self.notes_from_html(note_id, xsec_token, xsec_source)
        return ({**note, "extension": None} for note in notes)

    def notes_from_api(self, note_id, xsec_token, xsec_source):
        items = self.api.feed(
            note_id,
            xsec_token=xsec_token,
            xsec_source=xsec_source,
        )
        return (item["note_card"] for item in items)

    def notes_from_html(self, note_id, xsec_token, xsec_source):
        url = (f"{self.root}/discovery/item/{note_id}"
               f"?xsec_token={xsec_token}"
               f"&xsec_source={xsec_source or "pc_user"}")
        response = self._request_html(url)
        state = self._extract_initial_state(response)
        if not state:
            return ()
        notes = self._extract_notes(state)
        return (self._camel_to_snake_case(note) for note in notes)


class RedNoteNotesExtractor(RedNoteNoteExtractor):
    subcategory = "notes"
    pattern = USER_PATTERN + (r"/notes\??"
                              r"(?:.*xsec_source=([\w_\-=]+))?")
    example = f"{RedNoteExtractor.root}/user/profile/0123456789abcdef/notes"

    def notes(self):
        user_id, xsec_source = self.groups
        for data in self.api.user_posted(user_id):
            # items = self.notes_from_api(
            #     note_id=data["note_id"],
            #     xsec_token=data["xsec_token"],
            #     xsec_source=xsec_source,
            # )
            items = self.notes_from_html(
                note_id=data["note_id"],
                xsec_token=data["xsec_token"],
                xsec_source=xsec_source,
            )
            yield from ({
                **item,
                "user_id": user_id,
                "extension": None,
            } for item in items)


class RedNoteInfoExtractor(RedNoteExtractor):
    subcategory = "info"
    pattern = USER_PATTERN + r"/info"
    example = f"{RedNoteExtractor.root}/user/profile/0123456789abcdef/info"

    def items(self):
        user_id = self.groups[0]
        # data = self.items_from_api(user_id)
        data = self.data_from_html(user_id)
        data["user_id"] = user_id
        yield Message.Directory, "", data

    def data_from_api(self, user_id):
        data = self.api.otherinfo(user_id)
        return data

    def data_from_html(self, user_id):
        url = f"{self.root}/user/profile/{user_id}"
        response = self._request_html(url)
        state = self._extract_initial_state(response)
        if not state:
            return ()
        data = state["user"]["userPageData"]
        return self._camel_to_snake_case(data)


class RedNoteAvatarExtractor(RedNoteInfoExtractor):
    subcategory = "avatar"
    filename_fmt = "avatar.{extension}"
    pattern = USER_PATTERN + r"/avatar"
    example = f"{RedNoteExtractor.root}/user/profile/0123456789abcdef/avatar"

    def items(self):
        user_id = self.groups[0]
        # data = self.data_from_api(user_id)
        data = self.data_from_html(user_id)
        data["user_id"] = user_id
        yield Message.Directory, "", data
        yield Message.Url, data["basic_info"]["imageb"].split("?")[0], {
            **data,
            "extension": None,
        }


class RedNoteAPI:
    root = "https://webapi.rednote.com"
    rap_root = f"//{urlparse(root).netloc}"

    base_headers = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Content-Type": "application/json;charset=UTF-8",
        "DNT": "1",
        "Priority": "u=1, i",
        "Sec-CH-UA": f'"Not:A-Brand";v="99", '
                     f'"Google Chrome";v="{CHROME_VERSION}", '
                     f'"Chromium";v="{CHROME_VERSION}"',
        "Sec-CH-UA-Mobile": "?0",
        "Sec-CH-UA-Platform": '"macOS"',
    }

    image_formats = [
        "jpg",
        "webp",
        "avif",
    ]

    sdk_version = "4.2.6"
    xsec_app_id = "xhs-pc-web"
    platform = "macOS"
    web_build = "4.86.0"

    def __init__(self, extractor):
        self.extractor = extractor
        self.log = extractor.log

        config = CryptoConfig().with_overrides(
            PUBLIC_USERAGENT=self.extractor.useragent,
            SIGNATURE_DATA_TEMPLATE={
                "x0": self.sdk_version,
                "x1": self.xsec_app_id,
                "x2": self.platform,
                "x3": "",
                "x4": "",
            },
            SIGNATURE_XSCOMMON_TEMPLATE={
                "s0": 5,
                "s1": "",
                "x0": "1",
                "x1": self.sdk_version,
                "x2": self.platform,
                "x3": self.xsec_app_id,
                "x4": self.web_build,
                "x5": "",
                "x6": "",
                "x7": "",
                "x8": "",
                "x9": -596800761,
                "x10": 0,
                "x11": "normal",
            },
        )
        self.xhshow_client = xhshow.Xhshow(config)
        self.xhshow_session = xhshow.SessionManager(config)

    def _call(
        self,
        uri: str,
        method: Literal["GET", "POST"],
        xsec_appid: str = "xhs-pc-web",
        params: dict[str, Any] | None = None,
        payload: dict[str, Any] | None = None,
        sign_format: Literal["xys", "xyw"] = "xys",
        user_id: str | None = None,
        x_rap: bool = False,
    ) -> dict[str, Any]:
        cookie_dict = self.extractor.cookies.get_dict(
            domain=self.extractor.cookies_domain,
        )
        sign_headers = self.xhshow_client.sign_headers(
            method=method,
            uri=uri,
            cookies=cookie_dict,
            xsec_appid=xsec_appid,
            params=params,
            payload=payload,
            timestamp=None,
            session=self.xhshow_session,
            sign_format=sign_format,
            user_id=user_id,
            x_rap=False,
        )

        # rap_api is hard-coded to "//edith.xiaohongshu.com" + rap_uri
        if x_rap:
            request_data = params if method == "GET" else payload
            rap_uri = extract_uri(uri)
            rap_api = self.rap_root + rap_uri
            rap_data = request_data or {}
            sign_headers["x-rap-param"] = x_rap_param(rap_api, rap_data)

        url = f"{self.root}{self.xhshow_client.build_url(uri, params)}"
        headers = {**self.base_headers, **sign_headers}

        kwargs = {
            "url": url,
            "method": method,
            "headers": headers,
        }
        if payload:
            kwargs["data"] = json.dumps(
                payload,
                separators=(",", ":"),
                ensure_ascii=False,
            )

        response_json = self.extractor.request_json(**kwargs)
        if not response_json["success"]:
            raise ExtractionError(
                f"API error {response_json["code"]}: {response_json.get("msg")}")

        return response_json["data"]

    def feed(
        self,
        note_id,
        xsec_token,
        xsec_source=None,
        image_formats=None,
    ):
        uri = "/api/sns/web/v1/feed"
        payload = {
            "source_note_id": note_id,
            "image_formats": image_formats or self.image_formats,
            "extra": {
                "need_body_topic": 1,
            },
            "xsec_source": xsec_source or "pc_feed",
            "xsec_token": xsec_token,
        }
        data = self._call(
            uri,
            method="POST",
            payload=payload,
            x_rap=True,
        )
        return data["items"]

    def otherinfo(self, user_id):
        uri = "/api/sns/web/v1/user/otherinfo"
        params = {
            "target_user_id": user_id,
        }
        data = self._call(
            uri,
            method="GET",
            params=params,
            user_id=user_id,
        )
        data.pop("result", None)
        return data

    def user_posted(
        self,
        user_id,
        cursor="",
        num=30,
        image_formats=None,
    ):
        uri = "/api/sns/web/v1/user_posted"
        params = {
            "num": num,
            "cursor": cursor,
            "user_id": user_id,
            "image_formats": ",".join(image_formats or self.image_formats),
        }
        has_more = True
        while has_more:
            data = self._call(
                uri,
                method="GET",
                params=params,
                user_id=user_id,
                x_rap=True,
            )
            yield from data["notes"]
            params["cursor"] = data["cursor"]
            has_more = data["has_more"]
