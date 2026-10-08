# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import pornchat


__tests__ = (
{
    "#url"     : "https://multi.pornchat.com/gallery/1255319/6b32/sun_kissed/",
    "#category": ("", "pornchat", "gallery"),
    "#class"   : pornchat.PornchatGalleryExtractor,
    "#pattern" : r"https://data\.multi\.pornchat\.com/datas/galleries/full"
                 r"/\w\w/\w\w/\w\w/\w+/\d+\.jpg\?secure=[^,]+,\d+$",
    "#count"   : 16,

    "count"       : 16,
    "extension"   : "jpg",
    "gallery_hash": "6b32",
    "gallery_id"  : 1255319,
    "num"         : int,
    "slug"        : "sun_kissed",
    "source"      : "https://join.femjoy.com/gallery"
                    "/MTE5NjAwNi4yLjIuMi4wLjQ0NTkuMC4wLjA",
    "tags"        : [
        "brown hair",
        "skinny",
        "jeans",
        "beach",
        "shaved",
        "solo",
    ],
    "title"       : "Sun Kissed",
},

{
    "#comment" : "image index in URL",
    "#url"     : "https://multi.pornchat.com/gallery/1255319/6b32/sun_kissed/8/",
    "#category": ("", "pornchat", "gallery"),
    "#class"   : pornchat.PornchatGalleryExtractor,
    "#count"   : 16,
},

{
    "#comment" : "no trailing slash",
    "#url"     : "https://multi.pornchat.com/gallery/1255319/6b32/sun_kissed",
    "#category": ("", "pornchat", "gallery"),
    "#class"   : pornchat.PornchatGalleryExtractor,
    "#count"   : 16,
},

)
