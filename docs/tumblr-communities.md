# Tumblr communities

Individual community posts and community feeds are supported:

```sh
gallery-dl 'https://www.tumblr.com/communities/COMMUNITY/post/POST_ID'
gallery-dl 'https://www.tumblr.com/communities/COMMUNITY'
```

Existing Tumblr settings apply, including OAuth credentials in
`~/.gallery-dl.conf`. Individual community posts require OAuth, including posts
in public communities. Public community feeds can use an API key. Communities
that require a login or membership need credentials for an account that can
view them. Configure Tumblr OAuth with `gallery-dl oauth:tumblr` if needed.

Files are stored in `tumblr/communities/COMMUNITY/`. Metadata includes the
`community` object, the community post ID, and the blog information returned by
Tumblr. Individual community posts support images, audio, video, and media in
reblog trails. External links are followed when `external` is
enabled. Native content-block media is extracted even when `inline` is disabled.
The `inline` values `original` and `reblog` select media from the reblog trail
or the current post, respectively.

Community feeds use the latest-post timeline and follow Tumblr's cursor links.
`date-min` and `date-max` filter the feed. The blog-specific `offset` and
`pagination` options do not change community pagination. Individual post URLs
ignore date and post-type filters, as regular Tumblr post URLs do.

The community discovery pages and feed sorting tabs are not supported.
