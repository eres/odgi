# Origins and dependencies

Ernesto Espinoza (ERES) founded and originated ODGI and its creative direction. The [manifesto](MANIFESTO.md) is an English synthesis prepared with AI assistance. The title reproduces ERES’s documented English thesis. The rest is editorial prose.

Ernesto Espinoza authorized this release under [Apache License 2.0](LICENSE). The distribution includes the [official license text](https://www.apache.org/licenses/LICENSE-2.0.txt). [NOTICE](NOTICE) records attribution.

## What is in the package

- The ODGI Core text, schemas and fictional examples were developed with AI assistance. This public edition removes internal navigation from the specification. Both schemas and the vector file retain their approved bytes. RFC 8259 and JSON Schema Draft 2020-12 are references. Their texts are outside the package.
- The source, tests, interface, botanical SVG, examples and editorial material were prepared for ODGI with Codex assistance. The readable transcript and guided replay derive from the seed library simulator. Neither contains participant data.
- Python and its standard library are supplied by the operator. The browser uses system fonts and native features. No third-party runtime code, artwork, binaries, fonts, model weights or training sets are distributed. No provider or API key is required.

## Optional checks

The browser test uses operator-supplied Node.js, Playwright and Chromium. With these already available, run `node check-browser.cjs` for the static file. To include the live interface start a fresh local exercise and run `node check-browser.cjs http://127.0.0.1:PORT/` using the printed port. This resets the exercise. The test inspects keyboard paths, layout and selected accessibility properties. Spoken screen-reader and participant checks remain open.

The [workflow](.github/workflows/bicycle.yml) references [actions/checkout](https://github.com/actions/checkout/commit/d23441a48e516b6c34aea4fa41551a30e30af803) and a hosted runner. Its job permits manual dispatch and automatic checks in a public repository. No action implementation or runner is bundled.

## Local workflow additions

The independent snapshot code, CLI, Starter, tests, advisers and first-use
exercise were written with Codex assistance for this repository using the public
v0.4 materials. Archive, workshop and night walk scenarios are new fiction.
No outside study data, templates, model weights or provider libraries are bundled.
The zipapp includes LICENSE and NOTICE. The project owner retains release decisions.

Operators supply Python 3.9+ and its standard library (PSF License and bundled
component notices), /bin/sh (platform license) and local POSIX file locking.
Git (GPL-2.0) is an external executable used only in development and comparison
tests. No Python packages are downloaded. Optional HTTP peers speak an Ollama
generation or compatible chat-completion subset. They and their terms are outside
this distribution. The tests use local standard-library servers.

The project workspace, original geometric mark, inline icons, optional macOS
launcher, browser test and fictional workshop were prepared with Codex
assistance. Screenshots are Chromium captures of the fictional fixture only.
The optional macOS picker uses the operating system's osascript. The runtime
bundles no browser, test dependency, model or third-party typeface.
