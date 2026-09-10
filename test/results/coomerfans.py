# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import coomerfans


__tests__ = (
{
    "#url"     : "https://coomerfans.com/p/12483376/",
    "#category": ("", "coomerfans", "post"),
    "#class"   : coomerfans.CoomerfansPostExtractor,
},

{
    "#url"     : "https://coomerfans.com/p/12483376/215784/onlyfans",
    "#class"   : coomerfans.CoomerfansPostExtractor,
},

{
    "#url"     : "https://coomerfans.com/u/onlyfans/215784/impurrfectkitten?page=2",
    "#category": ("", "coomerfans", "user"),
    "#class"   : coomerfans.CoomerfansUserExtractor,
},
)
