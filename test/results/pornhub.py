# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import pornhub
from gallery_dl import exception


__tests__ = (
{
    "#url"  : "https://www.pornhub.com/playlist/109018181",
    "#category": ("", "pornhub", "playlist"),
    "#class": pornhub.PornhubPlaylistExtractor,
    "#pattern" : r"ytdl:https://www\.pornhub\.com/view_video\.php\?",
    "#count"   : 40,

    "duration"            : int,
    "durationFormatted"   : str,
    "extension"           : "mp4",
    "id"                  : int,
    "isClip"              : bool,
    "isHd"                : int,
    "isLiuVideoOwner"     : bool,
    "isPaidView"          : int,
    "isUnlocked"          : int,
    "isVideoGeoRestricted": int,
    "isVr"                : bool,
    "joinPageEntry"       : bool,
    "num"                 : range(1, 41),
    "playlist"            : "109018181",
    "privacy"             : "public",
    "premium"             : str,
    "rating"              : int,
    "showLock"            : str,
    "title"               : str,
    "type"                : int,
    "urlWithPkey"         : str,
    "vote_percent"        : int,
    "vkey"                : str,
    "watched"             : bool,
    "xSmallThumbNew"      : str,
},

{
    "#url"  : "https://www.pornhub.com/view_video.php?viewkey=ph5a7f1ba584481&pkey=109018181",
    "#category": ("", "pornhub", "playlist"),
    "#class": pornhub.PornhubPlaylistExtractor,
    "#range"   : "1-10",
    "#pattern" : r"ytdl:https://www\.pornhub\.com/view_video\.php\?",
    "#count"   : 10,
    "#results" : (
        "ytdl:https://www.pornhub.com/view_video.php?viewkey=ph5a7f1ba584481&pkey=109018181",
        "ytdl:https://www.pornhub.com/view_video.php?viewkey=1641346385&pkey=109018181",
        "ytdl:https://www.pornhub.com/view_video.php?viewkey=ph571756d014c03&pkey=109018181",
        "ytdl:https://www.pornhub.com/view_video.php?viewkey=ph5b590847deea1&pkey=109018181",
        "ytdl:https://www.pornhub.com/view_video.php?viewkey=ph5e7df37a9faf5&pkey=109018181",
        "ytdl:https://www.pornhub.com/view_video.php?viewkey=ph573b676ac1581&pkey=109018181",
        "ytdl:https://www.pornhub.com/view_video.php?viewkey=ph5fa4d22a641bd&pkey=109018181",
        "ytdl:https://www.pornhub.com/view_video.php?viewkey=ph5dc5899df25a6&pkey=109018181",
        "ytdl:https://www.pornhub.com/view_video.php?viewkey=ph58655eb2e6f04&pkey=109018181",
        "ytdl:https://www.pornhub.com/view_video.php?viewkey=ph5a3c5f64bfe3d&pkey=109018181",
    ),

    "duration"            : int,
    "durationFormatted"   : str,
    "extension"           : "mp4",
    "id"                  : int,
    "isClip"              : bool,
    "isHd"                : int,
    "isLiuVideoOwner"     : bool,
    "isPaidView"          : int,
    "isUnlocked"          : int,
    "isVideoGeoRestricted": int,
    "isVr"                : bool,
    "joinPageEntry"       : bool,
    "num"                 : range(1, 11),
    "playlist"            : "109018181",
    "privacy"             : "public",
    "premium"             : str,
    "rating"              : int,
    "showLock"            : str,
    "title"               : str,
    "type"                : int,
    "urlWithPkey"         : str,
    "vote_percent"        : int,
    "vkey"                : str,
    "watched"             : bool,
    "xSmallThumbNew"      : str,
},

{
    "#url"     : "https://www.pornhub.com/album/19289801",
    "#category": ("", "pornhub", "gallery"),
    "#class"   : pornhub.PornhubGalleryExtractor,
    "#pattern" : r"https://\w+.phncdn.com/pics/albums/\d+/\d+/\d+/\d+/",
    "#count"   : ">= 300",

    "id"     : int,
    "num"    : int,
    "score"  : int,
    "views"  : int,
    "caption": str,
    "user"   : "Danika Mori",
    "gallery": {
        "id"   : 19289801,
        "score": int,
        "views": int,
        "tags" : list,
        "title": "Danika Mori Best Moments",
    },
},

{
    "#url"     : "https://www.pornhub.com/album/69606532",
    "#comment" : "KeyError due to missing image entry (#6299)",
    "#class"   : pornhub.PornhubGalleryExtractor,
    "#log"     : "69606532: Unable to ensure correct file order",
    "#count"   : 6,
},

{
    "#url"     : "https://www.pornhub.com/album/69040172",
    "#comment" : "404 Error Page Not Found",
    "#category": ("", "pornhub", "gallery"),
    "#class"   : pornhub.PornhubGalleryExtractor,
    "#exception": exception.HttpError,
},

{
    "#url"     : "https://www.pornhub.com/gif/43726891",
    "#category": ("", "pornhub", "gif"),
    "#class"   : pornhub.PornhubGifExtractor,
    "#pattern" : r"https://\w+\.phncdn\.com/pics/gifs/043/726/891/43726891a\.webm",

    "date"     : "dt:2023-04-20 00:00:00",
    "extension": "webm",
    "filename" : "43726891a",
    "id"       : "43726891",
    "tags"     : [
        "sloppy deepthroat",
        "perfect body",
        "petite brunette",
        "mouth fuck",
        "big dick",
        "natural big tits",
        "deepthroat swallow",
        "amateur couple",
        "homemade",
        "girls wanking boys",
        "hardcore sex",
        "babes 18 year",
    ],
    "timestamp": "5:07",
    "title"    : "Intense sloppy blowjob of Danika Mori",
    "url"      : "https://el.phncdn.com/pics/gifs/043/726/891/43726891a.webm",
    "user"     : "Danika Mori",
    "viewkey"  : "64367c8c78a4a",
},

{
    "#url"     : "https://www.pornhub.com/pornstar/danika-mori",
    "#category": ("", "pornhub", "user"),
    "#class"   : pornhub.PornhubUserExtractor,
},

{
    "#url"     : "https://www.pornhub.com/pornstar/danika-mori/photos",
    "#category": ("", "pornhub", "photos"),
    "#class"   : pornhub.PornhubPhotosExtractor,
    "#pattern" : pornhub.PornhubGalleryExtractor.pattern,
    "#count"   : ">= 6",
},

{
    "#url"     : "https://www.pornhub.com/users/flyings0l0/photos/public",
    "#category": ("", "pornhub", "photos"),
    "#class"   : pornhub.PornhubPhotosExtractor,
},

{
    "#url"     : "https://www.pornhub.com/users/flyings0l0/photos/private",
    "#category": ("", "pornhub", "photos"),
    "#class"   : pornhub.PornhubPhotosExtractor,
},

{
    "#url"     : "https://www.pornhub.com/users/flyings0l0/photos/favorites",
    "#category": ("", "pornhub", "photos"),
    "#class"   : pornhub.PornhubPhotosExtractor,
},

{
    "#url"     : "https://www.pornhub.com/model/bossgirl/photos",
    "#category": ("", "pornhub", "photos"),
    "#class"   : pornhub.PornhubPhotosExtractor,
},

{
    "#url"     : "https://www.pornhub.com/pornstar/danika-mori/gifs",
    "#category": ("", "pornhub", "gifs"),
    "#class"   : pornhub.PornhubGifsExtractor,
    "#pattern" : pornhub.PornhubGifExtractor.pattern,
    "#count"   : ">= 30",
},

{
    "#url"     : "https://www.pornhub.com/users/flyings0l0/gifs",
    "#category": ("", "pornhub", "gifs"),
    "#class"   : pornhub.PornhubGifsExtractor,
},

{
    "#url"     : "https://www.pornhub.com/model/bossgirl/gifs/video",
    "#category": ("", "pornhub", "gifs"),
    "#class"   : pornhub.PornhubGifsExtractor,
},

)
