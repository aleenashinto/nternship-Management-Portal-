# Portal Brand Logo Directory (`/assets/logo.*`)

Drop your custom organisation logo file into this directory using any of these filenames:

- `c:\intern\assets\logo.png`
- `c:\intern\assets\logo.svg`
- `c:\intern\assets\logo.webp`
- `c:\intern\assets\logo.jpg`

### How Logo Resolution Works
1. **Admin Settings Override (Highest Priority)**: If an Admin uploads a logo in **Admin -> Website Settings -> Branding & Logo**, that logo is stored in `WebsiteBranding` & `SiteSetting(logo)` and applied automatically to the Header, Login screen, Favicon, Branded HTML Emails, and Certificate PDFs.
2. **Drop-In Asset (`/assets/logo.*`)**: If no custom Admin upload has replaced the default placeholder, the portal automatically detects and uses `/assets/logo.*` from this folder.
3. **Fallback Placeholder**: If `/assets/logo.*` is absent, the portal uses `/beat-logo.png`.
