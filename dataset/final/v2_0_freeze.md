# Lexicon v2.0 freeze record

Pre-registration item 1: the test excerpts are scored only after this point.

| field | value |
|---|---|
| file | `dataset/frames/frame_keywords_v2_0.json` |
| SHA-256 | `efc0a25e11da7f413c95aa1ecad0d92cdb34a0ba4d1fd1573c97a28186e25b0b` |
| signed off by | ANUJIN |
| date | 2026-12-15 |
| git tag | `lexicon-v2.0` |

Commit and tag with:

```
git add dataset/frames/frame_keywords_v2_0.json dataset/final/CHANGELOG_v2_0.md dataset/final/dev_v2_0_agreement.md dataset/final/v2_0_freeze.md
git commit -m "Freeze lexicon v2.0"
git tag -a lexicon-v2.0 -m "Lexicon v2.0, sha256 efc0a25e11da7f413c95aa1ecad0d92cdb34a0ba4d1fd1573c97a28186e25b0b"
git push && git push origin lexicon-v2.0
```

Check later with: `git show lexicon-v2.0:dataset/frames/frame_keywords_v2_0.json | sha256sum`

## Note on the hash

The recorded hash `efc0a25e11da7f413c95aa1ecad0d92cdb34a0ba4d1fd1573c97a28186e25b0b` was computed on a Windows working copy with CRLF line endings. The file committed under the tag `lexicon-v2.0` has LF line endings, and its SHA-256 is `743620401150d805f925755ac209d9a3ef9b26464e62ac25987203459665e093`. The two files differ only in line endings.
