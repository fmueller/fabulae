# Third-Party License Audit

Reviewed against `uv.lock` and installed package metadata on Linux with Python 3.10, 3.13 and 3.14 on 2026-12-12. The inventory covers runtime and development dependencies, including both locked versions of `lingua-language-detector`. Fabulae distributes its own code and data. Package installers resolve dependencies separately and may select other versions.

## Compatibility with Apache-2.0
- All currently installed third-party dependencies use permissive or weak-copyleft licenses that are generally compatible with Apache-2.0 distribution.
- No GPL/AGPL/LGPL dependencies were detected.
- `certifi`, `pathspec`, and `tqdm` include MPL-2.0 terms (file-level copyleft), which are compatible with Apache-2.0 when distributed as separate unmodified dependencies.

## Release obligations checklist
- Keep this project's `LICENSE` (Apache-2.0) in source and release artifacts.
- Include third-party attributions (name + license) in distributed artifacts (wheel/sdist/container/docs).
- Preserve upstream copyright + license notices for MIT/BSD/ISC/PSF/Apache/MPL/Unlicense dependencies.
- If you modify any MPL-2.0 files directly, publish those modified files' source under MPL-2.0 terms.
- If a dependency ships a `NOTICE` file (Apache-style), propagate relevant notices in your distribution docs.

## Upstream notices

The development dependencies `propcache` and `yarl` ship the same `NOTICE`:

```text
   Copyright 2016-2021, Andrew Svetlov and aio-libs team

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
```

## Dependency inventory

| Package | Version | License | Apache-2.0 compatibility |
|---|---:|---|---|
| aiohappyeyeballs | 2.6.1 | Python Software Foundation License | Compatible |
| aiohttp | 3.13.3 | Apache-2.0 AND MIT | Compatible |
| aiohttp-jinja2 | 1.6 | Apache Software License | Compatible |
| aiosignal | 1.4.0 | Apache Software License | Compatible |
| annotated-types | 0.7.0 | MIT License | Compatible |
| anyio | 4.12.0 | MIT | Compatible |
| async-timeout | 5.0.1 | Apache-2.0 | Compatible |
| attrs | 25.4.0 | MIT | Compatible |
| certifi | 2025.11.12 | Mozilla Public License 2.0 (MPL 2.0) | Compatible |
| charset-normalizer | 3.4.4 | MIT | Compatible |
| click | 8.3.1 | BSD-3-Clause | Compatible |
| colorama | 0.4.6 | BSD License | Compatible |
| distro | 1.9.0 | Apache Software License | Compatible |
| exceptiongroup | 1.3.1 | MIT | Compatible |
| Faker | 40.1.0 | MIT License | Compatible |
| frozenlist | 1.8.0 | Apache-2.0 | Compatible |
| genai-prices | 0.0.49 | MIT | Compatible |
| griffe | 1.15.0 | ISC | Compatible |
| h11 | 0.16.0 | MIT License | Compatible |
| httpcore | 1.0.9 | BSD-3-Clause | Compatible |
| httpx | 0.28.1 | BSD License | Compatible |
| idna | 3.11 | BSD-3-Clause | Compatible |
| importlib_metadata | 8.7.1 | Apache-2.0 | Compatible |
| iniconfig | 2.3.0 | MIT | Compatible |
| Jinja2 | 3.1.6 | BSD License | Compatible |
| jiter | 0.12.0 | MIT License | Compatible |
| librt | 0.7.5 | MIT License | Compatible |
| lingua-language-detector | 2.1.1 | Apache Software License | Compatible |
| lingua-language-detector | 2.2.0 | Apache-2.0 | Compatible |
| linkify-it-py | 2.0.3 | MIT License | Compatible |
| logfire-api | 4.16.0 | MIT | Compatible |
| markdown-it-py | 4.0.0 | MIT License | Compatible |
| MarkupSafe | 3.0.3 | BSD-3-Clause | Compatible |
| mdit-py-plugins | 0.5.0 | MIT License | Compatible |
| mdurl | 0.1.2 | MIT License | Compatible |
| msgpack | 1.1.2 | Apache-2.0 | Compatible |
| multidict | 6.7.0 | Apache License 2.0 | Compatible |
| mypy | 1.19.1 | MIT License | Compatible |
| mypy_extensions | 1.1.0 | MIT | Compatible |
| openai | 2.14.0 | Apache Software License | Compatible |
| opentelemetry-api | 1.39.1 | Apache-2.0 | Compatible |
| packaging | 25.0 | Apache Software License; BSD License | Compatible |
| pathspec | 0.12.1 | Mozilla Public License 2.0 (MPL 2.0) | Compatible |
| platformdirs | 4.5.1 | MIT | Compatible |
| pluggy | 1.6.0 | MIT License | Compatible |
| propcache | 0.4.1 | Apache Software License | Compatible |
| pydantic | 2.12.5 | MIT | Compatible |
| pydantic-ai-slim | 1.56.0 | MIT | Compatible |
| pydantic-graph | 1.56.0 | MIT | Compatible |
| pydantic_core | 2.41.5 | MIT | Compatible |
| Pygments | 2.19.2 | BSD License | Compatible |
| pytest | 9.0.2 | MIT | Compatible |
| pytest-socket | 0.8.1 | MIT | Compatible |
| PyYAML | 6.0.3 | MIT License | Compatible |
| regex | 2025.11.3 | Apache-2.0 AND CNRI-Python | Compatible |
| requests | 2.32.5 | Apache Software License | Compatible |
| rich | 14.2.0 | MIT License | Compatible |
| ruff | 0.14.10 | MIT License | Compatible |
| shellingham | 1.5.4 | ISC License (ISCL) | Compatible |
| sniffio | 1.3.1 | Apache Software License; MIT License | Compatible |
| textual | 6.11.0 | MIT License | Compatible |
| textual-dev | 1.8.0 | MIT License | Compatible |
| textual-serve | 1.1.3 | MIT | Compatible |
| tiktoken | 0.12.0 | MIT License | Compatible |
| tomli | 2.3.0 | MIT | Compatible |
| tqdm | 4.67.1 | MIT License; Mozilla Public License 2.0 (MPL 2.0) | Compatible |
| typer | 0.21.0 | MIT | Compatible |
| types-PyYAML | 6.0.12.20250915 | Apache-2.0 | Compatible |
| typing-inspection | 0.4.2 | MIT | Compatible |
| typing_extensions | 4.15.0 | PSF-2.0 | Compatible |
| tzdata | 2025.3 | Apache-2.0 | Compatible |
| uc-micro-py | 1.0.3 | MIT License | Compatible |
| urllib3 | 2.6.3 | MIT | Compatible |
| yarl | 1.22.0 | Apache Software License | Compatible |
| zipp | 3.23.0 | MIT | Compatible |
