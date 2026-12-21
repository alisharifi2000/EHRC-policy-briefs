# Vendored fonts & libraries

All assets are loaded from relative paths so the dashboard works offline and via `file://`.

## Persian UI font — IRANSans

- Files: `IRANSansWeb.woff2`, `IRANSansWeb_Medium.woff2`, `IRANSansWeb_Bold.woff2`, `IRANSansWeb_Black.woff2`, `IRANSansWeb_Light.woff2`
- Downloaded from the GitHub mirror [`akiarostami/iransans`](https://github.com/akiarostami/iransans) (`files/` folder, default branch `main`), at the user's request.
- The mirror README states: *"This source code is free to use. However, to use IranSans you have to obtain the rights from FontIran."* Check [FontIran](https://fontiran.com) for the licence that applies to your publication or redistribution.

## Latin UI fonts — Fontsource variable builds

- `plus-jakarta-sans-latin-wght-normal.woff2` — Plus Jakarta Sans (SIL Open Font License 1.1)
- `fraunces-latin-wght-normal.woff2` — Fraunces (SIL Open Font License 1.1)
- `jetbrains-mono-latin-wght-normal.woff2` — JetBrains Mono (SIL Open Font License 1.1)
- Source: `https://cdn.jsdelivr.net/npm/@fontsource-variable/<family>/files/...` (Fontsource).

## JavaScript libraries

- `dashboard/vendor/echarts.min.js` — Apache ECharts 5.5.1, Apache License 2.0 (`https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js`)
- `dashboard/vendor/d3.min.js` — D3 7.9.0, ISC License (`https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js`)

No runtime CDN/network access is required by the dashboard.
