# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import coomerfans


__tests__ = (
{
    "#url"     : "https://coomerfans.com/p/12345678/",
    "#category": ("", "coomerfans", "post"),
    "#class"   : coomerfans.CoomerfansPostExtractor,
},

{
    "#url"     : "https://coomerfans.com/p/12345678/12345/onlyfans",
    "#class"   : coomerfans.CoomerfansPostExtractor,
},

{
    "#url"     : "https://coomerfans.com/u/onlyfans/12345/USER?page=2",
    "#category": ("", "coomerfans", "user"),
    "#class"   : coomerfans.CoomerfansUserExtractor,
},
)
