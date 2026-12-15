#!/bin/bash

# Exit on error
set -e

echo "Generating API documentation..."

# Create docs directory if it doesn't exist
mkdir -p docs

# Generate OpenAPI schema
echo "Generating OpenAPI schema..."
curl -s http://localhost:8000/openapi.json > docs/openapi.json

# Generate HTML documentation using redoc-cli
echo "Generating HTML documentation..."
npx redoc-cli bundle docs/openapi.json \
  --title "Network Security Monitor API Documentation" \
  --options.theme.colors.primary.main="#2196f3" \
  --options.theme.typography.fontFamily="'Roboto', sans-serif" \
  --options.theme.typography.headings.fontFamily="'Roboto', sans-serif" \
  --options.theme.typography.code.fontFamily="'Roboto Mono', monospace" \
  --options.theme.typography.fontSize="16px" \
  --options.theme.typography.lineHeight="1.5" \
  --options.theme.typography.code.fontSize="14px" \
  --options.theme.typography.code.lineHeight="1.5" \
  --options.theme.typography.code.color="#e53935" \
  --options.theme.typography.links.color="#2196f3" \
  --options.theme.typography.links.hover.color="#0d47a1" \
  --options.theme.typography.headings.fontWeight="600" \
  --options.theme.typography.headings.lineHeight="1.2" \
  --options.theme.typography.headings.color="#212121" \
  --options.theme.typography.headings.margin="0 0 1rem 0" \
  --options.theme.typography.paragraph.margin="0 0 1rem 0" \
  --options.theme.typography.blockquote.margin="0 0 1rem 0" \
  --options.theme.typography.blockquote.padding="0 0 0 1rem" \
  --options.theme.typography.blockquote.borderLeft="4px solid #e0e0e0" \
  --options.theme.typography.blockquote.color="#616161" \
  --options.theme.typography.blockquote.fontStyle="italic" \
  --options.theme.typography.blockquote.fontSize="1.1em" \
  --options.theme.typography.blockquote.lineHeight="1.5" \
  --output docs/index.html

echo "Documentation generated successfully!"
echo "Open docs/index.html in your browser to view the documentation."
