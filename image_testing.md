# Image upload test rules

- WhatsApp analysis accepts `image/jpeg`, `image/png`, and `image/webp`.
- SVG, BMP, HEIC, animated GIF/APNG/WEBP should be transcoded or reduced to a still frame before sending.
- Resize large images before base64 encoding and reject blank or solid-colour images.