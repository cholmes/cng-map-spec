# Vendored validator dependencies

`ajv2020.bundle.min.js` — Ajv 8.17.1 (`ajv/dist/2020`, JSON Schema
2020-12) plus ajv-formats 3.0.1, bundled as a single IIFE exposing
`globalThis.Ajv2020` and `globalThis.ajvAddFormats`. Committed so the
validator page works on GitHub Pages with no build step and no CDN.

Rebuild:

```sh
npm install ajv@8.17.1 ajv-formats@3.0.1 esbuild
cat > entry.js <<'EOF'
import Ajv2020 from "ajv/dist/2020";
import addFormats from "ajv-formats";
globalThis.Ajv2020 = Ajv2020.default || Ajv2020;
globalThis.ajvAddFormats = addFormats.default || addFormats;
EOF
npx esbuild entry.js --bundle --minify --format=iife --target=es2019 \
  --outfile=ajv2020.bundle.min.js
```

Ajv and ajv-formats are MIT-licensed (Evgeny Poberezkin).
