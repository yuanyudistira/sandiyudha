# Consolidated rebuild

[Main CI archive](https://github.com/yuanyudistira/sandiyudha/actions/runs/52970381168) dist-f78b9a71fb12c48efb437e179a2718f07c32ca9d. Exact manifest coverage, four checksums verified, source provenance matched and 98 package entries matched Git. #22 added tests and documentation only. No signed installer claim.

| File | SHA-256 |
|---|---|
| sandiyudha-0.1.0-py3-none-any.whl | 6b5a42c210973b85304e3702ea27e804087358985209c85d245f62aec54dde27 |
| sandiyudha-0.1.0.tar.gz | 02cd511180a0fb5623044f972815162339fe28cec8ce16e44c0602a6d989175e |
| provenance.json | 71eb456ed76b1b8ad08cbf34d0bb81f7f4cd11eaf9147c20000da99bc96be599 |
| sbom.cdx.json | 170ec72d1953f9054f1c2a16b9c3c25d876150db416c0879dc2f728f7d003cff |

## Historical archive

# Distribution candidate #17

[CI archive](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963762969) dist-caee6f5e09d4ec05811793f8da79f4ead3dde7ee. The initial manifest included an unpublished uv .gitignore. The revised archive contains SHA256SUMS and exactly these four verified files.

| File | SHA-256 |
|---|---|
| sandiyudha-0.1.0-py3-none-any.whl | de913dfdca74aa3214fb6dd447d6b0d252f755ed74c530d54c943a1b5a573ac9 |
| sandiyudha-0.1.0.tar.gz | a736b0c90d77ac6ae4638ff2058eb1b83183089c0f334b439383b3c4ba145fbb |
| sbom.cdx.json | 170ec72d1953f9054f1c2a16b9c3c25d876150db416c0879dc2f728f7d003cff |
| provenance.json | 1f4d648884358b3df71f6e7037092363ef7232c8cbf88deb2880031abdc11abf |

Source field matched candidate, 98 package entries matched Git blobs, console script sandiyudha.cli:main. Provenance carries dependency and SDK manifest hashes. Unsigned. SBOM presence alone does not establish transitive completeness. No native installer, clean macOS install, notarization, reproducible build or signed release claim. Rebuild after accepted stack alignment. This archive does not contain the later intake correction.
